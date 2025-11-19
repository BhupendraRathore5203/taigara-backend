"""
Schemas for seller registration and authentication
"""

from typing import Optional
from pydantic import BaseModel, EmailStr, validator, Field
from decimal import Decimal


class SellerRegisterSchema(BaseModel):
    """Schema for seller registration"""
    email: EmailStr
    password: str = Field(..., min_length=8)
    first_name: str = Field(..., min_length=2, max_length=256)
    last_name: str = Field(..., min_length=2, max_length=256)
    
    @validator('password')
    def password_strength(cls, v):
        """Validate password strength"""
        if not any(char.isupper() for char in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(char.isdigit() for char in v):
            raise ValueError('Password must contain at least one digit')
        if not any(char in '!@#$%^&*()_+-=[]{}|;:,.<>?' for char in v):
            raise ValueError('Password must contain at least one special character')
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "email": "seller@example.com",
                "password": "SecurePass@123",
                "first_name": "John",
                "last_name": "Doe"
            }
        }


from typing import Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field, field_serializer
from decimal import Decimal
from datetime import datetime


class SellerUserSchema(BaseModel):
    """Schema for seller user details"""
    id: int
    email: str
    first_name: str
    last_name: str
    phone_number: Optional[str] = None
    is_active: bool
    is_verified: bool
    user_type: str
    date_joined: datetime
    
    @field_serializer('date_joined')
    def serialize_date_joined(self, date_joined: datetime, _info):
        return date_joined.isoformat()
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }


class SellerProfileSchema(BaseModel):
    """Schema for seller profile details"""
    user_id: int
    business_name: str
    business_type: str
    status: str
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    business_address: str
    business_description: Optional[str] = None
    website: Optional[str] = None
    commission_rate: Decimal
    total_products: int
    total_sales: Decimal
    rating: Decimal
    registration_step: int
    registration_completed: bool
    created_at: datetime
    updated_at: datetime
    
    @field_serializer('created_at', 'updated_at')
    def serialize_dates(self, dt: datetime, _info):
        return dt.isoformat()
    
    @field_serializer('commission_rate', 'total_sales', 'rating')
    def serialize_decimal(self, value: Decimal, _info):
        return float(value)
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: float(v),
        }


class TokenSchema(BaseModel):
    """Schema for tokens"""
    refresh: str
    access: str


class AuthResponseSchema(BaseModel):
    """Schema for authentication response"""
    user: SellerUserSchema
    profile: SellerProfileSchema
    tokens: TokenSchema
    message: str


class AuthRegisterResponseSchema(BaseModel):
    """Schema for registration response"""
    success: bool
    message: str
    user: SellerUserSchema
    profile: SellerProfileSchema
    tokens: TokenSchema


class SellerFullResponseSchema(BaseModel):
    """Schema for full seller response with user and profile"""
    user: SellerUserSchema
    profile: SellerProfileSchema


class MessageSchema(BaseModel):
    """Schema for message responses"""
    message: str
    detail: Optional[str] = None


class TokenRefreshSchema(BaseModel):
    """Schema for token refresh"""
    refresh: str


class SellerLoginSchema(BaseModel):
    """Schema for seller login"""
    email: EmailStr
    password: str
