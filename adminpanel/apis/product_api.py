from datetime import timedelta
import math
from typing import Any, Dict, List, Optional
from django.shortcuts import get_object_or_404
from django.db import transaction, models
from django.core.mail import send_mail
from django.conf import settings
from ninja import Form, Router, File, Schema
from ninja.files import UploadedFile
from ninja.errors import HttpError
from django.db.models import Q, Sum, Count, Avg, F
from django.utils import timezone
import logging
from django.http import HttpResponse
from django.core.files.storage import default_storage
from ninja import File, UploadedFile
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
import os
import secrets
import time
from django.core.paginator import Paginator

from adminpanel.all_schema.product_management_schemas import *

from seller.models import (
    Brand,
    Category,
    Attribute,
    AttributeOption,
    CategoryAttribute,
    Product,
    ProductImage,
    ProductInventory,
    Warehouse,
    InventoryLog,
    Tag,
    ProductTag,
    ProductVariant,
    VariantAttribute,
    ProductReview,
    SEOOptimization,
)
from accounts.models import User, SellerProfile

logger = logging.getLogger(__name__)
router = Router(tags=["Admin Products Management"])


# ============================================================================
# PERMISSION CHECKER
# ============================================================================


def check_admin_permission(request):
    """Check if user is admin and can manage products"""
    if not request.user.is_authenticated:
        raise HttpError(401, "Authentication required")

    # Check if user is staff/admin
    if not request.user.is_staff or not request.user.is_superuser:
        raise HttpError(403, "Only admin users can access this endpoint")

    return True


# ============================================================================
# CATEGORY MANAGEMENT ENDPOINTS
# ============================================================================

# API Endpoints - Simplified without complex image handling
@router.get("/categories/", response=dict)
def list_categories_admin(
    request,
    search: Optional[str] = None,
    parent_id: Optional[str] = None,  # Change to string to handle 'null'
    is_active: Optional[str] = None,  # Change to string to handle boolean as string
    is_featured: Optional[str] = None,  # Change to string to handle boolean as string
    page: int = 1,
    page_size: int = 20,
):
    """Admin: List categories with filtering and pagination"""
    check_admin_permission(request)

    queryset = Category.objects.all()

    # Apply filters
    if search:
        queryset = queryset.filter(name__icontains=search)

    # Handle parent_id filter - support 'null' for root categories
    if parent_id is not None:
        if parent_id == "null":
            queryset = queryset.filter(parent__isnull=True)
        else:
            try:
                parent_id_int = int(parent_id)
                queryset = queryset.filter(parent_id=parent_id_int)
            except ValueError:
                pass

    # Handle boolean filters
    if is_active is not None:
        if is_active.lower() == "true":
            queryset = queryset.filter(is_active=True)
        elif is_active.lower() == "false":
            queryset = queryset.filter(is_active=False)

    if is_featured is not None:
        if is_featured.lower() == "true":
            queryset = queryset.filter(is_featured=True)
        elif is_featured.lower() == "false":
            queryset = queryset.filter(is_featured=False)

    # Count total before pagination
    total_count = queryset.count()

    # Apply ordering
    queryset = queryset.order_by("sort_order", "name")

    # Pagination
    paginator = Paginator(queryset, page_size)
    page_obj = paginator.get_page(page)
    categories = page_obj.object_list
    
    
    base_url = f"{request.scheme}://{request.get_host()}"

    # Prepare response data
    categories_data = []
    for category in categories:
        # Build absolute URLs for images
        icon_url = None
        if category.icon:
            icon_url = f"{base_url}{category.icon.url}"
        
        banner_image_url = None
        if category.banner_image:
            banner_image_url = f"{base_url}{category.banner_image.url}"

        category_data = {
            "id": category.id,
            "name": category.name,
            "description": category.description,
            "parent_id": category.parent_id,
            "parent_name": category.parent.name if category.parent else None,
            "is_active": category.is_active,
            "is_featured": category.is_featured,
            "sort_order": category.sort_order,
            "children_count": category.children.count(),
            "product_count": category.products.count(),
            "icon_absolute_url": icon_url,
            "banner_image_absolute_url": banner_image_url,
            "created_at": (
                category.created_at.isoformat() if category.created_at else None
            ),
            "updated_at": (
                category.updated_at.isoformat() if category.updated_at else None
            ),
        }
        categories_data.append(category_data)

    return {
        "data": categories_data,
        "pagination": {
            "total": total_count,
            "page": page,
            "page_size": page_size,
            "total_pages": paginator.num_pages,
        },
    }


# =======================
# GET STATISTICS
# =======================
@router.get("/categories/stats/", response=dict)
def get_categories_stats(request):
    """
    Admin: Get overall category statistics
    """
    check_admin_permission(request)

    total_categories = Category.objects.count()
    active_categories = Category.objects.filter(is_active=True).count()
    inactive_categories = Category.objects.filter(is_active=False).count()
    featured_categories = Category.objects.filter(is_featured=True).count()
    main_categories = Category.objects.filter(parent__isnull=True).count()

    # Get total products across all categories
    total_products = (
        Category.objects.aggregate(total=Count("products", distinct=True))["total"] or 0
    )

    return {
        "total_categories": total_categories,
        "active_categories": active_categories,
        "inactive_categories": inactive_categories,
        "featured_categories": featured_categories,
        "main_categories": main_categories,
        "total_products": total_products,
    }


# =======================
# GET SINGLE CATEGORY
# =======================
@router.get("/categories/{category_id}/", response=dict)
def get_category_admin(request, category_id: int):
    """Admin: Get detailed category information"""
    check_admin_permission(request)

    category = get_object_or_404(
        Category.objects.select_related("parent").annotate(
            product_count=Count("products", distinct=True),
            children_count=Count("children", distinct=True),
        ),
        id=category_id,
    )

    return {
        "id": category.id,
        "name": category.name,
        "slug": category.slug,
        "description": category.description,
        "parent_id": category.parent_id,
        "parent_name": category.parent.name if category.parent else None,
        "is_active": category.is_active,
        "is_featured": category.is_featured,
        "sort_order": category.sort_order,
        "meta_title": category.meta_title,
        "meta_description": category.meta_description,
        "icon_url": category.icon.url if category.icon else None,
        "icon_absolute_url": (
            request.build_absolute_uri(category.icon.url) if category.icon else None
        ),
        "banner_image_url": (
            category.banner_image.url if category.banner_image else None
        ),
        "banner_image_absolute_url": (
            request.build_absolute_uri(category.banner_image.url)
            if category.banner_image
            else None
        ),
        "product_count": category.product_count,
        "children_count": category.children_count,
        "created_at": category.created_at.isoformat(),
        "updated_at": category.updated_at.isoformat(),
    }


# =======================
# CREATE CATEGORY
# =======================
@router.post("/categories/", response=dict)
def create_category_admin(
    request,
    name: str = Form(...),
    description: Optional[str] = Form(None),
    parent_id: Optional[str] = Form(None),
    meta_title: Optional[str] = Form(None),
    meta_description: Optional[str] = Form(None),
    meta_keywords: Optional[str] = Form(None),
    sort_order: int = Form(0),
    is_active: bool = Form(True),
    is_featured: bool = Form(False),
    icon: UploadedFile = File(...),
    banner_image: UploadedFile = File(...),
):
    """Admin: Create new category with mandatory images"""
    check_admin_permission(request)

    # Convert empty string to None
    if parent_id == "" or parent_id == "null":
        parent_id = None
    elif parent_id is not None:
        try:
            parent_id = int(parent_id)
        except (ValueError, TypeError):
            raise HttpError(400, "Invalid parent_id format")

    # Validate file types
    allowed_image_types = ["image/jpeg", "image/png", "image/webp", "image/svg+xml"]

    if icon.content_type not in allowed_image_types:
        raise HttpError(
            400, f"Invalid icon file type. Allowed: {', '.join(allowed_image_types)}"
        )

    if banner_image.content_type not in allowed_image_types:
        raise HttpError(
            400,
            f"Invalid banner image file type. Allowed: {', '.join(allowed_image_types)}",
        )

    # Validate file sizes (2MB for icon, 5MB for banner)
    if icon.size > 2 * 1024 * 1024:
        raise HttpError(400, "Icon file too large. Maximum size is 2MB")

    if banner_image.size > 5 * 1024 * 1024:
        raise HttpError(400, "Banner image too large. Maximum size is 5MB")

    parent = None
    if parent_id:
        parent = get_object_or_404(Category, id=parent_id)

    # Create category
    category = Category.objects.create(
        name=name,
        description=description or "",
        parent=parent,
        meta_title=meta_title or name[:60],
        meta_description=meta_description or "",
        meta_keywords=meta_keywords or "",
        sort_order=sort_order,
        is_active=is_active,
        is_featured=is_featured,
    )

    # Save images
    category.icon.save(icon.name, icon)
    category.banner_image.save(banner_image.name, banner_image)
    category.save()

    logger.info(f"Category created: {category.name} (ID: {category.id})")

    return {
        "id": category.id,
        "name": category.name,
        "slug": category.slug,
        "description": category.description,
        "parent_id": category.parent_id,
        "parent_name": category.parent.name if category.parent else None,
        "is_active": category.is_active,
        "is_featured": category.is_featured,
        "sort_order": category.sort_order,
        "meta_title": category.meta_title,
        "meta_description": category.meta_description,
        "icon_url": category.icon.url if category.icon else None,
        "icon_absolute_url": (
            request.build_absolute_uri(category.icon.url) if category.icon else None
        ),
        "banner_image_url": (
            category.banner_image.url if category.banner_image else None
        ),
        "banner_image_absolute_url": (
            request.build_absolute_uri(category.banner_image.url)
            if category.banner_image
            else None
        ),
        "product_count": 0,
        "children_count": 0,
        "created_at": category.created_at.isoformat(),
        "updated_at": category.updated_at.isoformat(),
    }


# =======================
# UPDATE CATEGORY
# =======================
@router.put("/categories/{category_id}/", response=dict)
def update_category_admin(
    request,
    category_id: int,
    name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    parent_id: Optional[str] = Form(None),
    meta_title: Optional[str] = Form(None),
    meta_description: Optional[str] = Form(None),
    meta_keywords: Optional[str] = Form(None),
    sort_order: Optional[int] = Form(None),
    is_active: Optional[bool] = Form(None),
    is_featured: Optional[bool] = Form(None),
    icon: Optional[UploadedFile] = File(None),
    banner_image: Optional[UploadedFile] = File(None),
):
    """Admin: Update category"""
    check_admin_permission(request)

    category = get_object_or_404(
        Category.objects.select_related("parent").annotate(
            product_count=Count("products", distinct=True),
            children_count=Count("children", distinct=True),
        ),
        id=category_id,
    )

    # Update fields
    if name is not None:
        category.name = name
    if description is not None:
        category.description = description
    if meta_title is not None:
        category.meta_title = meta_title
    if meta_description is not None:
        category.meta_description = meta_description
    if meta_keywords is not None:
        category.meta_keywords = meta_keywords
    if sort_order is not None:
        category.sort_order = sort_order
    if is_active is not None:
        category.is_active = is_active
    if is_featured is not None:
        category.is_featured = is_featured

    # Handle parent change
    if parent_id is not None and parent_id != "":
        if parent_id == 0:
            category.parent = None
        else:
            if parent_id == category.id:
                raise HttpError(400, "Category cannot be its own parent")
            parent = get_object_or_404(Category, id=parent_id)
            category.parent = parent

    # Handle image updates
    if icon is not None:
        allowed_image_types = ["image/jpeg", "image/png", "image/webp", "image/svg+xml"]
        if icon.content_type not in allowed_image_types:
            raise HttpError(
                400,
                f"Invalid icon file type. Allowed: {', '.join(allowed_image_types)}",
            )
        if icon.size > 2 * 1024 * 1024:
            raise HttpError(400, "Icon file too large. Maximum size is 2MB")

        if category.icon and os.path.isfile(category.icon.path):
            os.remove(category.icon.path)
        category.icon.save(icon.name, icon)

    if banner_image is not None:
        allowed_image_types = ["image/jpeg", "image/png", "image/webp"]
        if banner_image.content_type not in allowed_image_types:
            raise HttpError(
                400,
                f"Invalid banner image file type. Allowed: {', '.join(allowed_image_types)}",
            )
        if banner_image.size > 5 * 1024 * 1024:
            raise HttpError(400, "Banner image too large. Maximum size is 5MB")

        if category.banner_image and os.path.isfile(category.banner_image.path):
            os.remove(category.banner_image.path)
        category.banner_image.save(banner_image.name, banner_image)

    category.save()

    logger.info(f"Category updated: {category.name} (ID: {category.id})")

    return {
        "id": category.id,
        "name": category.name,
        "slug": category.slug,
        "description": category.description,
        "parent_id": category.parent_id,
        "parent_name": category.parent.name if category.parent else None,
        "is_active": category.is_active,
        "is_featured": category.is_featured,
        "sort_order": category.sort_order,
        "meta_title": category.meta_title,
        "meta_description": category.meta_description,
        "icon_url": category.icon.url if category.icon else None,
        "icon_absolute_url": (
            request.build_absolute_uri(category.icon.url) if category.icon else None
        ),
        "banner_image_url": (
            category.banner_image.url if category.banner_image else None
        ),
        "banner_image_absolute_url": (
            request.build_absolute_uri(category.banner_image.url)
            if category.banner_image
            else None
        ),
        "product_count": category.product_count,
        "children_count": category.children_count,
        "created_at": category.created_at.isoformat(),
        "updated_at": category.updated_at.isoformat(),
    }


# =======================
# DELETE CATEGORY
# =======================
@router.delete("/categories/{category_id}/", response=dict)
def delete_category_admin(request, category_id: int):
    """Admin: Delete category (only if no products/children)"""
    check_admin_permission(request)

    category = get_object_or_404(Category, id=category_id)

    if category.products.exists():
        raise HttpError(
            400, "Cannot delete category with products. Move or delete products first."
        )

    if category.children.exists():
        raise HttpError(
            400,
            "Cannot delete category with subcategories. Delete subcategories first.",
        )

    category_name = category.name

    # Delete images
    if category.icon and os.path.isfile(category.icon.path):
        os.remove(category.icon.path)
    if category.banner_image and os.path.isfile(category.banner_image.path):
        os.remove(category.banner_image.path)

    category.delete()

    logger.info(f"Category deleted: {category_name} (ID: {category_id})")

    return {"message": f"Category '{category_name}' deleted successfully"}


# =======================
# BULK UPDATE CATEGORIES
# =======================
@router.post("/categories/bulk-update/", response=dict)
def bulk_update_categories(
    request,
    category_ids: List[int] = Form(...),
    action: str = Form(...),
):
    """
    Admin: Bulk update multiple categories
    Actions: activate, deactivate, feature, unfeature, delete
    """
    check_admin_permission(request)

    if not category_ids:
        raise HttpError(400, "No category IDs provided")

    categories = Category.objects.filter(id__in=category_ids)

    if not categories.exists():
        raise HttpError(404, "No categories found with provided IDs")

    if action == "activate":
        categories.update(is_active=True)
        message = f"{categories.count()} categories activated"
    elif action == "deactivate":
        categories.update(is_active=False)
        message = f"{categories.count()} categories deactivated"
    elif action == "feature":
        categories.update(is_featured=True)
        message = f"{categories.count()} categories featured"
    elif action == "unfeature":
        categories.update(is_featured=False)
        message = f"{categories.count()} categories unfeatured"
    elif action == "delete":
        for cat in categories:
            if cat.products.exists():
                raise HttpError(
                    400, f"Category '{cat.name}' has products and cannot be deleted"
                )
            if cat.children.exists():
                raise HttpError(
                    400,
                    f"Category '{cat.name}' has subcategories and cannot be deleted",
                )

        count = categories.count()
        categories.delete()
        message = f"{count} categories deleted"
    else:
        raise HttpError(400, f"Invalid action: {action}")

    logger.info(f"Bulk action '{action}' performed on {len(category_ids)} categories")

    return {"message": message, "affected_count": categories.count()}


# ===========================
# MAP ATTRIBUTES TO CATEGORY 
# ===========================
class AttributeMappingPayload(Schema):
    mappings: List[dict]
    removed_attribute_ids: List[int] = []  # Add this field for removals

@router.post("/categories/{category_id}/attributes/", response=dict)
def map_attributes_to_category_admin(
    request, category_id: int, payload: AttributeMappingPayload
):
    """Admin: Map attributes to category with support for removals"""
    check_admin_permission(request)

    category = get_object_or_404(Category, id=category_id)
    mappings = payload.mappings
    removed_attribute_ids = payload.removed_attribute_ids

    created_count = 0
    updated_count = 0
    removed_count = 0

    with transaction.atomic():
        # Handle removals first
        if removed_attribute_ids:
            removed_count = CategoryAttribute.objects.filter(
                category=category,
                attribute_id__in=removed_attribute_ids
            ).delete()[0]

        # Handle updates and creations
        current_attribute_ids = []
        for mapping in mappings:
            attribute = get_object_or_404(Attribute, id=mapping["attribute_id"])
            current_attribute_ids.append(attribute.id)

            cat_attr, created = CategoryAttribute.objects.get_or_create(
                category=category,
                attribute=attribute,
                defaults={
                    "is_required": mapping.get("is_required", False),
                    "sort_order": mapping.get("sort_order", 0),
                },
            )

            if created:
                created_count += 1
            else:
                # Update existing mapping
                cat_attr.is_required = mapping.get("is_required", False)
                cat_attr.sort_order = mapping.get("sort_order", 0)
                cat_attr.save()
                updated_count += 1

        logger.info(
            f"Category attributes updated for {category.name}: "
            f"{created_count} created, {updated_count} updated, {removed_count} removed"
        )

    return {
        "message": f"Category attributes updated: {created_count} created, {updated_count} updated, {removed_count} removed",
        "category_id": category_id,
        "category_name": category.name,
        "created_count": created_count,
        "updated_count": updated_count,
        "removed_count": removed_count,
    }






# ===========================
# GET CATEGORY ATTRIBUTES
# ===========================
@router.get("/categories/{category_id}/attributes/", response=List[dict])
def get_category_attributes_admin(request, category_id: int):
    """Admin: Get attributes mapped to a category"""
    check_admin_permission(request)

    category = get_object_or_404(Category, id=category_id)
    
    category_attributes = CategoryAttribute.objects.filter(
        category=category
    ).select_related('attribute').prefetch_related('attribute__options')

    attributes_data = []
    for cat_attr in category_attributes:
        attribute = cat_attr.attribute
        attribute_data = {
            "id": attribute.id,
            "name": attribute.name,
            "code": attribute.code,
            "description": attribute.description,
            "data_type": attribute.data_type,
            "input_type": attribute.input_type,
            "is_required": cat_attr.is_required,
            "is_filterable": attribute.is_filterable,
            "is_comparable": attribute.is_comparable,
            "is_searchable": attribute.is_searchable,
            "sort_order": cat_attr.sort_order,
            "options": []
        }

        # Add options for select/multiselect attributes
        if attribute.data_type in ["select", "multiselect"]:
            attribute_data["options"] = [
                {
                    "id": opt.id,
                    "value": opt.value,
                    "label": opt.label,
                    "sort_order": opt.sort_order,
                }
                for opt in attribute.options.all().order_by("sort_order")
            ]

        attributes_data.append(attribute_data)

    return attributes_data

# ============================================================================
# ATTRIBUTE MANAGEMENT ENDPOINTS
# ============================================================================


class AttributeOptionSchema(Schema):
    value: str
    label: Optional[str] = None
    sort_order: Optional[int] = 0


class AttributeCreateSchema(Schema):
    name: str
    code: str
    description: Optional[str] = None
    data_type: str  # text, number, select, multiselect, boolean, date
    input_type: str  # text, number, select, radio, checkbox, textarea
    is_required: bool = False
    is_filterable: bool = False
    is_comparable: bool = False
    is_searchable: bool = False
    sort_order: int = 0
    options: Optional[List[AttributeOptionSchema]] = None


class AttributeUpdateSchema(Schema):
    name: Optional[str] = None
    description: Optional[str] = None
    is_required: Optional[bool] = None
    is_filterable: Optional[bool] = None
    is_comparable: Optional[bool] = None
    is_searchable: Optional[bool] = None
    sort_order: Optional[int] = None


class AttributeDetailSchema(Schema):
    id: int
    name: str
    code: str
    description: str
    data_type: str
    input_type: str
    is_required: bool
    is_filterable: bool
    is_comparable: bool
    is_searchable: bool
    sort_order: int
    created_at: str
    updated_at: str
    options: Optional[List[dict]] = None
    usage_count: int = 0


class AttributeListSchema(Schema):
    id: int
    name: str
    code: str
    data_type: str
    input_type: str
    is_required: bool
    is_filterable: bool
    is_comparable: bool
    usage_count: int
    created_at: str
    updated_at: str


class AttributeMappingSchema(Schema):
    attribute_id: int
    is_required: bool = False
    sort_order: int = 0


class BulkAttributeActionSchema(Schema):
    attribute_ids: List[int]
    action: str  # activate, deactivate, delete


@router.get("/attributes", response=dict)
def list_attributes_admin(
    request,
    search: Optional[str] = None,
    data_type: Optional[str] = None,
    input_type: Optional[str] = None,
    is_filterable: Optional[bool] = None,
    is_required: Optional[bool] = None,
    page: int = 1,
    page_size: int = 20,
):
    """Admin: List all attributes with filtering and pagination"""
    check_admin_permission(request)

    queryset = Attribute.objects.prefetch_related("options").all()

    # Apply filters
    if search:
        queryset = queryset.filter(name__icontains=search)

    if data_type:
        queryset = queryset.filter(data_type=data_type)

    if input_type:
        queryset = queryset.filter(input_type=input_type)

    if is_filterable is not None:
        queryset = queryset.filter(is_filterable=is_filterable)

    if is_required is not None:
        queryset = queryset.filter(is_required=is_required)

    # Count total before pagination
    total_count = queryset.count()

    # Apply ordering
    queryset = queryset.order_by("sort_order", "name")

    # Pagination
    paginator = Paginator(queryset, page_size)
    page_obj = paginator.get_page(page)
    attributes = page_obj.object_list

    # Calculate usage count for each attribute
    attributes_data = []
    for attr in attributes:
        usage_count = CategoryAttribute.objects.filter(attribute=attr).count()

        attribute_data = {
            "id": attr.id,
            "name": attr.name,
            "code": attr.code,
            "data_type": attr.data_type,
            "input_type": attr.input_type,
            "is_required": attr.is_required,
            "is_filterable": attr.is_filterable,
            "is_comparable": attr.is_comparable,
            "is_searchable": attr.is_searchable,
            "sort_order": attr.sort_order,
            "usage_count": usage_count,
            "created_at": attr.created_at.isoformat() if attr.created_at else None,
            "updated_at": attr.updated_at.isoformat() if attr.updated_at else None,
        }

        # Include options for select/multiselect attributes
        if attr.data_type in ["select", "multiselect"]:
            attribute_data["options"] = [
                {
                    "id": opt.id,
                    "value": opt.value,
                    "label": opt.label,
                    "sort_order": opt.sort_order,
                }
                for opt in attr.options.all().order_by("sort_order")
            ]

        attributes_data.append(attribute_data)

    return {
        "data": attributes_data,
        "pagination": {
            "total": total_count,
            "page": page,
            "page_size": page_size,
            "total_pages": paginator.num_pages,
        },
    }


@router.post("/attributes", response=AttributeDetailSchema)
def create_attribute_admin(request, payload: AttributeCreateSchema):
    """Admin: Create new attribute"""
    check_admin_permission(request)

    # Check if code already exists
    if Attribute.objects.filter(code=payload.code).exists():
        raise HttpError(400, f"Attribute code '{payload.code}' already exists")

    with transaction.atomic():
        # Create attribute
        attribute = Attribute.objects.create(
            name=payload.name,
            code=payload.code,
            description=payload.description or "",
            data_type=payload.data_type,
            input_type=payload.input_type,
            is_required=payload.is_required,
            is_filterable=payload.is_filterable,
            is_comparable=payload.is_comparable,
            is_searchable=payload.is_searchable,
            sort_order=payload.sort_order,
        )

        # Create options if provided and attribute type supports options
        if payload.options and payload.data_type in ["select", "multiselect"]:
            for idx, opt_data in enumerate(payload.options):
                AttributeOption.objects.create(
                    attribute=attribute,
                    value=opt_data.value,
                    label=opt_data.label or opt_data.value,
                    sort_order=opt_data.sort_order or idx,
                )

    logger.info(f"Attribute created: {attribute.name} (Code: {attribute.code})")

    # Return created attribute with options
    usage_count = CategoryAttribute.objects.filter(attribute=attribute).count()

    response_data = {
        "id": attribute.id,
        "name": attribute.name,
        "code": attribute.code,
        "description": attribute.description,
        "data_type": attribute.data_type,
        "input_type": attribute.input_type,
        "is_required": attribute.is_required,
        "is_filterable": attribute.is_filterable,
        "is_comparable": attribute.is_comparable,
        "is_searchable": attribute.is_searchable,
        "sort_order": attribute.sort_order,
        "created_at": (
            attribute.created_at.isoformat() if attribute.created_at else None
        ),
        "updated_at": (
            attribute.updated_at.isoformat() if attribute.updated_at else None
        ),
        "usage_count": usage_count,
    }

    if attribute.data_type in ["select", "multiselect"]:
        response_data["options"] = [
            {
                "id": opt.id,
                "value": opt.value,
                "label": opt.label,
                "sort_order": opt.sort_order,
            }
            for opt in attribute.options.all().order_by("sort_order")
        ]

    return response_data


@router.get("/attributes/{attribute_id}", response=AttributeDetailSchema)
def get_attribute_detail_admin(request, attribute_id: int):
    """Admin: Get attribute detail"""
    check_admin_permission(request)

    attribute = get_object_or_404(Attribute, id=attribute_id)
    attribute.options.prefetch_related("options")

    usage_count = CategoryAttribute.objects.filter(attribute=attribute).count()

    response_data = {
        "id": attribute.id,
        "name": attribute.name,
        "code": attribute.code,
        "description": attribute.description,
        "data_type": attribute.data_type,
        "input_type": attribute.input_type,
        "is_required": attribute.is_required,
        "is_filterable": attribute.is_filterable,
        "is_comparable": attribute.is_comparable,
        "is_searchable": attribute.is_searchable,
        "sort_order": attribute.sort_order,
        "created_at": (
            attribute.created_at.isoformat() if attribute.created_at else None
        ),
        "updated_at": (
            attribute.updated_at.isoformat() if attribute.updated_at else None
        ),
        "usage_count": usage_count,
    }

    if attribute.data_type in ["select", "multiselect"]:
        response_data["options"] = [
            {
                "id": opt.id,
                "value": opt.value,
                "label": opt.label,
                "sort_order": opt.sort_order,
            }
            for opt in attribute.options.all().order_by("sort_order")
        ]

    return response_data


@router.put("/attributes/{attribute_id}", response=AttributeDetailSchema)
def update_attribute_admin(request, attribute_id: int, payload: AttributeUpdateSchema):
    """Admin: Update attribute"""
    check_admin_permission(request)

    attribute = get_object_or_404(Attribute, id=attribute_id)

    update_fields = {}
    for field, value in payload.dict(exclude_unset=True).items():
        if value is not None:
            update_fields[field] = value

    if update_fields:
        for field, value in update_fields.items():
            setattr(attribute, field, value)
        attribute.save()

    logger.info(f"Attribute updated: {attribute.name} (ID: {attribute.id})")

    # Return updated attribute
    usage_count = CategoryAttribute.objects.filter(attribute=attribute).count()

    response_data = {
        "id": attribute.id,
        "name": attribute.name,
        "code": attribute.code,
        "description": attribute.description,
        "data_type": attribute.data_type,
        "input_type": attribute.input_type,
        "is_required": attribute.is_required,
        "is_filterable": attribute.is_filterable,
        "is_comparable": attribute.is_comparable,
        "is_searchable": attribute.is_searchable,
        "sort_order": attribute.sort_order,
        "created_at": (
            attribute.created_at.isoformat() if attribute.created_at else None
        ),
        "updated_at": (
            attribute.updated_at.isoformat() if attribute.updated_at else None
        ),
        "usage_count": usage_count,
    }

    if attribute.data_type in ["select", "multiselect"]:
        response_data["options"] = [
            {
                "id": opt.id,
                "value": opt.value,
                "label": opt.label,
                "sort_order": opt.sort_order,
            }
            for opt in attribute.options.all().order_by("sort_order")
        ]

    return response_data


@router.delete("/attributes/{attribute_id}")
def delete_attribute_admin(request, attribute_id: int):
    """Admin: Delete attribute"""
    check_admin_permission(request)

    attribute = get_object_or_404(Attribute, id=attribute_id)

    # Check if attribute is used in any category
    usage_count = CategoryAttribute.objects.filter(attribute=attribute).count()
    if usage_count > 0:
        raise HttpError(
            400, f"Cannot delete attribute. It is used in {usage_count} categories."
        )

    attribute_name = attribute.name
    attribute.delete()

    logger.info(f"Attribute deleted: {attribute_name} (ID: {attribute_id})")

    return {"message": f"Attribute '{attribute_name}' deleted successfully"}


@router.post("/attributes/{attribute_id}/options", response=dict)
def add_attribute_options_admin(request, attribute_id: int, payload: dict):
    """Admin: Add options to select/multiselect attribute"""
    check_admin_permission(request)

    attribute = get_object_or_404(Attribute, id=attribute_id)

    if attribute.data_type not in ["select", "multiselect"]:
        raise HttpError(
            400, "Options can only be added to select/multiselect attributes"
        )

    options = payload.get("options", [])

    if not options:
        raise HttpError(400, "No options provided")

    created_options = []
    with transaction.atomic():
        for idx, opt in enumerate(options):
            attr_opt = AttributeOption.objects.create(
                attribute=attribute,
                value=opt["value"],
                label=opt.get("label", opt["value"]),
                sort_order=opt.get("sort_order", idx),
            )
            created_options.append(
                {
                    "id": attr_opt.id,
                    "value": attr_opt.value,
                    "label": attr_opt.label,
                    "sort_order": attr_opt.sort_order,
                }
            )

    logger.info(f"Added {len(created_options)} options to attribute: {attribute.name}")

    return {
        "message": f"Added {len(created_options)} options",
        "options": created_options,
    }


@router.delete("/attributes/{attribute_id}/options/{option_id}")
def delete_attribute_option_admin(request, attribute_id: int, option_id: int):
    """Admin: Delete attribute option"""
    check_admin_permission(request)

    attribute = get_object_or_404(Attribute, id=attribute_id)
    option = get_object_or_404(AttributeOption, id=option_id, attribute=attribute)

    option_value = option.value
    option.delete()

    logger.info(f"Deleted option '{option_value}' from attribute: {attribute.name}")

    return {"message": f"Option '{option_value}' deleted successfully"}


@router.post("/attributes/bulk-action", response=dict)
def bulk_attribute_action_admin(request, payload: BulkAttributeActionSchema):
    """Admin: Bulk actions for attributes"""
    check_admin_permission(request)

    attribute_ids = payload.attribute_ids
    action = payload.action

    if not attribute_ids:
        raise HttpError(400, "No attribute IDs provided")

    attributes = Attribute.objects.filter(id__in=attribute_ids)

    if action == "delete":
        # Check if any attributes are used in categories
        used_attributes = []
        for attr in attributes:
            usage_count = CategoryAttribute.objects.filter(attribute=attr).count()
            if usage_count > 0:
                used_attributes.append(attr.name)

        if used_attributes:
            raise HttpError(
                400,
                f"Cannot delete attributes that are used in categories: {', '.join(used_attributes)}",
            )

        deleted_count = attributes.count()
        attribute_names = [attr.name for attr in attributes]
        attributes.delete()

        logger.info(f"Bulk deleted {deleted_count} attributes: {attribute_names}")

        return {"message": f"Successfully deleted {deleted_count} attributes"}

    else:
        raise HttpError(400, f"Unsupported action: {action}")


@router.get("/stats/attributes", response=dict)
def get_attribute_stats_admin(request):
    """Admin: Get attribute statistics"""
    check_admin_permission(request)

    total_attributes = Attribute.objects.count()

    # Count by data type
    data_type_stats = {}
    for data_type in Attribute.TYPE_CHOICES:
        count = Attribute.objects.filter(data_type=data_type[0]).count()
        data_type_stats[data_type[0]] = count

    # Count by usage
    most_used_attributes = (
        CategoryAttribute.objects.values("attribute_id", "attribute__name")
        .annotate(usage_count=models.Count("id"))
        .order_by("-usage_count")[:5]
    )

    most_used_list = []
    for item in most_used_attributes:
        most_used_list.append(
            {"name": item["attribute__name"], "usage_count": item["usage_count"]}
        )

    return {
        "total_attributes": total_attributes,
        "data_type_breakdown": data_type_stats,
        "most_used_attributes": most_used_list,
    }


# ============================================================================
# PRODUCT MANAGEMENT ENDPOINTS
# ============================================================================


class ProductAttributeValueSchema(Schema):
    attribute_id: int
    value: Any
    attribute_code: Optional[str] = None


class ProductCreateUpdateSchema(Schema):
    # Basic Information
    name: str
    description: str
    short_description: Optional[str] = ""
    category_id: int
    seller_id: int
    brand_id: Optional[int] = None  # Add brand support

    # SKU & Identifiers
    sku: Optional[str] = None
    barcode: Optional[str] = None

    # Pricing
    price: float
    cost_price: Optional[float] = None
    discount_price: Optional[float] = None
    discount_percentage: float = 0

    # Status & Visibility
    status: str = "DRAFT"
    is_active: bool = True
    is_featured: bool = False
    is_best_seller: bool = False
    is_trending: bool = False

    # SEO
    meta_title: Optional[str] = ""
    meta_description: Optional[str] = ""
    meta_keywords: Optional[str] = ""

    # Dimensions
    weight: Optional[float] = None
    length: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None

    # Tags
    tags: Optional[str] = ""

    # Dynamic attributes
    attributes: Optional[List[ProductAttributeValueSchema]] = []


class ProductDetailSchema(Schema):
    id: str
    name: str
    slug: str
    sku: str
    barcode: Optional[str]
    category_id: int
    seller_id: int
    brand_id: Optional[int]  # Add brand support
    brand_name: Optional[str]  # Add brand name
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
    attributes: List[Dict] = []


class BulkProductActionSchema(Schema):
    product_ids: List[str]
    action: str


# New endpoint to get category attributes for product form
@router.get("/categories/{category_id}/attributes-for-product/", response=List[dict])
def get_category_attributes_for_product(request, category_id: int):
    """Get attributes for a category to show in product form"""
    check_admin_permission(request)

    category = get_object_or_404(Category, id=category_id)

    # Get all attributes for this category and its parents
    category_attributes = (
        CategoryAttribute.objects.filter(category=category)
        .select_related("attribute")
        .prefetch_related("attribute__options")
    )

    attributes_data = []
    for cat_attr in category_attributes:
        attribute = cat_attr.attribute
        attribute_data = {
            "id": attribute.id,
            "name": attribute.name,
            "code": attribute.code,
            "data_type": attribute.data_type,
            "input_type": attribute.input_type,
            "is_required": cat_attr.is_required,
            "is_filterable": attribute.is_filterable,
            "options": [],
        }

        # Add options for select/multiselect attributes
        if attribute.data_type in ["select", "multiselect"]:
            attribute_data["options"] = [
                {"id": opt.id, "value": opt.value, "label": opt.label}
                for opt in attribute.options.all().order_by("sort_order")
            ]

        attributes_data.append(attribute_data)

    return attributes_data


@router.get("/products/", response=List[ProductListSchema])
def list_products_admin(
    request,
    category_id: Optional[int] = None,
    seller_id: Optional[int] = None,
    brand_id: Optional[int] = None,  # Add brand filter
    status: Optional[str] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
):
    """Admin: List all products with filtering"""
    check_admin_permission(request)

    queryset = Product.objects.select_related(
        "category", "seller", "brand"
    )  # Add brand

    if category_id:
        queryset = queryset.filter(category_id=category_id)

    if seller_id:
        queryset = queryset.filter(seller_id=seller_id)

    if brand_id:  # Add brand filter
        queryset = queryset.filter(brand_id=brand_id)

    if status:
        queryset = queryset.filter(status=status)

    if is_active is not None:
        queryset = queryset.filter(is_active=is_active)

    if search:
        queryset = queryset.filter(
            Q(name__icontains=search)
            | Q(sku__icontains=search)
            | Q(barcode__icontains=search)
        )

    queryset = queryset.order_by("-created_at")

    total = queryset.count()
    start = (page - 1) * page_size
    end = start + page_size
    products = queryset[start:end]

    return [
        {
            "id": str(prod.id),
            "name": prod.name,
            "sku": prod.sku,
            "category_name": prod.category.name,
            "seller_name": prod.seller.business_name,
            "brand_name": prod.brand.name if prod.brand else None,  # Add brand name
            "price": float(prod.price),
            "discount_price": (
                float(prod.discount_price) if prod.discount_price else None
            ),
            "status": prod.status,
            "is_active": prod.is_active,
            "average_rating": prod.average_rating,
            "total_reviews": prod.total_reviews,
            "total_stock": prod.get_total_stock(),
            "created_at": prod.created_at.isoformat(),
        }
        for prod in products
    ]


@router.get("/products/{product_id}/", response=ProductDetailSchema)
def get_product_admin(request, product_id: str):
    """Admin: Get detailed product information with attributes"""
    check_admin_permission(request)

    product = get_object_or_404(
        Product.objects.select_related("category", "seller__seller_profile"),
        id=product_id,
    )

    return get_product_detail_response(product)


@router.post("/products/", response=ProductDetailSchema)
def create_product_admin(request, payload: ProductCreateUpdateSchema):
    """Admin: Create new product with attributes"""
    check_admin_permission(request)

    category = get_object_or_404(Category, id=payload.category_id)
    seller = get_object_or_404(SellerProfile, id=payload.seller_id)

    # Handle brand if provided
    brand = None
    if payload.brand_id:
        brand = get_object_or_404(Brand, id=payload.brand_id)

    # Check if SKU is unique
    if Product.objects.filter(sku=payload.sku).exists():
        raise HttpError(400, f"SKU '{payload.sku}' already exists")

    with transaction.atomic():
        product = Product.objects.create(
            seller=seller,
            category=category,
            brand=brand,  # Add brand
            name=payload.name,
            sku=payload.sku,
            barcode=payload.barcode,
            description=payload.description,
            short_description=payload.short_description or "",
            price=payload.price,
            cost_price=payload.cost_price,
            discount_price=payload.discount_price,
            discount_percentage=payload.discount_percentage,
            meta_title=payload.meta_title or payload.name[:60],
            meta_description=payload.meta_description or "",
            meta_keywords=payload.meta_keywords or "",
            tags=payload.tags or "",
            weight=payload.weight,
            length=payload.length,
            width=payload.width,
            height=payload.height,
            status=payload.status,
            is_active=payload.is_active,
            is_featured=payload.is_featured,
            is_best_seller=payload.is_best_seller,
            is_trending=payload.is_trending,
        )

        # Save dynamic attributes
        if payload.attributes:
            for attr_data in payload.attributes:
                attribute = get_object_or_404(Attribute, id=attr_data.attribute_id)

                # Validate attribute belongs to product's category
                if not CategoryAttribute.objects.filter(
                    category=category, attribute=attribute
                ).exists():
                    continue

                # Save attribute value using EAV
                setattr(product.eav, attribute.code, attr_data.value)

        # Update brand product count if brand is assigned
        if brand:
            brand.update_product_count()

        logger.info(f"Product created: {product.name} (SKU: {product.sku})")

    return get_product_detail_response(product)


@router.put("/products/{product_id}/", response=ProductDetailSchema)
def update_product_admin(request, product_id: str, payload: ProductCreateUpdateSchema):
    """Admin: Update product"""
    check_admin_permission(request)

    product = get_object_or_404(Product, id=product_id)

    # Check SKU uniqueness if changed
    if payload.sku != product.sku and Product.objects.filter(sku=payload.sku).exists():
        raise HttpError(400, f"SKU '{payload.sku}' already exists")

    # Get old brand for count update
    old_brand = product.brand

    with transaction.atomic():
        product.name = payload.name
        product.sku = payload.sku
        product.barcode = payload.barcode or product.barcode
        product.category_id = payload.category_id
        product.seller_id = payload.seller_id

        # Handle brand update
        product.brand_id = payload.brand_id

        product.price = payload.price
        product.cost_price = payload.cost_price
        product.discount_price = payload.discount_price
        product.discount_percentage = payload.discount_percentage
        product.description = payload.description
        product.short_description = payload.short_description or ""
        product.meta_title = payload.meta_title or payload.name[:60]
        product.meta_description = payload.meta_description or ""
        product.meta_keywords = payload.meta_keywords or ""
        product.tags = payload.tags or ""
        product.weight = payload.weight
        product.length = payload.length
        product.width = payload.width
        product.height = payload.height
        product.status = payload.status
        product.is_active = payload.is_active
        product.is_featured = payload.is_featured
        product.is_best_seller = payload.is_best_seller
        product.is_trending = payload.is_trending
        product.save()

        # Update brand product counts if brand changed
        if old_brand and old_brand != product.brand:
            old_brand.update_product_count()
        if product.brand:
            product.brand.update_product_count()

        logger.info(f"Product updated: {product.name} (SKU: {product.sku})")

    return get_product_detail_response(product)


@router.delete("/products/{product_id}/", response=dict)
def delete_product_admin(request, product_id: str):
    """Admin: Delete product"""
    check_admin_permission(request)

    product = get_object_or_404(Product, id=product_id)

    product_name = product.name
    sku = product.sku

    product.delete()

    logger.info(f"Product deleted: {product_name} (SKU: {sku})")

    return {"message": f"Product '{product_name}' deleted successfully"}


@router.post("/products/bulk-action/", response=dict)
def bulk_product_action_admin(request, payload: BulkProductActionSchema):
    """Admin: Perform bulk actions on products"""
    check_admin_permission(request)

    products = Product.objects.filter(id__in=payload.product_ids)

    action_count = 0

    if payload.action == "activate":
        action_count = products.update(is_active=True)
        action_msg = "activated"

    elif payload.action == "deactivate":
        action_count = products.update(is_active=False)
        action_msg = "deactivated"

    elif payload.action == "feature":
        action_count = products.update(is_featured=True)
        action_msg = "marked as featured"

    elif payload.action == "unfeature":
        action_count = products.update(is_featured=False)
        action_msg = "unmarked as featured"

    elif payload.action == "mark_trending":
        action_count = products.update(is_trending=True)
        action_msg = "marked as trending"

    elif payload.action == "unmark_trending":
        action_count = products.update(is_trending=False)
        action_msg = "unmarked as trending"

    else:
        raise HttpError(400, f"Invalid action: {payload.action}")

    logger.info(f"Bulk action '{payload.action}': {action_count} products {action_msg}")

    return {
        "message": f"{action_count} products {action_msg}",
        "action": payload.action,
        "count": action_count,
    }


# ============================================================================
# INVENTORY MANAGEMENT ENDPOINTS
# ============================================================================


@router.get("/products/{product_id}/inventory/", response=List[dict])
def get_product_inventory_admin(request, product_id: str):
    """Admin: Get inventory across all warehouses"""
    check_admin_permission(request)

    product = get_object_or_404(Product, id=product_id)

    inventory = ProductInventory.objects.filter(product=product).select_related(
        "warehouse"
    )

    return [
        {
            "warehouse_id": inv.warehouse_id,
            "warehouse_name": inv.warehouse.name,
            "warehouse_code": inv.warehouse.code,
            "quantity": inv.quantity,
            "reorder_level": inv.reorder_level,
            "reorder_quantity": inv.reorder_quantity,
            "is_low_stock": inv.is_low_stock(),
        }
        for inv in inventory
    ]


@router.put("/products/{product_id}/inventory/", response=dict)
def update_product_inventory_admin(
    request, product_id: str, payload: InventoryUpdateSchema
):
    """Admin: Update inventory for specific warehouse"""
    check_admin_permission(request)

    product = get_object_or_404(Product, id=product_id)
    warehouse = get_object_or_404(Warehouse, id=payload.warehouse_id)

    with transaction.atomic():
        inventory, created = ProductInventory.objects.get_or_create(
            product=product, warehouse=warehouse, defaults={"quantity": 0}
        )

        old_quantity = inventory.quantity
        inventory.quantity = payload.quantity
        inventory.reorder_level = payload.reorder_level
        inventory.save()

        # Log the movement
        InventoryLog.objects.create(
            product=product,
            warehouse=warehouse,
            movement_type="ADJUSTMENT",
            quantity_change=payload.quantity - old_quantity,
            notes=f"Inventory adjusted by admin",
            created_by=request.user,
        )

        logger.info(
            f"Inventory updated: {product.name} @ {warehouse.name}: "
            f"{old_quantity} → {payload.quantity}"
        )

    return {
        "message": "Inventory updated successfully",
        "warehouse_id": warehouse.id,
        "warehouse_name": warehouse.name,
        "old_quantity": old_quantity,
        "new_quantity": payload.quantity,
    }


@router.get("/inventory-logs/", response=List[InventoryLogSchema])
def get_inventory_logs_admin(
    request,
    product_id: Optional[str] = None,
    warehouse_id: Optional[int] = None,
    movement_type: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
):
    """Admin: Get inventory movement logs"""
    check_admin_permission(request)

    queryset = InventoryLog.objects.select_related("product", "warehouse", "created_by")

    if product_id:
        queryset = queryset.filter(product_id=product_id)

    if warehouse_id:
        queryset = queryset.filter(warehouse_id=warehouse_id)

    if movement_type:
        queryset = queryset.filter(movement_type=movement_type)

    queryset = queryset.order_by("-created_at")

    start = (page - 1) * page_size
    end = start + page_size
    logs = queryset[start:end]

    return [
        {
            "product_name": log.product.name,
            "warehouse_name": log.warehouse.name,
            "movement_type": log.movement_type,
            "quantity_change": log.quantity_change,
            "reference_number": log.reference_number,
            "notes": log.notes,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


# ============================================================================
# WAREHOUSE MANAGEMENT ENDPOINTS
# ============================================================================


@router.get("/warehouses/", response=List[dict])
def list_warehouses_admin(request):
    """Admin: List all warehouses"""
    check_admin_permission(request)

    warehouses = Warehouse.objects.all().order_by("name")

    return [
        {
            "id": wh.id,
            "name": wh.name,
            "code": wh.code,
            "city": wh.city,
            "state": wh.state,
            "country": wh.country,
            "manager_name": wh.manager_name,
            "is_active": wh.is_active,
        }
        for wh in warehouses
    ]


@router.post("/warehouses/", response=dict)
def create_warehouse_admin(request, payload: Schema):
    """Admin: Create new warehouse"""
    check_admin_permission(request)

    warehouse = Warehouse.objects.create(
        name=payload.dict()["name"],
        code=payload.dict()["code"],
        address=payload.dict()["address"],
        city=payload.dict()["city"],
        state=payload.dict()["state"],
        country=payload.dict()["country"],
        manager_name=payload.dict()["manager_name"],
        manager_phone=payload.dict()["manager_phone"],
        is_active=payload.dict().get("is_active", True),
    )

    logger.info(f"Warehouse created: {warehouse.name} ({warehouse.code})")

    return {
        "id": warehouse.id,
        "name": warehouse.name,
        "code": warehouse.code,
        "message": f'Warehouse "{warehouse.name}" created successfully',
    }


# ============================================================================
# REVIEW & MODERATION ENDPOINTS
# ============================================================================


@router.get("/reviews/", response=List[dict])
def list_reviews_admin(
    request,
    product_id: Optional[str] = None,
    is_approved: Optional[bool] = None,
    rating: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
):
    """Admin: List product reviews for moderation"""
    check_admin_permission(request)

    queryset = ProductReview.objects.select_related("product", "user").all()

    if product_id:
        queryset = queryset.filter(product_id=product_id)

    if is_approved is not None:
        queryset = queryset.filter(is_approved=is_approved)

    if rating:
        queryset = queryset.filter(rating=rating)

    queryset = queryset.order_by("-created_at")

    start = (page - 1) * page_size
    end = start + page_size
    reviews = queryset[start:end]

    return [
        {
            "id": review.id,
            "product_name": review.product.name,
            "user_name": review.user.username,
            "rating": review.rating,
            "title": review.title,
            "review_text": review.review_text[:200],
            "is_verified_purchase": review.is_verified_purchase,
            "is_approved": review.is_approved,
            "is_helpful_count": review.is_helpful_count,
            "created_at": review.created_at.isoformat(),
        }
        for review in reviews
    ]


@router.put("/reviews/{review_id}/approve/", response=dict)
def approve_review_admin(request, review_id: int):
    """Admin: Approve product review"""
    check_admin_permission(request)

    review = get_object_or_404(ProductReview, id=review_id)

    review.is_approved = True
    review.save()

    # Update product rating
    review.product.increment_review_count(review.rating)

    logger.info(f"Review approved: {review.product.name} (Review ID: {review_id})")

    return {"message": "Review approved successfully", "review_id": review_id}


@router.put("/reviews/{review_id}/reject/", response=dict)
def reject_review_admin(request, review_id: int):
    """Admin: Reject product review"""
    check_admin_permission(request)

    review = get_object_or_404(ProductReview, id=review_id)

    review.is_approved = False
    review.save()

    logger.info(f"Review rejected: {review.product.name} (Review ID: {review_id})")

    return {"message": "Review rejected successfully", "review_id": review_id}


# ============================================================================
# DASHBOARD STATS ENDPOINTS
# ============================================================================


@router.get("/dashboard/stats/", response=dict)
def get_dashboard_stats_admin(request):
    """Admin: Get comprehensive dashboard statistics"""
    check_admin_permission(request)

    # Product statistics
    total_products = Product.objects.count()
    active_products = Product.objects.filter(status="ACTIVE", is_active=True).count()
    draft_products = Product.objects.filter(status="DRAFT").count()
    # featured_products = Product.objects.filter(is_featured=True, is_active=True).count()

    # Category statistics
    total_categories = Category.objects.count()
    active_categories = Category.objects.filter(is_active=True).count()
    featured_categories = Category.objects.filter(is_featured=True).count()

    # Brand statistics
    total_brands = Brand.objects.count()
    verified_brands = Brand.objects.filter(is_verified=True).count()
    featured_brands = Brand.objects.filter(is_featured=True).count()

    # Inventory statistics
    low_stock_count = ProductInventory.objects.filter(
        quantity__lte=F("reorder_level")
    ).count()
    out_of_stock_count = ProductInventory.objects.filter(quantity=0).count()

    # Seller statistics
    total_sellers = SellerProfile.objects.count()
    active_sellers = SellerProfile.objects.filter(status="APPROVED").count()
    pending_sellers = SellerProfile.objects.filter(status="PENDING").count()

    # Review statistics
    total_reviews = ProductReview.objects.count()
    pending_reviews = ProductReview.objects.filter(is_approved=False).count()
    approved_reviews = ProductReview.objects.filter(is_approved=True).count()

    # Warehouse statistics
    total_warehouses = Warehouse.objects.filter(is_active=True).count()

    # Recent activity (last 7 days)
    week_ago = timezone.now() - timedelta(days=7)
    new_products_week = Product.objects.filter(created_at__gte=week_ago).count()
    new_sellers_week = SellerProfile.objects.filter(created_at__gte=week_ago).count()
    new_brands_week = Brand.objects.filter(created_at__gte=week_ago).count()

    return {
        # Product Stats
        "total_products": total_products,
        "active_products": active_products,
        "draft_products": draft_products,
        # "featured_products": featured_products,
        # Category Stats
        "total_categories": total_categories,
        "active_categories": active_categories,
        "featured_categories": featured_categories,
        # Brand Stats
        "total_brands": total_brands,
        "verified_brands": verified_brands,
        "featured_brands": featured_brands,
        # Inventory Stats
        "low_stock_count": low_stock_count,
        "out_of_stock_count": out_of_stock_count,
        # Seller Stats
        "total_sellers": total_sellers,
        "active_sellers": active_sellers,
        "pending_sellers": pending_sellers,
        # Review Stats
        "total_reviews": total_reviews,
        "pending_reviews": pending_reviews,
        "approved_reviews": approved_reviews,
        # Warehouse Stats
        "total_warehouses": total_warehouses,
        # Recent Activity
        "new_products_week": new_products_week,
        "new_sellers_week": new_sellers_week,
        "new_brands_week": new_brands_week,
        "timestamp": timezone.now().isoformat(),
    }


def get_product_detail_response(product):
    """Helper function to format product detail response with brand"""
    # Get basic product data
    response_data = {
        "id": str(product.id),
        "name": product.name,
        "slug": product.slug,
        "sku": product.sku,
        "barcode": product.barcode,
        "category_id": product.category_id,
        "seller_id": product.seller_id,
        "brand_id": product.brand_id if product.brand else None,
        "brand_name": product.brand.name if product.brand else None,
        "price": float(product.price),
        "cost_price": float(product.cost_price) if product.cost_price else None,
        "discount_price": (
            float(product.discount_price) if product.discount_price else None
        ),
        "discount_percentage": product.discount_percentage,
        "description": product.description,
        "short_description": product.short_description,
        "status": product.status,
        "is_active": product.is_active,
        "is_featured": product.is_featured,
        "is_best_seller": product.is_best_seller,
        "is_trending": product.is_trending,
        "meta_title": product.meta_title,
        "meta_description": product.meta_description,
        "meta_keywords": product.meta_keywords,
        "tags": product.tags,
        "average_rating": product.average_rating,
        "total_reviews": product.total_reviews,
        "weight": product.weight,
        "length": product.length,
        "width": product.width,
        "height": product.height,
        "created_at": product.created_at.isoformat(),
        "updated_at": product.updated_at.isoformat(),
        "attributes": [],
    }

    # Get dynamic attributes
    category_attributes = CategoryAttribute.objects.filter(
        category=product.category
    ).select_related("attribute")

    for cat_attr in category_attributes:
        attribute = cat_attr.attribute
        try:
            value = getattr(product.eav, attribute.code, None)
            if value is not None:
                response_data["attributes"].append(
                    {
                        "attribute_id": attribute.id,
                        "attribute_code": attribute.code,
                        "attribute_name": attribute.name,
                        "data_type": attribute.data_type,
                        "value": value,
                    }
                )
        except:
            continue

    return response_data
