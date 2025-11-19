"""
Seller authentication utilities for JWT token generation and seller authentication
"""

from django.contrib.auth import authenticate
from ninja_jwt.tokens import RefreshToken
from typing import Dict
from accounts.models import User


def get_tokens_for_seller(user: User) -> Dict[str, str]:
    """Generate JWT tokens for seller user"""
    refresh = RefreshToken.for_user(user)
    
    # Add custom claims
    refresh['email'] = user.email
    refresh['user_type'] = user.user_type
    refresh['is_verified'] = user.is_verified
    
    # Safely get seller profile data
    if hasattr(user, 'seller_profile'):
        refresh['business_name'] = user.seller_profile.business_name
        refresh['seller_status'] = user.seller_profile.status
    else:
        refresh['business_name'] = None
        refresh['seller_status'] = None
    
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


def authenticate_seller(email: str, password: str) -> User:
    """Authenticate seller user with email and password"""
    try:
        user = authenticate(username=email, password=password)
        
        if user is None:
            return None
        
        # Verify user is a seller
        if user.user_type != User.UserTypes.SELLER:
            return None
        
        if not user.is_active:
            return None
        
        return user
    except Exception:
        return None