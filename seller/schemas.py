from typing import Optional, List, Dict, Any
from ninja import Schema, File
from datetime import datetime
from decimal import Decimal

# Seller Category Schemas
class SellerCategorySchema(Schema):
    id: int
    name: str
    display_name: str
    description: str
    icon: str
    default_commission_rate: Decimal
    is_active: bool
    product_count: int

class SellerCategoryDetailSchema(SellerCategorySchema):
    required_product_fields: Dict[str, Any]
    optional_product_fields: Dict[str, Any]
    min_product_price: Decimal
    created_at: datetime
    updated_at: datetime

# Seller Registration Schemas
class SellerRegistrationStep1Schema(Schema):
    """Step 1: Basic Information"""
    email: str
    password: str
    confirm_password: str
    first_name: str
    last_name: str
    phone_number: str
    business_name: str
    seller_category_id: int

class SellerRegistrationStep2Schema(Schema):
    """Step 2: Business Details"""
    business_type: str
    business_address: str
    business_description: str
    website: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None

class SellerRegistrationStep3Schema(Schema):
    """Step 3: Bank Details"""
    bank_account_number: str
    bank_name: str
    ifsc_code: str
    account_holder_name: str

class SellerDocumentUploadSchema(Schema):
    """Document upload"""
    document_type: str  # 'business_license', 'gst_certificate', 'identity_proof', 'address_proof'

class SellerListSchema(Schema):
    id: int
    email: str
    full_name: str
    business_name: str
    seller_category: Optional[str]
    status: str
    verified_at: Optional[datetime]
    total_products: int
    total_sales: Decimal
    rating: Decimal
    created_at: datetime

class SellerDetailSchema(SellerListSchema):
    phone_number: Optional[str]
    business_type: str
    gst_number: Optional[str]
    pan_number: Optional[str]
    business_address: str
    business_description: str
    website: Optional[str]
    commission_rate: Decimal
    bank_account_number: Optional[str]
    bank_name: Optional[str]
    registration_step: int
    registration_completed: bool
    approved_by: Optional[str]
    approved_at: Optional[datetime]
    rejection_reason: Optional[str]

class SellerApprovalSchema(Schema):
    """Admin approves/rejects seller"""
    action: str  # 'approve' or 'reject'
    notes: Optional[str] = None
    commission_rate: Optional[Decimal] = None

class SellerStatusUpdateSchema(Schema):
    """Update seller status"""
    status: str  # 'APPROVED', 'SUSPENDED', 'UNDER_REVIEW'
    reason: Optional[str] = None


class SellerCategorySchema(Schema):
    id: int
    name: str
    display_name: str
    description: Optional[str] = None
    icon: Optional[str] = None
    default_commission_rate: float
    min_product_price: float

class SellerRegistrationStepTwoSchema(Schema):
    seller_category_id: int
    business_name: str
    business_type: str
    business_address: str
    business_description: Optional[str] = None