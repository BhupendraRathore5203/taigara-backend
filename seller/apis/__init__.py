"""
URL configuration for seller panel API
Include this in your main urls.py
"""

from django.urls import path
from ninja import NinjaAPI
from .auth_api import seller_auth_router, seller_router
from .on_boarding_api import seller_onboarding_router
# seller_registration_router

# Create seller API instance
seller_api = NinjaAPI(
    title="Seller Panel API",
    description="API for seller registration, authentication, and panel management",
    urls_namespace="seller_api",
    version="1.0.0",
)


seller_api.add_router("auth/", seller_auth_router)
seller_api.add_router("", seller_router)
seller_api.add_router("onboarding/", seller_onboarding_router)
# seller_api.add_router("seller-panel/registration/", seller_registration_router)
