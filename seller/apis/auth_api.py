"""
Seller panel API routes for registration, authentication, and profile management
"""

from ninja_jwt.authentication import JWTAuth
from ninja import Router
from django.contrib.auth import authenticate
from ninja_jwt.tokens import RefreshToken

from seller.utils.email_utils import send_seller_welcome_email
from seller.all_schemas.auth_schemas import *
from seller.auth import get_tokens_for_seller, authenticate_seller
from seller.permissions import seller_required
from seller.audit_logger import SellerAuditLogger 
from accounts.models import User, SellerProfile

audit_logger = SellerAuditLogger()

# Public Auth router
seller_auth_router = Router(tags=['Seller Authentication'])


@seller_auth_router.post("/login", response={200: AuthResponseSchema, 401: MessageSchema})
def seller_login(request, data: SellerLoginSchema):
    """
    Seller login endpoint
    """
    
    user = authenticate_seller(data.email, data.password)
    
    if user is None:
        audit_logger.log_login(None, success=False)
        return 401, {
            "message": "Invalid credentials",
            "detail": "Email or password is incorrect, or account is not a seller account"
        }
    
    # Ensure seller profile exists
    if not hasattr(user, 'seller_profile'):
        try:
            SellerProfile.objects.create(user=user)
        except Exception as e:
            audit_logger.log_login(user, success=False)
            return 401, {
                "message": "Seller profile error",
                "detail": str(e)
            }
    
    # Generate tokens
    tokens = get_tokens_for_seller(user)
    
    # Use the schemas directly - they will handle datetime serialization automatically
    user_data = SellerUserSchema.from_orm(user)
    profile_data = SellerProfileSchema.from_orm(user.seller_profile)
    
    audit_logger.log_login(user, success=True)
    
    return 200, {
        "user": user_data,
        "profile": profile_data,
        "tokens": tokens,
        "message": "Login successful"
    }

@seller_auth_router.post("/register", response={201: AuthRegisterResponseSchema, 400: MessageSchema})
def seller_register(request, data: SellerRegisterSchema):    
    # Check if user already exists
    if User.objects.filter(email=data.email).exists():
        return 400, {
            "message": "Registration failed",
            "detail": "User with this email already exists"
        }
    
    try:
        # Create user with proper seller type
        user = User.objects.create_user(
            email=data.email,
            password=data.password,
            first_name=data.first_name,
            last_name=data.last_name,
            user_type=User.UserTypes.SELLER,  # Use the enum value
        )
        
        
        seller_profile = user.seller_profile
        
        
        # Create seller profile
        # seller_profile = SellerProfile(
        #     user=user,
        #     status=SellerProfile.SellerStatus.UNDER_REVIEW  # Default status
        # )
        
        # if seller_profile.save():
        #     return 400, {
        #     "message": "Registration failed",
        #     "detail": "Seller Creation error"
        # }
        
        # Generate tokens
        tokens = get_tokens_for_seller(user)
        
        # Send welcome email (uncomment when ready)
        # send_seller_welcome_email(user, seller_profile)
        
        # Log registration (uncomment when ready)
        # audit_logger.log_registration(user, success=True)
        
        return 201, {
            "success": True,
            "message": "Registration successful",
            "user": SellerUserSchema.from_orm(user),
            "profile": SellerProfileSchema.from_orm(seller_profile),
            "tokens": tokens
        }
        
    except Exception as e:
        # Clean up if user was created but profile failed
        if 'user' in locals():
            user.delete()
            
        # Log registration failure (uncomment when ready)
        # audit_logger.log_registration(None, success=False)
        
        return 400, {
            "message": "Registration failed",
            "detail": str(e)
        }


@seller_auth_router.post("/token/refresh", response={200: TokenSchema, 401: MessageSchema})
@seller_required
def refresh_token(request, data: TokenRefreshSchema):
    """
    Refresh JWT token
    """
    try:
        refresh = RefreshToken(data.refresh)
        user_id = refresh['user_id']
        user = User.objects.get(id=user_id)
        
        # Verify it's a seller user
        if user.user_type != User.UserTypes.SELLER:
            return 401, {"message": "Invalid user type"}
            
        new_tokens = get_tokens_for_seller(user)
        return 200, new_tokens
        
    except Exception as e:
        return 401, {"message": "Token refresh failed", "detail": str(e)}





# Protected seller routes
seller_router = Router(tags=['Seller Protected Authentication'], auth=JWTAuth())


@seller_router.post("/logout", response=MessageSchema)
@seller_required
def seller_logout(request):
    """
    Logout seller user
    
    Note: Logout is handled client-side by discarding the token.
    This endpoint can be used for audit logging on server side.
    """
    audit_logger.log_logout(request.user, success=True)
    
    return {
        "message": "Logout successful",
        "detail": "Token has been invalidated on client side"
    }


@seller_router.get("/me", response=SellerFullResponseSchema)
@seller_required
def get_current_seller(request):
    """Get current authenticated seller with profile"""
    user = request.auth
    
    # Ensure seller profile exists
    if not hasattr(user, 'seller_profile'):
        seller_profile = SellerProfile.objects.create(user=user)
    else:
        seller_profile = user.seller_profile
        
    return {
        "user": SellerUserSchema.from_orm(user),
        "profile": SellerProfileSchema.from_orm(seller_profile)
    }