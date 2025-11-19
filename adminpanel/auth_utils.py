from django.contrib.auth import authenticate
from ninja_jwt.tokens import RefreshToken
from typing import Dict, Optional
from accounts.models import User
import logging

logger = logging.getLogger(__name__)

def get_tokens_for_user(user: User) -> Dict[str, str]:
    """Generate JWT tokens for admin user"""
    try:
        refresh = RefreshToken.for_user(user)
        
        # Add custom claims
        refresh['email'] = user.email
        refresh['user_type'] = user.user_type
        refresh['is_verified'] = user.is_verified
        
        # Safely get admin profile role
        if hasattr(user, 'admin_profile') and user.admin_profile:
            refresh['role'] = user.admin_profile.role
        else:
            refresh['role'] = None
        
        return {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }
    except Exception as e:
        logger.error(f"Error generating tokens for user {user.email}: {str(e)}")
        raise

def authenticate_admin(request, email: str, password: str) -> Optional[User]:
    """
    Authenticate admin user with email, password and request for Axes compatibility
    """
    try:
        # Use authenticate with request parameter for Axes compatibility
        user = authenticate(request=request, username=email, password=password)
        
        if user is None:
            logger.warning(f"Authentication failed for email: {email}")
            return None
        
        # Verify user is an admin
        if user.user_type != User.UserTypes.ADMIN:
            logger.warning(f"Non-admin user attempted login: {email}")
            return None
        
        if not user.is_active:
            logger.warning(f"Inactive user attempted login: {email}")
            return None
        
        logger.info(f"Admin authentication successful for: {email}")
        return user
        
    except Exception as e:
        logger.error(f"Authentication error for {email}: {str(e)}")
        return None