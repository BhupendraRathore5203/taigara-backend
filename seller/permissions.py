"""
Permission decorators and checks for seller panel
Updated for Django Ninja JWT (using request.user)
"""

from functools import wraps
from ninja.errors import HttpError
from accounts.models import User


def seller_required(func):
    """
    Decorator to ensure user is a seller
    """
    @wraps(func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            raise HttpError(401, "Not authenticated")
        
        user = request.user
        
        if user.user_type != User.UserTypes.SELLER:
            raise HttpError(403, "Only sellers can access this resource")
        
        if not user.is_active:
            raise HttpError(403, "Seller account is inactive")
        
        return func(request, *args, **kwargs)
    
    return wrapper


def seller_status_required(allowed_statuses: list):
    """
    Decorator to check if seller has specific status
    Allowed statuses: ['PENDING', 'APPROVED', 'SUSPENDED', 'REJECTED', 'UNDER_REVIEW']
    """
    def decorator(func):
        @wraps(func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                raise HttpError(401, "Not authenticated")
            
            user = request.user
            
            if user.user_type != User.UserTypes.SELLER:
                raise HttpError(403, "Only sellers can access this resource")
            
            if not hasattr(user, 'seller_profile'):
                raise HttpError(403, "Seller profile not found")
            
            seller_status = user.seller_profile.status
            
            if seller_status not in allowed_statuses:
                raise HttpError(403, f"Seller status must be one of {allowed_statuses}, current: {seller_status}")
            
            return func(request, *args, **kwargs)
        
        return wrapper
    return decorator


def seller_permission_check(permission_codename: str):
    """
    Decorator to check if seller has specific permission
    """
    def decorator(func):
        @wraps(func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                raise HttpError(401, "Not authenticated")
            
            user = request.user
            
            if user.user_type != User.UserTypes.SELLER:
                raise HttpError(403, "Only sellers can access this resource")
            
            if not user.has_perm(f'accounts.{permission_codename}'):
                raise HttpError(403, f"Permission '{permission_codename}' required")
            
            return func(request, *args, **kwargs)
        
        return wrapper
    return decorator


# Convenience decorators for common seller status checks
def approved_seller_required(func):
    """Decorator for approved sellers only"""
    return seller_status_required(['APPROVED'])(func)


def active_seller_required(func):
    """Decorator for active sellers (approved or under review)"""
    return seller_status_required(['APPROVED', 'UNDER_REVIEW'])(func)


# Usage examples:
"""
@api.post("/products/")
@seller_required
@approved_seller_required
def create_product(request, payload: ProductSchema):
    # Only approved sellers can create products
    pass

@api.get("/analytics/")
@seller_required
@active_seller_required
def get_analytics(request):
    # Active sellers (approved or under review) can view analytics
    pass

@api.put("/profile/")
@seller_required
@seller_status_required(['APPROVED', 'PENDING', 'UNDER_REVIEW'])
def update_profile(request, payload: ProfileSchema):
    # Sellers with these statuses can update their profile
    pass

@api.get("/reports/")
@seller_required
@seller_permission_check('can_generate_reports')
def generate_reports(request):
    # Sellers with specific permission can generate reports
    pass
"""