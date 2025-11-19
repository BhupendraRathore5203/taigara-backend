from ninja.security import HttpBearer
from ninja.errors import HttpError
from django.contrib.auth.models import Permission
import jwt
from django.conf import settings
from accounts.models import User


class IsAdminUser(HttpBearer):
    """Check if user is an admin"""
    
    def authenticate(self, request, token):
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
            user_id = payload.get('user_id')
            user = User.objects.get(id=user_id)
            
            if not user.is_authenticated or user.user_type != User.UserTypes.ADMIN:
                raise HttpError(403, "User is not an admin")
            
            request.user = user
            request.auth = user  # Also set request.auth
            return user
        except jwt.InvalidTokenError:
            raise HttpError(401, "Invalid token")
        except User.DoesNotExist:
            raise HttpError(401, "User not found")


class IsSuperAdminUser(HttpBearer):
    """Check if user is a super admin"""
    
    def authenticate(self, request, token):
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
            user_id = payload.get('user_id')
            user = User.objects.get(id=user_id)
            
            if not user.is_authenticated or user.user_type != User.UserTypes.ADMIN:
                raise HttpError(403, "User is not an admin")
            
            admin_profile = user.admin_profile
            if admin_profile.role != 'SUPERADMIN':
                raise HttpError(403, "User is not a super admin")
            
            request.user = user
            return user
        except jwt.InvalidTokenError:
            raise HttpError(401, "Invalid token")
        except User.DoesNotExist:
            raise HttpError(401, "User not found")


class CanManageAdmins(HttpBearer):
    """Check if user has permission to manage admins"""
    
    def authenticate(self, request, token):
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
            user_id = payload.get('user_id')
            user = User.objects.get(id=user_id)
            
            if not user.is_authenticated or user.user_type != User.UserTypes.ADMIN:
                raise HttpError(403, "User is not an admin")
            
            # Check for manage_users permission
            if not user.has_perm('users.manage_users'):
                raise HttpError(403, "User does not have permission to manage admins")
            
            request.user = user
            return user
        except jwt.InvalidTokenError:
            raise HttpError(401, "Invalid token")
        except User.DoesNotExist:
            raise HttpError(401, "User not found")


class HasPermission:
    """Check if user has a specific permission"""
    
    def __init__(self, permission_codename):
        self.permission_codename = permission_codename
    
    def __call__(self, request):
        if not request.user.is_authenticated:
            raise HttpError(401, "User not authenticated")
        
        if not request.user.has_perm(f'users.{self.permission_codename}'):
            raise HttpError(403, f"User does not have {self.permission_codename} permission")
        
        return True