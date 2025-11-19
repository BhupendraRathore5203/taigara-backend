import logging
import os
from django.utils import timezone
from typing import List, Optional
from django.shortcuts import get_object_or_404
from ninja import File, Form, Router, Schema, UploadedFile
from django.core.paginator import Paginator
from adminpanel.apis.product_api import check_admin_permission
from seller.models import Brand
from ninja.errors import HttpError




class BrandCreateSchema(Schema):
    name: str
    description: Optional[str] = None
    short_description: Optional[str] = None
    founding_year: Optional[int] = None
    country_of_origin: Optional[str] = None
    website: Optional[str] = None
    tier: str = "STANDARD"
    status: str = "ACTIVE"
    is_verified: bool = False
    is_featured: bool = False
    is_trending: bool = False
    brand_color: Optional[str] = "#000000"
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    meta_keywords: Optional[str] = None
    sort_order: int = 0

class BrandUpdateSchema(Schema):
    name: Optional[str] = None
    description: Optional[str] = None
    short_description: Optional[str] = None
    founding_year: Optional[int] = None
    country_of_origin: Optional[str] = None
    website: Optional[str] = None
    tier: Optional[str] = None
    status: Optional[str] = None
    is_verified: Optional[bool] = None
    is_featured: Optional[bool] = None
    is_trending: Optional[bool] = None
    brand_color: Optional[str] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    meta_keywords: Optional[str] = None
    sort_order: Optional[int] = None

class BrandListSchema(Schema):
    id: int
    name: str
    slug: str
    short_description: Optional[str]
    logo_url: Optional[str]
    tier: str
    status: str
    is_verified: bool
    is_featured: bool
    total_products: int
    average_rating: float
    created_at: str

class BrandDetailSchema(Schema):
    id: int
    name: str
    slug: str
    description: Optional[str]
    short_description: Optional[str]
    founding_year: Optional[int]
    country_of_origin: Optional[str]
    website: Optional[str]
    tier: str
    status: str
    is_verified: bool
    is_featured: bool
    is_trending: bool
    brand_color: str
    logo_url: Optional[str]
    banner_image_url: Optional[str]
    meta_title: Optional[str]
    meta_description: Optional[str]
    meta_keywords: Optional[str]
    total_products: int
    average_rating: float
    total_reviews: int
    sort_order: int
    created_at: str
    updated_at: str
    verified_at: Optional[str]

class BulkBrandActionSchema(Schema):
    brand_ids: List[int]
    action: str
    
    
    
    
    
    
    
    

logger = logging.getLogger(__name__)
router = Router(tags=["Admin Brand Management"])

@router.get("/", response=dict)
def list_brands_admin(
    request,
    search: Optional[str] = None,
    tier: Optional[str] = None,
    status: Optional[str] = None,
    is_verified: Optional[bool] = None,
    is_featured: Optional[bool] = None,
    page: int = 1,
    page_size: int = 20,
):
    """Admin: List all brands with filtering and pagination"""
    check_admin_permission(request)

    queryset = Brand.objects.all()

    # Apply filters
    if search:
        queryset = queryset.filter(name__icontains=search)

    if tier:
        queryset = queryset.filter(tier=tier)

    if status:
        queryset = queryset.filter(status=status)

    if is_verified is not None:
        queryset = queryset.filter(is_verified=is_verified)

    if is_featured is not None:
        queryset = queryset.filter(is_featured=is_featured)

    # Count total before pagination
    total_count = queryset.count()

    # Apply ordering
    queryset = queryset.order_by("sort_order", "name")

    # Pagination
    paginator = Paginator(queryset, page_size)
    page_obj = paginator.get_page(page)
    brands = page_obj.object_list
    
    base_url = f"{request.scheme}://{request.get_host()}"

    # Prepare response data
    brands_data = []
    for brand in brands:
        
        logo_url = None
        if brand.logo:
            logo_url = f"{base_url}{brand.logo.url}"
        
        
        banner_image_url = None
        if brand.banner_image:
            banner_image_url = f"{base_url}{brand.banner_image.url}"
        
        
        
        brand_data = {
            "id": brand.id,
            "name": brand.name,
            "slug": brand.slug,
            "short_description": brand.short_description,
            "logo_url": logo_url,
            "banner_image_url": banner_image_url,
            "tier": brand.tier,
            "status": brand.status,
            "is_verified": brand.is_verified,
            "is_featured": brand.is_featured,
            "total_products": brand.total_products,
            "average_rating": brand.average_rating,
            "created_at": brand.created_at.isoformat() if brand.created_at else None,
        }
        brands_data.append(brand_data)

    return {
        "data": brands_data,
        "pagination": {
            "total": total_count,
            "page": page,
            "page_size": page_size,
            "total_pages": paginator.num_pages,
        },
    }

@router.get("/{brand_id}/", response=BrandDetailSchema)
def get_brand_admin(request, brand_id: int):
    """Admin: Get detailed brand information"""
    check_admin_permission(request)

    brand = get_object_or_404(Brand, id=brand_id)

    return {
        "id": brand.id,
        "name": brand.name,
        "slug": brand.slug,
        "description": brand.description,
        "short_description": brand.short_description,
        "founding_year": brand.founding_year,
        "country_of_origin": brand.country_of_origin,
        "website": brand.website,
        "tier": brand.tier,
        "status": brand.status,
        "is_verified": brand.is_verified,
        "is_featured": brand.is_featured,
        "is_trending": brand.is_trending,
        "brand_color": brand.brand_color,
        "logo_url": brand.logo.url if brand.logo else None,
        "banner_image_url": brand.banner_image.url if brand.banner_image else None,
        "meta_title": brand.meta_title,
        "meta_description": brand.meta_description,
        "meta_keywords": brand.meta_keywords,
        "total_products": brand.total_products,
        "average_rating": brand.average_rating,
        "total_reviews": brand.total_reviews,
        "sort_order": brand.sort_order,
        "created_at": brand.created_at.isoformat(),
        "updated_at": brand.updated_at.isoformat(),
        "verified_at": brand.verified_at.isoformat() if brand.verified_at else None,
    }

@router.post("/", response=BrandDetailSchema)
def create_brand_admin(
    request,
    name: str = Form(...),
    description: Optional[str] = Form(None),
    short_description: Optional[str] = Form(None),
    founding_year: Optional[int] = Form(None),
    country_of_origin: Optional[str] = Form(None),
    website: Optional[str] = Form(None),
    tier: str = Form("STANDARD"),
    status: str = Form("ACTIVE"),
    is_verified: bool = Form(False),
    is_featured: bool = Form(False),
    is_trending: bool = Form(False),
    brand_color: str = Form("#000000"),
    meta_title: Optional[str] = Form(None),
    meta_description: Optional[str] = Form(None),
    meta_keywords: Optional[str] = Form(None),
    sort_order: int = Form(0),
    logo: Optional[UploadedFile] = File(None),
    banner_image: Optional[UploadedFile] = File(None),
):
    """Admin: Create new brand"""
    check_admin_permission(request)

    # Validate file types if provided
    allowed_image_types = ["image/jpeg", "image/png", "image/webp"]
    
    if logo and logo.content_type not in allowed_image_types:
        raise HttpError(400, f"Invalid logo file type. Allowed: {', '.join(allowed_image_types)}")
    
    if banner_image and banner_image.content_type not in allowed_image_types:
        raise HttpError(400, f"Invalid banner image file type. Allowed: {', '.join(allowed_image_types)}")

    # Validate file sizes
    if logo and logo.size > 2 * 1024 * 1024:
        raise HttpError(400, "Logo file too large. Maximum size is 2MB")

    if banner_image and banner_image.size > 5 * 1024 * 1024:
        raise HttpError(400, "Banner image too large. Maximum size is 5MB")

    # Create brand
    brand = Brand.objects.create(
        name=name,
        description=description or "",
        short_description=short_description or "",
        founding_year=founding_year,
        country_of_origin=country_of_origin or "",
        website=website or "",
        tier=tier,
        status=status,
        is_verified=is_verified,
        is_featured=is_featured,
        is_trending=is_trending,
        brand_color=brand_color,
        meta_title=meta_title or name[:60],
        meta_description=meta_description or "",
        meta_keywords=meta_keywords or "",
        sort_order=sort_order,
    )

    # Save images if provided
    if logo:
        brand.logo.save(logo.name, logo)
    
    if banner_image:
        brand.banner_image.save(banner_image.name, banner_image)
    
    brand.save()

    logger.info(f"Brand created: {brand.name} (ID: {brand.id})")

    return {
        "id": brand.id,
        "name": brand.name,
        "slug": brand.slug,
        "description": brand.description,
        "short_description": brand.short_description,
        "founding_year": brand.founding_year,
        "country_of_origin": brand.country_of_origin,
        "website": brand.website,
        "tier": brand.tier,
        "status": brand.status,
        "is_verified": brand.is_verified,
        "is_featured": brand.is_featured,
        "is_trending": brand.is_trending,
        "brand_color": brand.brand_color,
        "logo_url": brand.logo.url if brand.logo else None,
        "banner_image_url": brand.banner_image.url if brand.banner_image else None,
        "meta_title": brand.meta_title,
        "meta_description": brand.meta_description,
        "meta_keywords": brand.meta_keywords,
        "total_products": brand.total_products,
        "average_rating": brand.average_rating,
        "total_reviews": brand.total_reviews,
        "sort_order": brand.sort_order,
        "created_at": brand.created_at.isoformat(),
        "updated_at": brand.updated_at.isoformat(),
        "verified_at": brand.verified_at.isoformat() if brand.verified_at else None,
    }

@router.put("/{brand_id}/", response=BrandDetailSchema)
def update_brand_admin(
    request,
    brand_id: int,
    name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    short_description: Optional[str] = Form(None),
    founding_year: Optional[int] = Form(None),
    country_of_origin: Optional[str] = Form(None),
    website: Optional[str] = Form(None),
    tier: Optional[str] = Form(None),
    status: Optional[str] = Form(None),
    is_verified: Optional[bool] = Form(None),
    is_featured: Optional[bool] = Form(None),
    is_trending: Optional[bool] = Form(None),
    brand_color: Optional[str] = Form(None),
    meta_title: Optional[str] = Form(None),
    meta_description: Optional[str] = Form(None),
    meta_keywords: Optional[str] = Form(None),
    sort_order: Optional[int] = Form(None),
    logo: Optional[UploadedFile] = File(None),
    banner_image: Optional[UploadedFile] = File(None),
):
    """Admin: Update brand"""
    check_admin_permission(request)

    brand = get_object_or_404(Brand, id=brand_id)

    # Update fields
    update_fields = {}
    if name is not None:
        brand.name = name
    if description is not None:
        brand.description = description
    if short_description is not None:
        brand.short_description = short_description
    if founding_year is not None:
        brand.founding_year = founding_year
    if country_of_origin is not None:
        brand.country_of_origin = country_of_origin
    if website is not None:
        brand.website = website
    if tier is not None:
        brand.tier = tier
    if status is not None:
        brand.status = status
    if is_verified is not None:
        brand.is_verified = is_verified
    if is_featured is not None:
        brand.is_featured = is_featured
    if is_trending is not None:
        brand.is_trending = is_trending
    if brand_color is not None:
        brand.brand_color = brand_color
    if meta_title is not None:
        brand.meta_title = meta_title
    if meta_description is not None:
        brand.meta_description = meta_description
    if meta_keywords is not None:
        brand.meta_keywords = meta_keywords
    if sort_order is not None:
        brand.sort_order = sort_order

    # Handle image updates
    if logo is not None:
        allowed_image_types = ["image/jpeg", "image/png", "image/webp"]
        if logo.content_type not in allowed_image_types:
            raise HttpError(400, f"Invalid logo file type. Allowed: {', '.join(allowed_image_types)}")
        if logo.size > 2 * 1024 * 1024:
            raise HttpError(400, "Logo file too large. Maximum size is 2MB")

        if brand.logo and os.path.isfile(brand.logo.path):
            os.remove(brand.logo.path)
        brand.logo.save(logo.name, logo)

    if banner_image is not None:
        allowed_image_types = ["image/jpeg", "image/png", "image/webp"]
        if banner_image.content_type not in allowed_image_types:
            raise HttpError(400, f"Invalid banner image file type. Allowed: {', '.join(allowed_image_types)}")
        if banner_image.size > 5 * 1024 * 1024:
            raise HttpError(400, "Banner image too large. Maximum size is 5MB")

        if brand.banner_image and os.path.isfile(brand.banner_image.path):
            os.remove(brand.banner_image.path)
        brand.banner_image.save(banner_image.name, banner_image)

    brand.save()

    logger.info(f"Brand updated: {brand.name} (ID: {brand.id})")

    return {
        "id": brand.id,
        "name": brand.name,
        "slug": brand.slug,
        "description": brand.description,
        "short_description": brand.short_description,
        "founding_year": brand.founding_year,
        "country_of_origin": brand.country_of_origin,
        "website": brand.website,
        "tier": brand.tier,
        "status": brand.status,
        "is_verified": brand.is_verified,
        "is_featured": brand.is_featured,
        "is_trending": brand.is_trending,
        "brand_color": brand.brand_color,
        "logo_url": brand.logo.url if brand.logo else None,
        "banner_image_url": brand.banner_image.url if brand.banner_image else None,
        "meta_title": brand.meta_title,
        "meta_description": brand.meta_description,
        "meta_keywords": brand.meta_keywords,
        "total_products": brand.total_products,
        "average_rating": brand.average_rating,
        "total_reviews": brand.total_reviews,
        "sort_order": brand.sort_order,
        "created_at": brand.created_at.isoformat(),
        "updated_at": brand.updated_at.isoformat(),
        "verified_at": brand.verified_at.isoformat() if brand.verified_at else None,
    }

@router.delete("/{brand_id}/", response=dict)
def delete_brand_admin(request, brand_id: int):
    """Admin: Delete brand (only if no products)"""
    check_admin_permission(request)

    brand = get_object_or_404(Brand, id=brand_id)

    if brand.products.exists():
        raise HttpError(400, "Cannot delete brand with products. Delete or reassign products first.")

    brand_name = brand.name

    # Delete images
    if brand.logo and os.path.isfile(brand.logo.path):
        os.remove(brand.logo.path)
    if brand.banner_image and os.path.isfile(brand.banner_image.path):
        os.remove(brand.banner_image.path)

    brand.delete()

    logger.info(f"Brand deleted: {brand_name} (ID: {brand_id})")

    return {"message": f"Brand '{brand_name}' deleted successfully"}

@router.post("/bulk-action/", response=dict)
def bulk_brand_action_admin(request, payload: BulkBrandActionSchema):
    """Admin: Bulk actions for brands"""
    check_admin_permission(request)

    brand_ids = payload.brand_ids
    action = payload.action

    if not brand_ids:
        raise HttpError(400, "No brand IDs provided")

    brands = Brand.objects.filter(id__in=brand_ids)

    if action == "verify":
        brands.update(is_verified=True, verified_at=timezone.now())
        message = f"{brands.count()} brands verified"
    elif action == "unverify":
        brands.update(is_verified=False, verified_at=None)
        message = f"{brands.count()} brands unverified"
    elif action == "feature":
        brands.update(is_featured=True)
        message = f"{brands.count()} brands featured"
    elif action == "unfeature":
        brands.update(is_featured=False)
        message = f"{brands.count()} brands unfeatured"
    elif action == "activate":
        brands.update(status=Brand.BrandStatus.ACTIVE)
        message = f"{brands.count()} brands activated"
    elif action == "deactivate":
        brands.update(status=Brand.BrandStatus.INACTIVE)
        message = f"{brands.count()} brands deactivated"
    elif action == "delete":
        # Check if any brands have products
        brands_with_products = [b.name for b in brands if b.products.exists()]
        if brands_with_products:
            raise HttpError(400, f"Cannot delete brands with products: {', '.join(brands_with_products)}")
        
        count = brands.count()
        brand_names = [b.name for b in brands]
        brands.delete()
        message = f"{count} brands deleted"
    else:
        raise HttpError(400, f"Invalid action: {action}")

    logger.info(f"Bulk action '{action}' performed on {len(brand_ids)} brands")

    return {"message": message, "affected_count": brands.count()}

@router.get("/stats/", response=dict)
def get_brand_stats_admin(request):
    """Admin: Get brand statistics"""
    check_admin_permission(request)

    total_brands = Brand.objects.count()
    verified_brands = Brand.objects.filter(is_verified=True).count()
    featured_brands = Brand.objects.filter(is_featured=True).count()
    active_brands = Brand.objects.filter(status=Brand.BrandStatus.ACTIVE).count()

    # Count by tier
    tier_stats = {}
    for tier in Brand.BrandTier.choices:
        count = Brand.objects.filter(tier=tier[0]).count()
        tier_stats[tier[0]] = count

    # Top brands by product count
    top_brands_by_products = Brand.objects.order_by('-total_products')[:5]
    top_brands_data = [
        {"name": brand.name, "product_count": brand.total_products}
        for brand in top_brands_by_products
    ]

    # Top brands by rating
    top_brands_by_rating = Brand.objects.filter(average_rating__gt=0).order_by('-average_rating')[:5]
    top_rated_brands_data = [
        {"name": brand.name, "rating": brand.average_rating}
        for brand in top_brands_by_rating
    ]

    return {
        "total_brands": total_brands,
        "verified_brands": verified_brands,
        "featured_brands": featured_brands,
        "active_brands": active_brands,
        "tier_breakdown": tier_stats,
        "top_brands_by_products": top_brands_data,
        "top_brands_by_rating": top_rated_brands_data,
    }