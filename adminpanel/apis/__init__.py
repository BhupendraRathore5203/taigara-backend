from ninja_extra import NinjaExtraAPI
from ninja_jwt.controller import NinjaJWTDefaultController
from adminpanel.apis.permissions import IsAdminUser, IsSuperAdminUser
from ninja_jwt.authentication import JWTAuth
from .auth_api import auth_router, admin_router
from .settings_api import router as settings_router
from .social_media_api import router as social_media_router
from .admin_management_api import router as admin_management_router
from .seller_management_api import router as seller_router
from .product_api import router as product_management_router
from .brand_api import router as brand_management_router

admin_api = NinjaExtraAPI(
    title="TAIGARA ADMIN API",
    version="2.0.0",  # Keep this unique
    urls_namespace="admin_api",  # Keep this unique
    description="🚀 Admin API for Taigara",
)

admin_api.register_controllers(NinjaJWTDefaultController)

admin_api.add_router("/auth", auth_router)
admin_api.add_router("/admin/", admin_router, auth=JWTAuth())
admin_api.add_router("/core", settings_router, auth=JWTAuth())
admin_api.add_router("/core", social_media_router, auth=JWTAuth())
admin_api.add_router("/management", admin_management_router, auth=IsSuperAdminUser())
admin_api.add_router("/sellers", seller_router, auth=IsSuperAdminUser())
admin_api.add_router("/products", product_management_router, auth=IsAdminUser())
admin_api.add_router("/brands", brand_management_router, auth=JWTAuth())
