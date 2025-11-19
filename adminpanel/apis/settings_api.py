# core/api.py
from ninja import Router, File
from ninja.files import UploadedFile
from ninja_jwt.authentication import JWTAuth
from core.models.settings import SiteSettings
from core.schemas import SiteSettingsSchema, SiteSettingsUpdateSchema, MessageSchema
from adminpanel.permissions import admin_required, admin_permission_check

router = Router(tags=['Site Settings'])



def build_absolute_uri(request, relative_url):
    """
    Build absolute URI from relative URL
    """
    if not relative_url:
        return None
    
    # Remove leading slash if present to avoid double slashes
    relative_url = relative_url.lstrip('/')
    
    # Get the current scheme and domain
    scheme = request.scheme  # http or https
    domain = request.get_host()  # domain with port if needed
    
    return f"{scheme}://{domain}/{relative_url}"


@router.get("/settings", response=SiteSettingsSchema)
@admin_required
def get_site_settings(request):
    """Get current site settings."""
    settings_obj = SiteSettings.load()
    if not settings_obj.id:
        settings_obj.save()
    return settings_obj


@router.patch("/settings", response={200: SiteSettingsSchema, 400: MessageSchema})
@admin_required
# @admin_permission_check('can_manage_settings')
def update_site_settings(request, data: SiteSettingsUpdateSchema):
    """
    Update site settings (requires can_manage_settings permission)
    """
    try:
        settings = SiteSettings.load()
        
        # Update fields if provided
        for field, value in data.dict(exclude_unset=True).items():
            if hasattr(settings, field):
                setattr(settings, field, value)
        
        settings.save()
        return 200, settings
    
    except Exception as e:
        return 400, {
            "message": "Failed to update site settings",
            "detail": str(e)
        }


@router.post("/settings/upload-logo", response={200: SiteSettingsSchema, 400: MessageSchema})
@admin_required
# @admin_permission_check('can_manage_settings')
def upload_logo(request, logo: UploadedFile = File(...)):
    """
    Upload site logo
    """
    try:
        settings = SiteSettings.load()
        
        # Delete old logo if exists
        if settings.logo:
            settings.logo.delete(save=False)
        
        # Save new logo
        settings.logo = logo
        settings.save()
        
        return 200, settings
    
    except Exception as e:
        return 400, {
            "message": "Failed to upload logo",
            "detail": str(e)
        }


@router.post("/settings/upload-favicon", response={200: SiteSettingsSchema, 400: MessageSchema})
@admin_required
# @admin_permission_check('can_manage_settings')
def upload_favicon(request, favicon: UploadedFile = File(...)):
    """
    Upload site favicon
    """
    try:
        settings = SiteSettings.load()
        
        # Delete old favicon if exists
        if settings.favicon:
            settings.favicon.delete(save=False)
        
        # Save new favicon
        settings.favicon = favicon
        settings.save()
        
        return 200, settings
    
    except Exception as e:
        return 400, {
            "message": "Failed to upload favicon",
            "detail": str(e)
        }


@router.delete("/settings/delete-logo", response=MessageSchema)
@admin_required
@admin_permission_check('can_manage_settings')
def delete_logo(request):
    """Delete site logo"""
    try:
        settings = SiteSettings.load()
        if settings.logo:
            settings.logo.delete()
            settings.save()
            return {"message": "Logo deleted successfully"}
        return {"message": "No logo to delete"}
    except Exception as e:
        return {"message": "Failed to delete logo", "detail": str(e)}


@router.delete("/settings/delete-favicon", response=MessageSchema)
@admin_required
@admin_permission_check('can_manage_settings')
def delete_favicon(request):
    """Delete site favicon"""
    try:
        settings = SiteSettings.load()
        if settings.favicon:
            settings.favicon.delete()
            settings.save()
            return {"message": "Favicon deleted successfully"}
        return {"message": "No favicon to delete"}
    except Exception as e:
        return {"message": "Failed to delete favicon", "detail": str(e)}
