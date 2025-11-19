from typing import List, Optional
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.core.mail import send_mail
from django.conf import settings
from ninja import Router, File
from ninja.files import UploadedFile
from ninja.errors import HttpError
import logging
from django.utils import timezone

from accounts.models import User, SellerProfile
from seller.models import SellerCategory
from seller.schemas import (
    SellerCategorySchema,
    SellerCategoryDetailSchema,
    SellerRegistrationStep1Schema,
    SellerRegistrationStep2Schema,
    SellerRegistrationStep3Schema,
    SellerDocumentUploadSchema,
    SellerListSchema,
    SellerDetailSchema,
    SellerApprovalSchema,
    SellerStatusUpdateSchema,
)

logger = logging.getLogger(__name__)
router = Router(tags=["Seller Management"])


# ==================== SELLER CATEGORY ENDPOINTS ====================

@router.get("/categories/", response=List[SellerCategorySchema])
def list_seller_categories(request):
    """Get all active seller categories"""
    categories = SellerCategory.objects.filter(is_active=True)
    return [
        {
            "id": cat.id,
            "name": cat.name,
            "display_name": cat.display_name,
            "description": cat.description,
            "icon": cat.icon,
            "default_commission_rate": cat.default_commission_rate,
            "is_active": cat.is_active,
            "product_count": cat.product_count,
        }
        for cat in categories
    ]


@router.get("/categories/{category_id}", response=SellerCategoryDetailSchema)
def get_seller_category(request, category_id: int):
    """Get detailed seller category information"""
    category = get_object_or_404(SellerCategory, id=category_id)
    return {
        "id": category.id,
        "name": category.name,
        "display_name": category.display_name,
        "description": category.description,
        "icon": category.icon,
        "default_commission_rate": category.default_commission_rate,
        "is_active": category.is_active,
        "product_count": category.product_count,
        "required_product_fields": category.required_product_fields,
        "optional_product_fields": category.optional_product_fields,
        "min_product_price": category.min_product_price,
        "created_at": category.created_at,
        "updated_at": category.updated_at,
    }    
    

def check_seller_management_permission(request):
    """Check if user can manage sellers"""
    if not request.user.is_authenticated:
        raise HttpError(401, "Authentication required")
    
    if request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admins can access this endpoint")
    
    if not hasattr(request.user, 'admin_profile') or not request.user.admin_profile.can_manage_sellers:
        raise HttpError(403, "You don't have permission to manage sellers")
    
    return True


@router.get("/admin/sellers/", response=List[SellerListSchema])
def list_sellers_admin(
    request,
    status: Optional[str] = None,
    category_id: Optional[int] = None,
    page: int = 1,
    page_size: int = 20
):
    """
    Admin: List all sellers with filtering
    """
    check_seller_management_permission(request)
    
    # Fixed: Don't use select_related for seller_category, just use regular prefetch
    queryset = SellerProfile.objects.select_related('user').all()
    
    # Apply filters
    if status:
        queryset = queryset.filter(status=status)
    if category_id:
        queryset = queryset.filter(seller_category_id=category_id)
    
    # Order by created date (newest first)
    queryset = queryset.order_by('-created_at')
    
    # Pagination
    start = (page - 1) * page_size
    end = start + page_size
    sellers = queryset[start:end]
    
    result = []
    for seller in sellers:
        result.append({
            "id": seller.user.id,
            "email": seller.user.email,
            "full_name": seller.user.full_name,
            "business_name": seller.business_name,
            "seller_category": seller.seller_category.display_name if seller.seller_category else None,
            "status": seller.status,
            "verified_at": seller.verified_at,
            "total_products": seller.total_products,
            "total_sales": seller.total_sales,
            "rating": seller.rating,
            "created_at": seller.created_at,
        })
    
    return result


@router.get("/admin/sellers/{seller_id}", response=SellerDetailSchema)
def get_seller_detail_admin(request, seller_id: int):
    """
    Admin: Get detailed seller information
    """
    check_seller_management_permission(request)
    
    user = get_object_or_404(User, id=seller_id, user_type=User.UserTypes.SELLER)
    seller = user.seller_profile
    
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "phone_number": user.phone_number,
        "business_name": seller.business_name,
        "seller_category": seller.seller_category.display_name if seller.seller_category else None,
        "status": seller.status,
        "business_type": seller.business_type,
        "gst_number": seller.gst_number,
        "pan_number": seller.pan_number,
        "business_address": seller.business_address,
        "business_description": seller.business_description,
        "website": seller.website,
        "commission_rate": seller.commission_rate,
        "bank_account_number": seller.bank_account_number,
        "bank_name": seller.bank_name,
        "verified_at": seller.verified_at,
        "total_products": seller.total_products,
        "total_sales": seller.total_sales,
        "rating": seller.rating,
        "registration_step": seller.registration_step,
        "registration_completed": seller.registration_completed,
        "approved_by": seller.approved_by.full_name if seller.approved_by else None,
        "approved_at": seller.approved_at,
        "rejection_reason": seller.rejection_reason,
        "created_at": seller.created_at,
    }


@router.post("/admin/sellers/{seller_id}/approve-reject/", response=dict)
def approve_reject_seller(request, seller_id: int, payload: SellerApprovalSchema):
    """
    Admin: Approve or reject seller application
    """
    check_seller_management_permission(request)
    
    user = get_object_or_404(User, id=seller_id, user_type=User.UserTypes.SELLER)
    seller = user.seller_profile
    
    if payload.action == 'approve':
        seller.status = SellerProfile.SellerStatus.APPROVED
        seller.approved_by = request.user
        seller.approved_at = timezone.now()
        seller.verified_at = timezone.now()
        seller.verification_notes = payload.notes or ''
        
        if payload.commission_rate:
            seller.commission_rate = payload.commission_rate
        
        # Activate user account
        user.is_active = True
        user.save()
        
        # Send approval email
        send_mail(
            subject='Congratulations! Your Seller Application is Approved',
            message=f'Hi {user.first_name},\n\nYour seller application has been approved. You can now log in and start adding products.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
        
        message = "Seller approved successfully"
        
    elif payload.action == 'reject':
        seller.status = SellerProfile.SellerStatus.REJECTED
        seller.rejected_by = request.user
        seller.rejected_at = timezone.now()
        seller.rejection_reason = payload.notes or 'Application did not meet requirements'
        
        # Send rejection email
        send_mail(
            subject='Seller Application Status',
            message=f'Hi {user.first_name},\n\nWe regret to inform you that your seller application has been rejected.\n\nReason: {seller.rejection_reason}',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
        
        message = "Seller rejected"
    
    else:
        raise HttpError(400, "Invalid action. Must be 'approve' or 'reject'")
    
    seller.save()
    
    return {"message": message, "status": seller.status}


@router.put("/admin/sellers/{seller_id}/status/", response=dict)
def update_seller_status(request, seller_id: int, payload: SellerStatusUpdateSchema):
    """
    Admin: Update seller status (suspend, reactivate, etc.)
    """
    check_seller_management_permission(request)
    
    user = get_object_or_404(User, id=seller_id, user_type=User.UserTypes.SELLER)
    seller = user.seller_profile
    
    old_status = seller.status
    seller.status = payload.status
    
    if payload.status == SellerProfile.SellerStatus.SUSPENDED:
        user.is_active = False
        user.save()
        
        # Send suspension email
        send_mail(
            subject='Account Suspended',
            message=f'Hi {user.first_name},\n\nYour seller account has been suspended.\n\nReason: {payload.reason or "Policy violation"}',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
    
    elif payload.status == SellerProfile.SellerStatus.APPROVED and old_status == SellerProfile.SellerStatus.SUSPENDED:
        user.is_active = True
        user.save()
        
        # Send reactivation email
        send_mail(
            subject='Account Reactivated',
            message=f'Hi {user.first_name},\n\nYour seller account has been reactivated. You can now resume your operations.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
    
    seller.save()
    
    return {
        "message": f"Seller status updated to {payload.status}",
        "status": seller.status
    }