# Add these imports at the top
from core.models.settings import SocialMedia
from core.schemas import (
    SocialMediaSchema, 
    SocialMediaCreateSchema, 
    SocialMediaUpdateSchema,
    MessageSchema
     
)

from ninja import Router
from ninja_jwt.authentication import JWTAuth
from adminpanel.permissions import admin_required, admin_permission_check

from django.shortcuts import get_object_or_404


router = Router(tags=['Site Settings'])


# Social Media Management Routes
@router.get("/social-media", response=list[SocialMediaSchema])
@admin_required
def list_social_media(request):
    """
    Get all social media links (public endpoint - no auth required)
    """
    social_media = SocialMedia.objects.filter(is_active=True).order_by('display_order', 'platform')
    return list(social_media)


@router.get("/social-media/all", response=list[SocialMediaSchema])
@admin_required
def list_all_social_media(request):
    """
    Get all social media links including inactive (admin only)
    """
    social_media = SocialMedia.objects.all().order_by('display_order', 'platform')
    return list(social_media)


@router.get("/social-media/{social_media_id}", response={200: SocialMediaSchema, 404: MessageSchema})
@admin_required
def get_social_media(request, social_media_id: int):
    """
    Get a specific social media link by ID
    """
    try:
        social_media = get_object_or_404(SocialMedia, id=social_media_id)
        return 200, social_media
    except Exception as e:
        return 404, {"message": "Social media not found", "detail": str(e)}


@router.post("/social-media", response={201: SocialMediaSchema, 400: MessageSchema})
@admin_required
# @admin_permission_check('can_manage_settings')
def create_social_media(request, data: SocialMediaCreateSchema):
    """
    Create a new social media link (requires admin)
    """
    try:
        # Check if platform already exists
        if SocialMedia.objects.filter(platform=data.platform).exists():
            return 400, {
                "message": "Social media platform already exists",
                "detail": f"A link for {data.platform} already exists. Please update it instead."
            }
        
        social_media = SocialMedia.objects.create(**data.dict())
        return 201, social_media
    
    except Exception as e:
        return 400, {
            "message": "Failed to create social media link",
            "detail": str(e)
        }


@router.patch("/social-media/{social_media_id}", response={200: SocialMediaSchema, 400: MessageSchema, 404: MessageSchema})
@admin_required
# @admin_permission_check('can_manage_settings')
def update_social_media(request, social_media_id: int, data: SocialMediaUpdateSchema):
    """
    Update a social media link (requires admin)
    """
    try:
        social_media = get_object_or_404(SocialMedia, id=social_media_id)
        
        # Update fields if provided
        for field, value in data.dict(exclude_unset=True).items():
            if hasattr(social_media, field):
                setattr(social_media, field, value)
        
        social_media.save()
        return 200, social_media
    
    except SocialMedia.DoesNotExist:
        return 404, {"message": "Social media not found"}
    
    except Exception as e:
        return 400, {
            "message": "Failed to update social media link",
            "detail": str(e)
        }


@router.delete("/social-media/{social_media_id}", response={200: MessageSchema, 404: MessageSchema})
@admin_required
@admin_permission_check('can_manage_settings')
def delete_social_media(request, social_media_id: int):
    """
    Delete a social media link (requires admin with can_manage_settings permission)
    """
    try:
        social_media = get_object_or_404(SocialMedia, id=social_media_id)
        platform_name = social_media.get_platform_display()
        social_media.delete()
        
        return 200, {
            "message": f"{platform_name} link deleted successfully"
        }
    
    except SocialMedia.DoesNotExist:
        return 404, {"message": "Social media not found"}
    
    except Exception as e:
        return 400, {
            "message": "Failed to delete social media link",
            "detail": str(e)
        }


@router.patch("/social-media/{social_media_id}/toggle", response={200: SocialMediaSchema, 404: MessageSchema})
@admin_required
# @admin_permission_check('can_manage_settings')
def toggle_social_media(request, social_media_id: int):
    """
    Toggle active status of a social media link (requires admin)
    """
    try:
        social_media = get_object_or_404(SocialMedia, id=social_media_id)
        social_media.is_active = not social_media.is_active
        social_media.save()
        
        return 200, social_media
    
    except SocialMedia.DoesNotExist:
        return 404, {"message": "Social media not found"}
    
    except Exception as e:
        return 400, {
            "message": "Failed to toggle social media status",
            "detail": str(e)
        }


@router.post("/social-media/reorder", response={200: MessageSchema, 400: MessageSchema})
@admin_required
# @admin_permission_check('can_manage_settings')
def reorder_social_media(request, order_data: list[dict]):
    """
    Reorder social media links
    Expected format: [{"id": 1, "display_order": 0}, {"id": 2, "display_order": 1}, ...]
    """
    try:
        for item in order_data:
            social_media = get_object_or_404(SocialMedia, id=item['id'])
            social_media.display_order = item['display_order']
            social_media.save()
        
        return 200, {"message": "Social media links reordered successfully"}
    
    except Exception as e:
        return 400, {
            "message": "Failed to reorder social media links",
            "detail": str(e)
        }
