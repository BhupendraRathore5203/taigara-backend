from ninja import Router
from core.models.settings import SiteSettings
from core.schemas import SiteSettingsSchema, MessageSchema

router = Router(tags=['Site Settings - Public'])


@router.get("/settings/", response=SiteSettingsSchema)
def get_site_settings(request):
    """
    Get current site settings - Public endpoint
    No authentication required - everyone can view settings
    """
    settings_obj = SiteSettings.load()
    if not settings_obj.id:
        settings_obj.save()
    return settings_obj