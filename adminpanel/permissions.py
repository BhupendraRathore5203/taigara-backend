from typing import Callable, Any
from functools import wraps
from ninja.errors import HttpError
from django.http import HttpRequest
from accounts.models import User

def admin_required(func: Callable) -> Callable:
    """Decorator to ensure only admin users can access the endpoint"""
    @wraps(func)
    def wrapper(request: HttpRequest, *args: Any, **kwargs: Any) -> Any:
        user = request.auth
        
        if not user or not user.is_authenticated:
            raise HttpError(401, "Authentication required")
        
        if user.user_type != User.UserTypes.ADMIN:
            raise HttpError(403, "Admin access required")
        
        if not user.is_active:
            raise HttpError(403, "Account is disabled")
        
        return func(request, *args, **kwargs)
    
    return wrapper

def admin_role_required(roles: list):
    """Decorator to check specific admin role"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(request: HttpRequest, *args: Any, **kwargs: Any) -> Any:
            user = request.auth
            
            if not user or not user.is_authenticated:
                raise HttpError(401, "Authentication required")
            
            if user.user_type != User.UserTypes.ADMIN:
                raise HttpError(403, "Admin access required")
            
            if not hasattr(user, 'admin_profile'):
                raise HttpError(403, "Admin profile not found")
            
            if user.admin_profile.role not in roles:
                raise HttpError(403, f"Required role: {', '.join(roles)}")
            
            return func(request, *args, **kwargs)
        
        return wrapper
    return decorator

def admin_permission_check(permission_field: str):
    """Decorator to check specific admin permission"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(request: HttpRequest, *args: Any, **kwargs: Any) -> Any:
            user = request.auth
            
            if not user or not user.is_authenticated:
                raise HttpError(401, "Authentication required")
            
            if user.user_type != User.UserTypes.ADMIN:
                raise HttpError(403, "Admin access required")
            
            if not hasattr(user, 'admin_profile'):
                raise HttpError(403, "Admin profile not found")
            
            if not getattr(user.admin_profile, permission_field, False):
                raise HttpError(403, f"Missing permission: {permission_field}")
            
            return func(request, *args, **kwargs)
        
        return wrapper
    return decorator
