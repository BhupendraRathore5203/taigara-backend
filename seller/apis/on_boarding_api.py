import json
from typing import Any, Dict, Optional
from ninja import Router, Schema
from ninja_jwt.authentication import JWTAuth


from accounts.models import SellerProfile, User
from seller.all_schemas.auth_schemas import MessageSchema
from seller.models import SellerCategoryApproval, SellerDocumentVerification, SellerVerificationChecklist
from seller.permissions import seller_required
# from typing import dict



seller_onboarding_router = Router(tags=['Seller Onboarding'], auth=JWTAuth())


class MessageSchema(Schema):
    message: str
    detail: Optional[str] = None
    status: Optional[str] = None

class StatusResponseSchema(Schema):
    message: str
    status: str
    user_email: str
    profile_id: int
    business_name: str
    registration_completed: bool
    registration_step: int
    details: Dict[str, Any]
    verification_checklist: Optional[Dict[str, Any]] = None
    category_approvals: list
    document_verifications: list
    completion_percentage: float
    is_verified_seller: bool







@seller_onboarding_router.get("/status", response={200: StatusResponseSchema, 401: MessageSchema, 404: MessageSchema})
@seller_required
def seller_register(request):
    user = request.auth
    
    # Check if user has seller_profile attribute
    if not hasattr(user, 'seller_profile'):
        return 401, {
            "message": "User Unauthorized",
            "detail": "No seller profile found",
            "status": "UNAUTHORIZED"
        }
    
    # No need to query User again - we already have the authenticated user
    seller_profile = SellerProfile.objects.filter(user=user).first()
    
    if not seller_profile:
        return 404, {
            "message": "Seller profile not found",
            "detail": "No seller profile exists for this user",
            "status": "PROFILE_NOT_FOUND"
        }
    
    # Get verification checklist and related data
    seller_status = SellerVerificationChecklist.objects.filter(seller_profile=seller_profile).first()
    category_approvals = SellerCategoryApproval.objects.filter(seller_profile=seller_profile)
    document_verifications = SellerDocumentVerification.objects.filter(seller_profile=seller_profile)
    
    # print(seller_profile)
    
    # Return comprehensive status information
    status_info = {
        "message": "Seller status retrieved successfully",
        "status": seller_profile.status,
        "user_email": user.email,
        "profile_id": seller_profile.id,
        "business_name": seller_profile.business_name,
        "registration_completed": seller_profile.registration_completed,
        "registration_step": seller_profile.registration_step,
        "details": get_status_details(seller_profile.status),
        "verification_checklist": serialize_seller_status(seller_status) if seller_status else None,
        "category_approvals": serialize_category_approvals(category_approvals),
        "document_verifications": serialize_document_verifications(document_verifications),
        "completion_percentage": seller_status.completion_percentage if seller_status else 0,
        "is_verified_seller": seller_profile.is_verified_seller
    }
    
    return 200, status_info


@seller_onboarding_router.post("/update-step")
@seller_required
def update_onboarding_step(request):
    """
    Simple approach without schemas - using raw JSON
    """
    try:
        # Parse JSON body manually
        body = json.loads(request.body)
        print(f"Received update-step request: {body}")
        
        step = body.get('step')
        if not step:
            return 400, {
                "message": "Step is required",
                "detail": "Step field is missing",
                "status": "VALIDATION_ERROR"
            }
        
        user = request.auth
        seller_profile = SellerProfile.objects.filter(user=user).first()
        
        if not seller_profile:
            return 404, {
                "message": "Seller profile not found",
                "detail": "No seller profile exists for this user",
                "status": "NOT_FOUND"
            }
        
        # Update user fields (first_name, last_name, phone_number, date_of_birth)
        user_update_fields = []
        user_fields = ['first_name', 'last_name', 'phone_number']
        
        for field in user_fields:
            if field in body and body[field] is not None:
                if hasattr(user, field):
                    value = body[field]
                    if value != "":  # Only update if not empty string
                        setattr(user, field, value)
                        user_update_fields.append(field)
        
        if user_update_fields:
            user.save()
            print(f"Updated user fields: {user_update_fields}")
        
        # Update seller profile fields
        seller_update_fields = []
        seller_fields = [
            'business_name', 'business_type', 'business_address', 'business_description',
            'website', 'gst_number', 'pan_number', 'bank_name', 'bank_account_number',
            'ifsc_code', 'business_license', 'gst_certificate', 'identity_proof', 'address_proof'
        ]
        
        for field in seller_fields:
            if field in body and body[field] is not None:
                if hasattr(seller_profile, field):
                    value = body[field]
                    # Handle empty strings for optional fields
                    if value == "" and field in ['business_description', 'website', 'gst_number', 
                                               'pan_number', 'bank_name', 'bank_account_number', 'ifsc_code']:
                        setattr(seller_profile, field, None)
                    else:
                        setattr(seller_profile, field, value)
                    seller_update_fields.append(field)
        
        # Update registration step
        seller_profile.registration_step = step+1
        
        # If this is step 5, mark as completed
        if step == 5:
            seller_profile.registration_completed = True
            seller_profile.status = 'UNDER_REVIEW'
        
        seller_profile.save()
        
        print(f"Updated seller profile: {seller_profile.business_name}, step: {step}, fields: {seller_update_fields}")
        
        # Update verification checklist
        checklist, created = SellerVerificationChecklist.objects.get_or_create(
            seller_profile=seller_profile,
            defaults={
                'step1_basic_info': 'NOT_STARTED',
                'step2_business_details': 'NOT_STARTED', 
                'step3_documents': 'NOT_STARTED',
                'step4_financial': 'NOT_STARTED',
                'overall_status': 'NOT_STARTED'
            }
        )
        
        # Update checklist steps based on progress
        if step >= 1:
            checklist.step1_basic_info = 'COMPLETED'
        if step >= 2:
            checklist.step2_business_details = 'COMPLETED'
        if step >= 3:
            checklist.step3_documents = 'COMPLETED'
        if step >= 4:
            checklist.step4_financial = 'COMPLETED'
        
        if step == 5:
            checklist.overall_status = 'COMPLETED'
        else:
            checklist.overall_status = 'IN_PROGRESS'
            
        checklist.save()
        
        return 200, {
            "message": "Step updated successfully",
            "current_step": step,
            "registration_completed": seller_profile.registration_completed
        }
        
    except json.JSONDecodeError:
        return 400, {
            "message": "Invalid JSON",
            "detail": "Request body must be valid JSON",
            "status": "VALIDATION_ERROR"
        }
    except Exception as e:
        print(f"Error updating onboarding step: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return 500, {
            "message": "Internal Server Error",
            "detail": str(e),
            "status": "ERROR"
        }        
        
        
        
@seller_onboarding_router.get("/review-data", response={200: dict, 401: MessageSchema, 404: MessageSchema})
@seller_required
def get_review_data(request):
    """
    Get complete seller data for review step
    """
    try:
        user = request.auth
        
        if not hasattr(user, 'seller_profile'):
            return 401, {
                "message": "User Unauthorized",
                "detail": "No seller profile found",
                "status": "UNAUTHORIZED"
            }
        
        seller_profile = SellerProfile.objects.filter(user=user).first()
        
        if not seller_profile:
            return 404, {
                "message": "Seller profile not found",
                "detail": "No seller profile exists for this user",
                "status": "PROFILE_NOT_FOUND"
            }
        
        # Get all relevant data for review
        review_data = {
            # User information
            "user": {
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
                "phone_number": user.phone_number,
            },
            
            # Seller profile information
            "profile": {
                "business_name": seller_profile.business_name,
                "business_type": seller_profile.business_type,
                "business_address": seller_profile.business_address,
                "business_description": seller_profile.business_description,
                "website": seller_profile.website,
                "gst_number": seller_profile.gst_number,
                "pan_number": seller_profile.pan_number,
                "bank_name": seller_profile.bank_name,
                "bank_account_number": seller_profile.bank_account_number,
                "ifsc_code": getattr(seller_profile, 'ifsc_code', None),
            },
            
            # Document status
            "documents": {
                "business_license": bool(seller_profile.business_license),
                "gst_certificate": bool(seller_profile.gst_certificate),
                "identity_proof": bool(seller_profile.identity_proof),
                "address_proof": bool(seller_profile.address_proof),
            },
            
            # Verification status
            "verification": {
                "status": seller_profile.status,
                "registration_completed": seller_profile.registration_completed,
                "registration_step": seller_profile.registration_step,
            }
        }
        
        return 200, review_data
        
    except Exception as e:
        print(f"Error getting review data: {str(e)}")
        return 500, {
            "message": "Internal Server Error",
            "detail": str(e),
            "status": "ERROR"
        }







        

@seller_onboarding_router.post("/submit", response={200: dict, 400: dict})
@seller_required
def submit_onboarding(request, payload: dict):
    user = request.auth
    seller_profile = SellerProfile.objects.filter(user=user).first()
    
    if not seller_profile:
        return 404, {"message": "Seller profile not found"}
    
    # Mark registration as completed
    seller_profile.registration_completed = True
    seller_profile.status = 'UNDER_REVIEW'  # Change status to under review
    seller_profile.save()
    
    # Update verification checklist
    checklist = SellerVerificationChecklist.objects.filter(seller_profile=seller_profile).first()
    if checklist:
        checklist.overall_status = 'COMPLETED'
        checklist.save()
    
    return 200, {
        "message": "Onboarding submitted successfully",
        "status": "UNDER_REVIEW",
        "registration_completed": True
    }

@seller_onboarding_router.post("/reset", response={200: dict, 400: dict})
@seller_required
def reset_onboarding(request):
    user = request.auth
    seller_profile = SellerProfile.objects.filter(user=user).first()
    
    if not seller_profile:
        return 404, {"message": "Seller profile not found"}
    
    # Reset seller profile
    seller_profile.registration_completed = False
    seller_profile.registration_step = 1
    seller_profile.status = 'PENDING'
    seller_profile.save()
    
    # Reset verification checklist
    checklist = SellerVerificationChecklist.objects.filter(seller_profile=seller_profile).first()
    if checklist:
        checklist.step1_basic_info = 'NOT_STARTED'
        checklist.step2_business_details = 'NOT_STARTED'
        checklist.step3_documents = 'NOT_STARTED'
        checklist.step4_financial = 'NOT_STARTED'
        checklist.overall_status = 'NOT_STARTED'
        checklist.save()
    
    return 200, {
        "message": "Onboarding reset successfully",
        "registration_completed": False,
        "registration_step": 1
    }




@seller_onboarding_router.post("/submit-application", response={200: dict, 401: MessageSchema, 404: MessageSchema})
@seller_required
def submit_application(request):
    """
    Submit the onboarding application for final review
    """
    try:
        user = request.auth
        seller_profile = SellerProfile.objects.filter(user=user).first()
        
        if not seller_profile:
            return 404, {
                "message": "Seller profile not found",
                "detail": "No seller profile exists for this user",
                "status": "NOT_FOUND"
            }
        
        # Validate that all required fields are filled
        required_fields = [
            'business_name', 'business_type', 'business_address'
        ]
        
        missing_fields = []
        for field in required_fields:
            value = getattr(seller_profile, field)
            if not value or (isinstance(value, str) and value.strip() == ''):
                missing_fields.append(field.replace('_', ' ').title())
        
        if missing_fields:
            return 400, {
                "message": "Missing required fields",
                "detail": f"Please complete: {', '.join(missing_fields)}",
                "status": "VALIDATION_ERROR",
                "missing_fields": missing_fields
            }
        
        # Update status to under review
        seller_profile.registration_completed = True
        seller_profile.status = 'UNDER_REVIEW'
        seller_profile.save()
        
        # Update verification checklist
        checklist = SellerVerificationChecklist.objects.filter(seller_profile=seller_profile).first()
        if checklist:
            checklist.overall_status = 'COMPLETED'
            checklist.save()
        
        # Here you could also:
        # 1. Send email notification to admin
        # 2. Create a notification for the seller
        # 3. Trigger any post-submission workflows
        
        return 200, {
            "message": "Application submitted successfully",
            "detail": "Your application is now under review. You will be notified once it's processed.",
            "status": "SUBMITTED",
            "application_status": "UNDER_REVIEW"
        }
        
    except Exception as e:
        print(f"Error submitting application: {str(e)}")
        return 500, {
            "message": "Internal Server Error",
            "detail": str(e),
            "status": "ERROR"
        }









def get_status_details(status):
    """Helper function to provide detailed status information"""
    status_details = {
        'PENDING': {
            "description": "Application is under review",
            "next_steps": "Wait for admin approval",
            "is_complete": False
        },
        'APPROVED': {
            "description": "Seller application approved",
            "next_steps": "You can now list products",
            "is_complete": True
        },
        'REJECTED': {
            "description": "Seller application rejected",
            "next_steps": "Contact support for more information",
            "is_complete": False
        },
        'SUSPENDED': {
            "description": "Seller account suspended",
            "next_steps": "Contact admin to resolve issues",
            "is_complete": False
        },
        "UNDER_REVIEW": {
            "description": "Seller account under review",
            "next_steps": "Wait for admin approval",
            "is_complete": False
        }
    }
    return status_details.get(status, {
        "description": "Unknown status",
        "next_steps": "Contact support",
        "is_complete": False
    })

def serialize_seller_status(seller_status):
    """Convert SellerVerificationChecklist object to serializable dict"""
    if not seller_status:
        return None
    
    return {
        "id": seller_status.id,
        "step1_basic_info": seller_status.step1_basic_info,
        "step2_business_details": seller_status.step2_business_details,
        "step3_documents": seller_status.step3_documents,
        "step4_financial": seller_status.step4_financial,
        "overall_status": seller_status.overall_status,
        "all_steps_completed": seller_status.all_steps_completed,
        "completion_percentage": seller_status.completion_percentage,
        "last_updated": seller_status.updated_at.isoformat() if seller_status.updated_at else None
    }

def serialize_category_approvals(category_approvals):
    """Serialize category approval data"""
    return [
        {
            "id": approval.id,
            "category": approval.category.display_name,
            "category_type": approval.category.name,
            "status": approval.status,
            "requested_at": approval.requested_at.isoformat() if approval.requested_at else None,
            "is_approved": approval.is_approved,
            "rejection_reason": approval.rejection_reason
        }
        for approval in category_approvals
    ]

def serialize_document_verifications(document_verifications):
    """Serialize document verification data"""
    return [
        {
            "id": doc.id,
            "document_type": doc.document_type,
            "document_type_display": doc.get_document_type_display(),
            "status": doc.status,
            "uploaded_at": doc.uploaded_at.isoformat() if doc.uploaded_at else None,
            "is_verified": doc.is_verified,
            "rejection_reason": doc.rejection_reason,
            "resubmissions_count": doc.resubmissions_count
        }
        for doc in document_verifications
    ]