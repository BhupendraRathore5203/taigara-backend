from ninja import Schema
from typing import Optional, List
from pydantic import EmailStr, field_validator

# Request Schemas
class AdminLoginSchema(Schema):
    email: str
    password: str
    captcha_token: Optional[str] = None

# Response Schemas
class TokenSchema(Schema):
    access: str
    refresh: str

class AdminUserSchema(Schema):
    id: int
    email: str
    first_name: str
    last_name: str
    user_type: str
    is_verified: bool
    is_staff: bool
    is_superuser: bool
    
    class Config:
        from_attributes = True

class AdminProfileSchema(Schema):
    role: str
    department: str
    employee_id: Optional[str] = None
    can_manage_sellers: bool
    can_manage_customers: bool
    can_manage_products: bool
    can_manage_orders: bool
    
    class Config:
        from_attributes = True

class AdminFullResponseSchema(Schema):
    user: AdminUserSchema
    profile: AdminProfileSchema

class AuthResponseSchema(Schema):
    user: AdminUserSchema
    tokens: TokenSchema
    profile: AdminProfileSchema
    message: str

class MessageSchema(Schema):
    message: str
    detail: Optional[str] = None







# ==================== Admin User Schemas ====================

class AdminUserCreateSchema(Schema):
    """Schema for creating a new admin user"""
    email: EmailStr
    first_name: str
    last_name: str
    phone_number: Optional[str] = None
    password: str
    
    @field_validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v


class AdminUserUpdateSchema(Schema):
    """Schema for updating admin user"""
    email: Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone_number: Optional[str] = None
    is_active: Optional[bool] = None


class AdminProfileCreateSchema(Schema):
    """Schema for creating admin profile"""
    role: str  # SUPERADMIN, ADMIN, MODERATOR, SUPPORT
    department: Optional[str] = None
    employee_id: Optional[str] = None
    can_manage_sellers: bool = True
    can_manage_customers: bool = True
    can_manage_products: bool = False
    can_manage_orders: bool = False
    is_primary_contact: bool = False
    notes: Optional[str] = None


class AdminProfileUpdateSchema(Schema):
    """Schema for updating admin profile"""
    role: Optional[str] = None
    department: Optional[str] = None
    can_manage_sellers: Optional[bool] = None
    can_manage_customers: Optional[bool] = None
    can_manage_products: Optional[bool] = None
    can_manage_orders: Optional[bool] = None
    is_primary_contact: Optional[bool] = None
    notes: Optional[str] = None


class AdminUserDetailSchema(Schema):
    """Schema for admin user details response"""
    id: int
    email: str
    first_name: str
    last_name: str
    full_name: str
    phone_number: Optional[str]
    is_active: bool
    is_verified: bool
    date_joined: str
    last_updated: str
    admin_profile: Optional[dict] = None
    groups: List[dict] = []
    permissions: List[dict] = []


# ==================== Permission Schemas ====================

class PermissionSchema(Schema):
    """Schema for permission"""
    id: int
    codename: str
    name: str
    content_type: str


class PermissionAssignSchema(Schema):
    """Schema for assigning permissions to user"""
    permission_ids: List[int]


# ==================== Group Schemas ====================

class GroupCreateSchema(Schema):
    """Schema for creating a group"""
    name: str
    description: Optional[str] = None
    permissions: Optional[List[int]] = []


class GroupUpdateSchema(Schema):
    """Schema for updating a group"""
    name: Optional[str] = None
    description: Optional[str] = None
    permissions: Optional[List[int]] = None


class GroupDetailSchema(Schema):
    """Schema for group details"""
    id: int
    name: str
    description: Optional[str] = None  # Make it optional with default
    permissions: List[dict]
    users_count: int


# ==================== Bulk Operations Schemas ====================

class BulkPermissionAssignSchema(Schema):
    """Schema for bulk assigning permissions to users"""
    user_ids: List[int]
    permission_ids: List[int]


class BulkGroupAssignSchema(Schema):
    """Schema for bulk assigning groups to users"""
    user_ids: List[int]
    group_ids: List[int]


class BulkStatusUpdateSchema(Schema):
    """Schema for bulk updating user status"""
    user_ids: List[int]
    is_active: bool


# ==================== Audit Log Schemas ====================

class AuditLogSchema(Schema):
    """Schema for audit log"""
    id: int
    admin_user: str
    action: str
    target_user: str
    target_model: str
    changes: dict
    timestamp: str
    ip_address: str