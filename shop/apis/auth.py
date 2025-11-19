# api/auth.py
from ninja_extra import api_controller, route
from ninja_jwt.controller import TokenObtainPairController
from ninja_jwt.tokens import RefreshToken
from ninja_jwt.authentication import JWTAuth
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from pydantic import ValidationError as PydanticValidationError

from shop.schemas.auth_schemas import (
    LoginSchema,
    RegisterSchema,
    AuthResponseSchema,
    UserResponseSchema,
    MessageSchema,
    ErrorSchema,
)
from accounts.models import User


@api_controller("/auth", tags=["Authentication"])
class AuthController:

    @route.post("/register", response={200: AuthResponseSchema, 400: ErrorSchema}, auth=None)
    def register(self, request, data: RegisterSchema):
        """Register a new customer user"""
        try:
            if User.objects.filter(email=data.email).exists():
                return 400, ErrorSchema(
                    error="User already exists",
                    detail="A user with this email already exists",
                )

            with transaction.atomic():
                user = User.objects.create_user(
                    email=data.email,
                    password=data.password,
                    first_name=data.first_name,
                    last_name=data.last_name,
                    phone_number=data.phone_number,
                    user_type=User.UserTypes.CUSTOMER,
                )

                refresh = RefreshToken.for_user(user)

                user_data = UserResponseSchema(
                    id=user.id,
                    first_name=user.first_name,
                    last_name=user.last_name,
                    email=user.email,
                    user_type=user.user_type,
                    is_verified=user.is_verified,
                    phone_number=user.phone_number,
                )

                response_data = AuthResponseSchema(
                    access=str(refresh.access_token),
                    refresh=str(refresh),
                    user=user_data,
                )

                return 200, response_data

        except Exception as e:
            return 400, ErrorSchema(error="Registration failed", detail=str(e))

    @route.post(
        "/login", 
        response={200: AuthResponseSchema, 400: ErrorSchema, 401: ErrorSchema},
        auth=None
    )
    def login(self, request, data: LoginSchema):
        """Login user and return JWT tokens"""
        try:
            user = authenticate(email=data.email, password=data.password)

            if not user:
                return 401, ErrorSchema(
                    error="Invalid credentials",
                    detail="Please check your email and password",
                )

            if not user.is_active:
                return 401, ErrorSchema(
                    error="Account deactivated",
                    detail="Your account has been deactivated",
                )

            refresh = RefreshToken.for_user(user)

            user_data = UserResponseSchema(
                id=user.id,
                first_name=user.first_name,
                last_name=user.last_name,
                email=user.email,
                user_type=user.user_type,
                is_verified=user.is_verified,
                phone_number=user.phone_number,
            )

            response_data = AuthResponseSchema(
                access=str(refresh.access_token), 
                refresh=str(refresh), 
                user=user_data
            )

            return 200, response_data

        except Exception as e:
            return 400, ErrorSchema(error="Login failed", detail=str(e))

    @route.post("/logout", response={200: MessageSchema, 400: ErrorSchema}, auth=None)
    def logout(self, request):
        """Logout user"""
        try:
            return 200, MessageSchema(message="Successfully logged out", success=True)
        except Exception as e:
            return 400, ErrorSchema(error="Logout failed", detail=str(e))

    @route.get("/me", response={200: UserResponseSchema, 401: ErrorSchema}, auth=JWTAuth())
    def get_current_user(self, request):
        """Get current authenticated user"""
        try:
            # Use the user from JWT authentication
            user = request.auth
            
            # If using TokenUser, get the actual user object
            from ninja_jwt.models import TokenUser
            if isinstance(user, TokenUser):
                from django.contrib.auth import get_user_model
                User = get_user_model()
                user = User.objects.get(id=user.id)
            
            user_data = UserResponseSchema(
                id=user.id,
                first_name=user.first_name,
                last_name=user.last_name,
                email=user.email,
                user_type=user.user_type,
                is_verified=user.is_verified,
                phone_number=user.phone_number,
            )

            return 200, user_data

        except Exception as e:
            print(f"Error in get_current_user: {str(e)}")
            return 401, ErrorSchema(error="Authentication required", detail=str(e))


# JWT Controller
@api_controller("/auth", tags=["Authentication"])
class JWTController(TokenObtainPairController):
    """Inherits default JWT endpoints from TokenObtainPairController"""
    
    @route.post("/refresh", auth=None)
    def refresh_token(self, request, refresh):
        """Refresh access token"""
        return super().refresh_token(request, refresh)