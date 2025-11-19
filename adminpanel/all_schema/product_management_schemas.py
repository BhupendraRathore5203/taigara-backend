from typing import List, Optional
from ninja import Schema, UploadedFile



# ============================================================================
# SCHEMAS (Request/Response Models)
# ============================================================================

# Schemas
class CategoryCreateSchema(Schema):
    name: str
    description: Optional[str] = None
    parent_id: Optional[int] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    meta_keywords: Optional[str] = None
    sort_order: int = 0
    is_active: bool = True
    is_featured: bool = False
    icon: UploadedFile
    banner_image: UploadedFile

class CategoryUpdateSchema(Schema):
    name: Optional[str] = None
    description: Optional[str] = None
    parent_id: Optional[int] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    meta_keywords: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None
    is_featured: Optional[bool] = None
    icon: Optional[UploadedFile] = None
    banner_image: Optional[UploadedFile] = None

class CategoryResponseSchema(Schema):
    id: int
    name: str
    slug: str
    description: Optional[str] = None
    parent_id: Optional[int] = None
    parent_name: Optional[str] = None
    is_active: bool
    is_featured: bool
    sort_order: int
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    icon_url: Optional[str] = None  # Secure icon URL
    icon_absolute_url: Optional[str] = None  # Secure icon URL
    banner_image_url: Optional[str] = None  # Secure banner URL
    banner_image_absolute_url: Optional[str] = None  # Secure banner URL
    product_count: int
    children_count: int
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

class AttributeCreateSchema(Schema):
    name: str
    code: str
    description: Optional[str] = None
    data_type: str  # text, number, boolean, select, multiselect, date
    input_type: str  # text_field, textarea, select_dropdown, checkbox, radio, date_picker
    is_required: bool = False
    is_filterable: bool = True
    is_comparable: bool = False
    is_searchable: bool = True
    sort_order: int = 0


class AttributeOptionSchema(Schema):
    value: str
    label: str
    sort_order: int = 0


class AttributeDetailSchema(Schema):
    id: int
    name: str
    code: str
    data_type: str
    input_type: str
    is_required: bool
    is_filterable: bool
    is_comparable: bool
    options: Optional[List[AttributeOptionSchema]] = None


class CategoryAttributeMappingSchema(Schema):
    attribute_id: int
    is_required: bool = False
    sort_order: int = 0


class ProductListSchema(Schema):
    id: str
    name: str
    sku: str
    category_name: str
    seller_name: str
    price: float
    discount_price: Optional[float]
    status: str
    is_active: bool
    average_rating: float
    total_reviews: int
    total_stock: int
    created_at: str


class ProductDetailSchema(Schema):
    id: str
    name: str
    slug: str
    sku: str
    barcode: Optional[str]
    category_id: int
    seller_id: int
    price: float
    cost_price: Optional[float]
    discount_price: Optional[float]
    discount_percentage: float
    description: str
    short_description: str
    status: str
    is_active: bool
    is_featured: bool
    is_best_seller: bool
    is_trending: bool
    meta_title: str
    meta_description: str
    meta_keywords: str
    tags: str
    average_rating: float
    total_reviews: int
    weight: Optional[float]
    length: Optional[float]
    width: Optional[float]
    height: Optional[float]
    created_at: str
    updated_at: str


class ProductCreateUpdateSchema(Schema):
    name: str
    sku: str
    barcode: Optional[str] = None
    category_id: int
    seller_id: int
    price: float
    cost_price: Optional[float] = None
    discount_price: Optional[float] = None
    discount_percentage: float = 0
    description: str
    short_description: Optional[str] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    meta_keywords: Optional[str] = None
    tags: Optional[str] = None
    weight: Optional[float] = None
    length: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    status: str = 'DRAFT'
    is_active: bool = True
    is_featured: bool = False
    is_best_seller: bool = False
    is_trending: bool = False


class InventoryUpdateSchema(Schema):
    warehouse_id: int
    quantity: int
    reorder_level: int = 0


class InventoryLogSchema(Schema):
    product_name: str
    warehouse_name: str
    movement_type: str
    quantity_change: int
    reference_number: Optional[str]
    notes: str
    created_at: str


class BulkProductActionSchema(Schema):
    product_ids: List[str]
    action: str  # 'activate', 'deactivate', 'feature', 'unfeature', 'mark_trending', 'unmark_trending'
    value: Optional[bool] = None
