from django.conf import settings
from ninja_jwt.authentication import JWTAuth
from ninja import Router
from django.db import transaction
from ninja.errors import HttpError
import requests
from adminpanel.schemas import (
    AdminLoginSchema, AuthResponseSchema, AdminUserSchema,
    MessageSchema, AdminProfileSchema, AdminFullResponseSchema
)
from accounts.models import User, AdminProfile
from adminpanel.auth_utils import get_tokens_for_user, authenticate_admin
from adminpanel.permissions import admin_required, admin_role_required, admin_permission_check
from axes.models import AccessLog
from axes.utils import reset
import logging

from adminpanel.services import IPRestrictionService

logger = logging.getLogger(__name__)


# Auth router (public endpoints)
auth_router = Router(tags=['Admin Authentication'])





@auth_router.get("/ip-check", response={200: dict, 403: dict})
def admin_ip_check(request):
    """
    Public endpoint to check if IP is allowed for admin access
    """
    from ipware import get_client_ip
    from adminpanel.services import IPRestrictionService
    
    client_ip, is_routable = get_client_ip(request)
    
    if client_ip is None:
        client_ip = "Unknown"
    
    # Check if IP is allowed using database configuration
    is_allowed, message = IPRestrictionService.is_ip_allowed(request)
    
    if is_allowed:
        logger.info(f"IP check ALLOWED for: {client_ip}")
        config = IPRestrictionService.get_config()
        return 200, {
            "status": "allowed",
            "client_ip": client_ip,
            "message": message,
            "config_mode": config.enabled,
            "allowed_ips_count": IPRestrictionService.get_allowed_ips().count(),
            "recent_blocks": IPRestrictionService.get_blocked_logs_count()
        }
    else:
        logger.warning(f"IP check BLOCKED for: {client_ip}")
        config = IPRestrictionService.get_config()
        return 403, {
            "error": "IP_NOT_ALLOWED",
            "message": message,
            "client_ip": client_ip,
            "config_mode": config.enabled,
            "allowed_ips_count": IPRestrictionService.get_allowed_ips().count(),
            "status": 403
        }












@auth_router.post("/login", response={200: AuthResponseSchema, 401: MessageSchema, 429: MessageSchema, 403: MessageSchema})
def admin_login(request, data: AdminLoginSchema):
    """Admin login endpoint - only for admin users"""
    
    # Check if IP is allowed for admin API using IPRestrictionService
    from ipware import get_client_ip
    
    client_ip, is_routable = get_client_ip(request)
    
    # Use IPRestrictionService directly
    is_allowed, message = IPRestrictionService.is_ip_allowed(request)
    
    if not is_allowed:
        logger.warning(f"Admin login attempt from unauthorized IP: {client_ip}")
        return 403, {
            "message": "Access Denied",
            "detail": message
        }
    
    # Check if IP is locked out by Axes - Try multiple import approaches
    is_locked = False
    try:
        # Approach 1: For axes >= 6.0.0
        from axes.handlers.proxy import AxesProxyHandler
        handler = AxesProxyHandler()
        is_locked = handler.is_locked(request)
    except ImportError:
        try:
            # Approach 2: For older versions
            from axes.handlers.default import AxesHandler
            is_locked = AxesHandler.is_locked(request, None)
        except ImportError:
            try:
                # Approach 3: Direct database check
                from axes.models import AccessAttempt
                from axes.utils import get_client_username, get_client_ip_address
                
                ip_address = get_client_ip_address(request)
                username = get_client_username(request)
                
                # Check if there's a lockout for this IP/username
                attempts = AccessAttempt.objects.filter(
                    ip_address=ip_address,
                    username=username,
                    failures_since_start__gte=getattr(settings, 'AXES_FAILURE_LIMIT', 5)
                )
                is_locked = attempts.exists()
                
            except ImportError:
                # Axes not available or different structure
                logger.warning("Axes not available, skipping lock check")
                is_locked = False
    
    if is_locked:
        logger.warning(f"Login attempted from locked-out IP: {client_ip}")
        return 429, {
            "message": "Too many failed login attempts",
            "detail": "Your IP has been temporarily locked. Please try again later."
        }
    
    # Verify reCAPTCHA
    if not verify_recaptcha(data.captcha_token):
        # Log failed attempt for Axes
        log_axes_failure(request, data.email)
        return 400, {
            "message": "Invalid CAPTCHA. Please try again.",
        }
    
    # FIX: Pass the request object to authenticate_admin
    user = authenticate_admin(request, data.email, data.password)
    
    if user is None:
        # Log failed attempt for Axes
        log_axes_failure(request, data.email)
        logger.warning(f"Failed login attempt for email: {data.email} from IP: {client_ip}")
        
        return 401, {
            "message": "Invalid credentials or not an admin account",
            "detail": "Only admin users can access this system"
        }
    
    # Ensure admin profile exists
    if not hasattr(user, 'admin_profile'):
        try:
            AdminProfile.objects.create(user=user)
        except Exception as e:
            logger.error(f"Admin profile creation error: {str(e)}")
            return 401, {
                "message": "Admin profile error",
                "detail": str(e)
            }
    
    # Log successful login for Axes
    log_axes_success(request, user)
    
    # Generate tokens
    tokens = get_tokens_for_user(user)
    
    logger.info(f"Admin login successful for user: {user.email} from IP: {client_ip}")
    
    return 200, {
        "user": AdminUserSchema.from_orm(user),
        "tokens": tokens,
        "profile": AdminProfileSchema.from_orm(user.admin_profile),
        "message": "Login successful"
    }

def log_axes_failure(request, username):
    """Log login failure to Axes with multiple fallback approaches"""
    try:
        # Approach 1: For axes >= 6.0.0
        from axes.handlers.proxy import AxesProxyHandler
        handler = AxesProxyHandler()
        handler.user_login_failure(credentials={'username': username}, request=request)
    except ImportError:
        try:
            # Approach 2: For older versions
            from axes.handlers.default import AxesHandler
            AxesHandler.user_login_failed(sender=None, request=request, credentials={"username": username})
        except ImportError:
            try:
                # Approach 3: Manual logging
                from axes.models import AccessAttempt
                from axes.utils import get_client_ip_address
                
                ip_address = get_client_ip_address(request)
                attempt, created = AccessAttempt.objects.get_or_create(
                    ip_address=ip_address,
                    username=username,
                    defaults={
                        'failures_since_start': 1,
                        'get_data': '',
                        'post_data': '',
                        'http_accept': request.META.get('HTTP_ACCEPT', ''),
                        'path_info': request.path,
                        'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                    }
                )
                if not created:
                    attempt.failures_since_start += 1
                    attempt.save()
            except ImportError:
                pass  # Axes not available

def log_axes_success(request, user):
    """Log successful login to Axes with multiple fallback approaches"""
    try:
        # Approach 1: For axes >= 6.0.0
        from axes.handlers.proxy import AxesProxyHandler
        handler = AxesProxyHandler()
        
        # Try different method names
        if hasattr(handler, 'reset_failure'):
            # For newer versions
            from axes.utils import get_client_ip_address, get_client_username
            ip_address = get_client_ip_address(request)
            username = get_client_username(request)
            handler.reset_failure(ip_address=ip_address, username=username)
        elif hasattr(handler, 'reset'):
            # Alternative method
            handler.reset(request=request)
        elif hasattr(handler, 'user_login_success'):
            # Some versions use this
            handler.user_login_success(request=request, user=user)
        else:
            # Fallback: just reset attempts
            from axes.models import AccessAttempt
            from axes.utils import get_client_ip_address, get_client_username
            ip_address = get_client_ip_address(request)
            username = get_client_username(request)
            AccessAttempt.objects.filter(ip_address=ip_address, username=username).delete()
            
    except ImportError:
        try:
            # Approach 2: For older versions
            from axes.handlers.default import AxesHandler
            if hasattr(AxesHandler, 'reset_failure'):
                from axes.utils import get_client_ip_address, get_client_username
                ip_address = get_client_ip_address(request)
                username = get_client_username(request)
                AxesHandler.reset_failure(ip_address=ip_address, username=username)
            elif hasattr(AxesHandler, 'reset'):
                AxesHandler.reset(request=request)
            elif hasattr(AxesHandler, 'user_login_success'):
                AxesHandler.user_login_success(sender=None, request=request, user=user)
            else:
                # Fallback for older versions
                from axes.models import AccessAttempt
                from axes.utils import get_client_ip_address, get_client_username
                ip_address = get_client_ip_address(request)
                username = get_client_username(request)
                AccessAttempt.objects.filter(ip_address=ip_address, username=username).delete()
                
        except ImportError:
            try:
                # Approach 3: Direct database cleanup
                from axes.models import AccessAttempt
                from axes.utils import get_client_ip_address, get_client_username
                ip_address = get_client_ip_address(request)
                username = get_client_username(request)
                AccessAttempt.objects.filter(ip_address=ip_address, username=username).delete()
            except ImportError:
                pass  # Axes not available


@auth_router.post("/logout", auth=JWTAuth(), response=MessageSchema)
@admin_required
def admin_logout(request):
    """Logout admin user"""
    return {
        "message": "Logout successful",
        "detail": "Token has been invalidated on client side"
    }

@auth_router.get("/me", auth=JWTAuth(), response=AdminFullResponseSchema)
@admin_required
def get_current_admin(request):
    """Get current authenticated admin user with profile"""
    return {
        "user": AdminUserSchema.from_orm(request.auth),
        "profile": AdminProfileSchema.from_orm(request.auth.admin_profile)
    }


# Protected admin routes
admin_router = Router(tags=['Admin Panel'])


@admin_router.get("/dashboard", response=MessageSchema)
@admin_required
def admin_dashboard(request):
    """Admin dashboard endpoint"""
    user = request.auth
    return {
        "message": f"Welcome to Admin Dashboard, {user.full_name}",
        "detail": f"Role: {user.admin_profile.role}"
    }


@admin_router.get("/profile", response=AdminProfileSchema)
@admin_required
def get_admin_profile(request):
    """Get admin profile details"""
    return request.auth.admin_profile


@admin_router.patch("/profile", response={200: AdminProfileSchema, 400: MessageSchema})
@admin_required
def update_admin_profile(request, department: str = None, notes: str = None):
    """Update admin profile"""
    try:
        profile = request.auth.admin_profile
        
        if department is not None:
            profile.department = department
        if notes is not None:
            profile.notes = notes
        
        profile.save()
        return 200, profile
    except Exception as e:
        logger.error(f"Profile update error: {str(e)}")
        return 400, {"message": "Update failed", "detail": str(e)}


# Seller management endpoints (only for admins with permission)
@admin_router.get("/sellers/pending", response=MessageSchema)
@admin_required
@admin_permission_check('can_manage_sellers')
def get_pending_sellers(request):
    """Get pending seller applications (requires can_manage_sellers permission)"""
    return {
        "message": "Pending sellers endpoint",
        "detail": "Admin has permission to manage sellers"
    }


# Customer management endpoints
@admin_router.get("/customers", response=MessageSchema)
@admin_required
@admin_permission_check('can_manage_customers')
def get_customers(request):
    """Get customers list (requires can_manage_customers permission)"""
    return {
        "message": "Customers endpoint",
        "detail": "Admin has permission to manage customers"
    }


# Product management endpoints
@admin_router.get("/products", response=MessageSchema)
@admin_required
@admin_permission_check('can_manage_products')
def get_products(request):
    """Get products list (requires can_manage_products permission)"""
    return {
        "message": "Products endpoint",
        "detail": "Admin has permission to manage products"
    }


# Order management endpoints
@admin_router.get("/orders", response=MessageSchema)
@admin_required
@admin_permission_check('can_manage_orders')
def get_orders(request):
    """Get orders list (requires can_manage_orders permission)"""
    return {
        "message": "Orders endpoint",
        "detail": "Admin has permission to manage orders"
    }


# SuperAdmin only endpoint
@admin_router.get("/superadmin", response=MessageSchema)
@admin_required
@admin_role_required(['SUPERADMIN'])
def superadmin_panel(request):
    """SuperAdmin only endpoint"""
    return {
        "message": "SuperAdmin Panel",
        "detail": "Access granted to SuperAdmin only"
    }


def verify_recaptcha(captcha_token):
    """Verify reCAPTCHA token with Google"""
    url = 'https://www.google.com/recaptcha/api/siteverify'
    payload = {
        'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
        'response': captcha_token,
    }
    try:
        res = requests.post(url, data=payload, timeout=5)
        result = res.json()
        return result.get('success', False)
    except requests.RequestException as e:
        logger.error(f"reCAPTCHA verification failed: {str(e)}")
        return False
