from ninja_extra import NinjaExtraAPI
from ninja_jwt.controller import NinjaJWTDefaultController

from shop.apis.auth import AuthController, JWTController

shop_api = NinjaExtraAPI(
    title="TAIGARA SHOP API",
    version="1.0.0",  # Unique version
    urls_namespace="shop_api",  # Unique namespace
    description="🚀 Shop API for Taigara",
)
# public_api.add_router("/site", sitesettings_router)


shop_api.register_controllers(AuthController, JWTController)
shop_api.register_controllers(NinjaJWTDefaultController)