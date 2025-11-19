from ninja_extra import NinjaExtraAPI
from .site_settings_api import router as sitesettings_router

public_api = NinjaExtraAPI(
    title="TAIGARA PUBLIC API",
    version="1.0.0",  # Unique version
    urls_namespace="public_api",  # Unique namespace
    description="🚀 Public API for Taigara",
)
public_api.add_router("/site", sitesettings_router)
