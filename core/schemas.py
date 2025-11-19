# core/schemas.py
from ninja import Schema, File
from ninja.files import UploadedFile
from typing import Optional
from datetime import datetime

class SiteSettingsSchema(Schema):
    id: int | None = None
    site_name: str
    site_tagline: str | None = None
    site_description: str | None = None

    logo: str | None = None
    favicon: str | None = None

    contact_email: str | None = None
    support_email: str | None = None
    contact_phone: str | None = None
    whatsapp_number: str | None = None

    address_line1: str | None = None
    address_line2: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    pincode: str | None = None

    business_hours: str | None = None
    google_analytics_id: str | None = None
    facebook_pixel_id: str | None = None

    enable_reviews: bool = True
    enable_wishlist: bool = True
    enable_compare: bool = True
    enable_newsletter: bool = True

    maintenance_mode: bool = False
    maintenance_message: str | None = None

    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def resolve_logo(obj, context):
        request = context["request"]
        if obj.logo:
            return request.build_absolute_uri(obj.logo.url)
        return None

    @staticmethod
    def resolve_favicon(obj, context):
        request = context["request"]
        if obj.favicon:
            return request.build_absolute_uri(obj.favicon.url)
        return None
    
    
    
class SiteSettingsUpdateSchema(Schema):
    """Schema for updating site settings"""
    # Basic Information
    site_name: Optional[str] = None
    site_tagline: Optional[str] = None
    site_description: Optional[str] = None
    
    # Contact Information
    contact_email: Optional[str] = None
    support_email: Optional[str] = None
    contact_phone: Optional[str] = None
    whatsapp_number: Optional[str] = None
    
    # Address
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    pincode: Optional[str] = None
    
    # Business Hours
    business_hours: Optional[str] = None
    
    # Analytics & Tracking
    google_analytics_id: Optional[str] = None
    facebook_pixel_id: Optional[str] = None
    
    # Features Toggle
    enable_reviews: Optional[bool] = None
    enable_wishlist: Optional[bool] = None
    enable_compare: Optional[bool] = None
    enable_newsletter: Optional[bool] = None
    
    # Maintenance Mode
    maintenance_mode: Optional[bool] = None
    maintenance_message: Optional[str] = None


class MessageSchema(Schema):
    """Generic message response"""
    message: str
    detail: Optional[str] = None





class SocialMediaSchema(Schema):
    """Schema for social media response"""
    id: int
    platform: str
    profile_url: str
    icon_class: str
    display_order: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class SocialMediaCreateSchema(Schema):
    """Schema for creating social media"""
    platform: str
    profile_url: str
    icon_class: Optional[str] = None
    display_order: Optional[int] = 0
    is_active: Optional[bool] = True


class SocialMediaUpdateSchema(Schema):
    """Schema for updating social media"""
    platform: Optional[str] = None
    profile_url: Optional[str] = None
    icon_class: Optional[str] = None
    display_order: Optional[int] = None
    is_active: Optional[bool] = None
