from typing import List, Optional
from django.contrib.auth.models import Group, Permission
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from ninja import Router, Query
from ninja.errors import HttpError
import logging
from django.db.models import Count, Q

from accounts.models import AdminProfile, User
from adminpanel.permissions import admin_required
from adminpanel.schemas import (
    AdminUserCreateSchema,
    AdminUserUpdateSchema,
    AdminProfileCreateSchema,
    AdminProfileUpdateSchema,
    AdminUserDetailSchema,
    PermissionSchema,
    GroupCreateSchema,
    GroupUpdateSchema,
    GroupDetailSchema,
    PermissionAssignSchema,
    BulkPermissionAssignSchema,
    BulkGroupAssignSchema,
    BulkStatusUpdateSchema,
)
from adminpanel.apis.permissions import (
    IsAdminUser,
    IsSuperAdminUser,
    CanManageAdmins,
)
from adminpanel.apis.utils import AuditLogger, sanitize_user_data

logger = logging.getLogger(__name__)
audit_logger = AuditLogger()

router = Router(tags=["Admin Management"])


# ==================== ADMIN USER ENDPOINTS ====================

@router.get("/users/", response=List[AdminUserDetailSchema])

def list_admin_users(
    request,
    role: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    is_active: Optional[str] = Query(None),  # Changed from bool to str
    page: int = Query(1),
    page_size: int = Query(10),
):
    
    
    queryset = User.objects.filter(user_type=User.UserTypes.ADMIN)
    
    if role:
        queryset = queryset.filter(admin_profile__role=role)
    if department:
        queryset = queryset.filter(admin_profile__department__icontains=department)
    
    # Handle is_active properly - convert string to boolean
    if is_active and is_active != '':
        if is_active.lower() == 'true':
            queryset = queryset.filter(is_active=True)
        elif is_active.lower() == 'false':
            queryset = queryset.filter(is_active=False)
    
    # Pagination
    start = (page - 1) * page_size
    end = start + page_size
    users = queryset[start:end]
    
    return [serialize_admin_user(user) for user in users]


@router.get(
    "/users/{user_id}",
    response=AdminUserDetailSchema,
    description="Get admin user details with permissions and groups",
)
def get_admin_user(request, user_id: int):
    """
    Get detailed information about an admin user
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    user = get_object_or_404(User, id=user_id, user_type=User.UserTypes.ADMIN)
    
    return serialize_admin_user(user)


@router.post(
    "/users/",
    response={201: AdminUserDetailSchema, 400: dict},
    description="Create a new admin user",
)
def create_admin_user(
    request,
    payload: AdminUserCreateSchema,
):
    """
    Create a new admin user with email and password
    Requires: manage_users and manage_roles permissions
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    # Check if user already exists
    if User.objects.filter(email=payload.email).exists():
        raise HttpError(400, "User with this email already exists")
    
    try:
        # Create user
        user = User.objects.create_user(
            email=payload.email,
            password=payload.password,
            first_name=payload.first_name,
            last_name=payload.last_name,
            phone_number=payload.phone_number,
            user_type=User.UserTypes.ADMIN,
            is_staff=True,
        )
        
        # Log the action
        audit_logger.log(
            admin_user=request.user,
            action="CREATE_ADMIN_USER",
            target_user=user,
            changes={"email": payload.email, "first_name": payload.first_name},
            ip_address=get_client_ip(request),
        )
        
        return (201, serialize_admin_user(user))
    except Exception as e:
        logger.error(f"Error creating admin user: {str(e)}")
        raise HttpError(400, f"Error creating user: {str(e)}")


@router.put(
    "/users/{user_id}",
    response=AdminUserDetailSchema,
    description="Update admin user information",
)
def update_admin_user(
    request,
    user_id: int,
    payload: AdminUserUpdateSchema,
):
    """
    Update admin user details
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    user = get_object_or_404(User, id=user_id, user_type=User.UserTypes.ADMIN)
    
    old_data = {
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "phone_number": user.phone_number,
    }
    
    # Update fields
    if payload.email:
        if User.objects.filter(email=payload.email).exclude(id=user_id).exists():
            raise HttpError(400, "Email already in use")
        user.email = payload.email
    
    if payload.first_name:
        user.first_name = payload.first_name
    if payload.last_name:
        user.last_name = payload.last_name
    if payload.phone_number is not None:
        user.phone_number = payload.phone_number
    if payload.is_active is not None:
        user.is_active = payload.is_active
    
    user.save()
    
    # Log changes
    new_data = {
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "phone_number": user.phone_number,
    }
    
    audit_logger.log(
        admin_user=request.user,
        action="UPDATE_ADMIN_USER",
        target_user=user,
        changes={"old": old_data, "new": new_data},
        ip_address=get_client_ip(request),
    )
    
    return serialize_admin_user(user)


@router.delete(
    "/users/{user_id}",
    description="Deactivate an admin user (soft delete)",
)
def delete_admin_user(request, user_id: int):
    """
    Soft delete (deactivate) an admin user
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    user = get_object_or_404(User, id=user_id, user_type=User.UserTypes.ADMIN)
    
    if user.id == request.user.id:
        raise HttpError(400, "You cannot deactivate your own account")
    
    user.is_active = False
    user.save()
    
    audit_logger.log(
        admin_user=request.user,
        action="DEACTIVATE_ADMIN_USER",
        target_user=user,
        changes={"is_active": False},
        ip_address=get_client_ip(request),
    )
    
    return {"message": f"Admin user {user.email} has been deactivated"}


# ==================== ADMIN PROFILE ENDPOINTS ====================

@router.post(
    "/users/{user_id}/profile/",
    response=dict,
    description="Create or update admin profile",
)
def create_update_admin_profile(
    request,
    user_id: int,
    payload: AdminProfileCreateSchema,
):
    """
    Create or update admin profile with role and permissions
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    user = get_object_or_404(User, id=user_id, user_type=User.UserTypes.ADMIN)
    
    profile, created = AdminProfile.objects.get_or_create(user=user)
    
    # Update profile fields
    profile.role = payload.role
    if payload.department:
        profile.department = payload.department
    if payload.employee_id:
        profile.employee_id = payload.employee_id
    
    profile.can_manage_sellers = payload.can_manage_sellers
    profile.can_manage_customers = payload.can_manage_customers
    profile.can_manage_products = payload.can_manage_products
    profile.can_manage_orders = payload.can_manage_orders
    profile.is_primary_contact = payload.is_primary_contact
    
    if payload.notes:
        profile.notes = payload.notes
    
    profile.save()
    
    audit_logger.log(
        admin_user=request.user,
        action="CREATE_ADMIN_PROFILE" if created else "UPDATE_ADMIN_PROFILE",
        target_user=user,
        changes={"role": payload.role, "permissions": payload.dict()},
        ip_address=get_client_ip(request),
    )
    
    return serialize_admin_profile(profile)


# ==================== PERMISSION ENDPOINTS ====================

@router.get(
    "/permissions/",
    response=List[PermissionSchema],
    description="List all available permissions",
)
def list_permissions(request):
    """
    List all available permissions in the system
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    permissions = Permission.objects.all().select_related('content_type')
    
    return [
        {
            "id": p.id,
            "codename": p.codename,
            "name": p.name,
            "content_type": p.content_type.app_label,
        }
        for p in permissions
    ]


@router.post(
    "/users/{user_id}/permissions/",
    response=dict,
    description="Assign permissions to a user",
)
def assign_user_permissions(
    request,
    user_id: int,
    payload: PermissionAssignSchema,
):
    """
    Assign specific permissions to an admin user
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    user = get_object_or_404(User, id=user_id, user_type=User.UserTypes.ADMIN)
    
    permissions = Permission.objects.filter(id__in=payload.permission_ids)
    
    if not permissions.exists():
        raise HttpError(400, "Some permissions do not exist")
    
    user.user_permissions.set(permissions)
    
    audit_logger.log(
        admin_user=request.user,
        action="ASSIGN_PERMISSIONS",
        target_user=user,
        changes={"permission_ids": payload.permission_ids},
        ip_address=get_client_ip(request),
    )
    
    return {"message": f"Assigned {len(permissions)} permissions to {user.email}"}


@router.get(
    "/users/{user_id}/permissions/",
    response=List[PermissionSchema],
    description="Get user permissions",
)
def get_user_permissions(request, user_id: int):
    """
    Get all permissions assigned to a user (direct + group permissions)
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    user = get_object_or_404(User, id=user_id, user_type=User.UserTypes.ADMIN)
    
    # Get direct permissions + group permissions
    permissions = user.user_permissions.all() | Permission.objects.filter(
        group__user=user
    )
    permissions = permissions.distinct().select_related('content_type')
    
    return [
        {
            "id": p.id,
            "codename": p.codename,
            "name": p.name,
            "content_type": p.content_type.app_label,
        }
        for p in permissions
    ]


# ==================== GROUP ENDPOINTS ====================




@router.get("/groups/", response=List[GroupDetailSchema])
def list_groups(request):
    groups = Group.objects.prefetch_related('permissions').annotate(
        admin_users_count=Count(
            'user',
            filter=Q(user__user_type=User.UserTypes.ADMIN)
        )
    ).order_by('name')
    
    return [serialize_group(group) for group in groups]


def serialize_group(group):
    """
    Serialize group with permissions and user count
    """
    return {
        "id": group.id,
        "name": group.name,
        "permissions": [
            {
                "id": perm.id,
                "name": perm.name,
                "codename": perm.codename,
                "content_type": str(perm.content_type),
            }
            for perm in group.permissions.all()
        ],
        "users_count": group.admin_users_count,  # Use the annotated count
    }


@router.get(
    "/groups/{group_id}",
    response=GroupDetailSchema,
    description="Get group details",
)
def get_group(request, group_id: int):
    """
    Get detailed information about a group
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    group = get_object_or_404(Group, id=group_id)
    
    return serialize_group(group)



@router.post(
    "/groups/",
    response={201: GroupDetailSchema},
    description="Create a new admin group",
)
def create_group(request, payload: GroupCreateSchema):
    """
    Create a new group with assigned permissions
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    if Group.objects.filter(name=payload.name).exists():
        raise HttpError(400, "Group with this name already exists")
    
    group = Group.objects.create(name=payload.name)
    
    # Add description if your Group model supports it
    if hasattr(payload, 'description') and payload.description:
        group.description = payload.description
        group.save()
    
    if payload.permissions:
        permissions = Permission.objects.filter(id__in=payload.permissions)
        group.permissions.set(permissions)
    
    audit_logger.log(
        admin_user=request.user,
        action="CREATE_GROUP",
        target_user=None,
        changes={"group_name": payload.name, "permissions": payload.permissions},
        ip_address=get_client_ip(request),
    )
    
    return (201, serialize_group(group))


@router.put(
    "/groups/{group_id}",
    response=GroupDetailSchema,
    description="Update group information",
)
def update_group(request, group_id: int, payload: GroupUpdateSchema):
    """
    Update group name and permissions
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    group = get_object_or_404(Group, id=group_id)
    
    if payload.name:
        if Group.objects.filter(name=payload.name).exclude(id=group_id).exists():
            raise HttpError(400, "Group with this name already exists")
        group.name = payload.name
    
    if payload.permissions is not None:
        permissions = Permission.objects.filter(id__in=payload.permissions)
        group.permissions.set(permissions)
    
    group.save()
    
    audit_logger.log(
        admin_user=request.user,
        action="UPDATE_GROUP",
        target_user=None,
        changes={"group_id": group_id, "payload": payload.dict()},
        ip_address=get_client_ip(request),
    )
    
    return serialize_group(group)


@router.delete(
    "/groups/{group_id}",
    description="Delete a group",
)
def delete_group(request, group_id: int):
    """
    Delete a group
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    group = get_object_or_404(Group, id=group_id)
    group_name = group.name
    group.delete()
    
    audit_logger.log(
        admin_user=request.user,
        action="DELETE_GROUP",
        target_user=None,
        changes={"group_id": group_id, "group_name": group_name},
        ip_address=get_client_ip(request),
    )
    
    return {"message": f"Group {group_name} has been deleted"}


# ==================== GROUP USER ENDPOINTS ====================

@router.post(
    "/users/{user_id}/groups/",
    response=dict,
    description="Assign user to groups",
)
def assign_user_to_groups(request, user_id: int, payload: BulkGroupAssignSchema):
    """
    Assign a user to one or more groups
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    user = get_object_or_404(User, id=user_id, user_type=User.UserTypes.ADMIN)
    groups = Group.objects.filter(id__in=payload.group_ids)
    
    if not groups.exists():
        raise HttpError(400, "Some groups do not exist")
    
    user.groups.set(groups)
    
    audit_logger.log(
        admin_user=request.user,
        action="ASSIGN_USER_TO_GROUPS",
        target_user=user,
        changes={"group_ids": payload.group_ids},
        ip_address=get_client_ip(request),
    )
    
    return {"message": f"Assigned user to {len(groups)} groups"}


@router.get(
    "/users/{user_id}/groups/",
    response=List[GroupDetailSchema],
    description="Get user groups",
)
def get_user_groups(request, user_id: int):
    """
    Get all groups assigned to a user
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    user = get_object_or_404(User, id=user_id, user_type=User.UserTypes.ADMIN)
    groups = user.groups.prefetch_related('permissions').all()
    
    return [serialize_group(group) for group in groups]


# ==================== BULK OPERATIONS ====================

@router.post(
    "/bulk/permissions/assign/",
    response=dict,
    description="Bulk assign permissions to multiple users",
)
def bulk_assign_permissions(request, payload: BulkPermissionAssignSchema):
    """
    Assign permissions to multiple users at once
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    users = User.objects.filter(id__in=payload.user_ids, user_type=User.UserTypes.ADMIN)
    permissions = Permission.objects.filter(id__in=payload.permission_ids)
    
    if not permissions.exists():
        raise HttpError(400, "Some permissions do not exist")
    
    for user in users:
        user.user_permissions.add(*permissions)
    
    audit_logger.log(
        admin_user=request.user,
        action="BULK_ASSIGN_PERMISSIONS",
        target_user=None,
        changes={"user_ids": payload.user_ids, "permission_ids": payload.permission_ids},
        ip_address=get_client_ip(request),
    )
    
    return {"message": f"Assigned permissions to {users.count()} users"}


@router.post(
    "/bulk/status/",
    response=dict,
    description="Bulk update user status",
)
def bulk_update_user_status(request, payload: BulkStatusUpdateSchema):
    """
    Update active/inactive status for multiple users
    """
    if not request.user.is_authenticated or request.user.user_type != User.UserTypes.ADMIN:
        raise HttpError(403, "Only admin users can access this endpoint")
    
    users = User.objects.filter(id__in=payload.user_ids, user_type=User.UserTypes.ADMIN)
    users.update(is_active=payload.is_active)
    
    audit_logger.log(
        admin_user=request.user,
        action="BULK_UPDATE_STATUS",
        target_user=None,
        changes={"user_ids": payload.user_ids, "is_active": payload.is_active},
        ip_address=get_client_ip(request),
    )
    
    return {"message": f"Updated status for {users.count()} users"}


# ==================== HELPER FUNCTIONS ====================

def serialize_admin_user(user):
    """Serialize admin user to dictionary"""
    admin_profile = getattr(user, 'admin_profile', None)
    
    return {
        "id": user.id,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "full_name": user.full_name,
        "phone_number": user.phone_number,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "date_joined": user.date_joined.isoformat(),
        "last_updated": user.last_updated.isoformat(),
        "admin_profile": serialize_admin_profile(admin_profile) if admin_profile else None,
        "groups": [{"id": g.id, "name": g.name} for g in user.groups.all()],
        "permissions": [
            {"id": p.id, "codename": p.codename, "name": p.name}
            for p in user.user_permissions.all()
        ],
    }


def serialize_admin_profile(profile):
    """Serialize admin profile to dictionary"""
    if not profile:
        return None
    
    return {
        "role": profile.role,
        "role_display": profile.get_role_display(),
        "department": profile.department,
        "employee_id": profile.employee_id,
        "can_manage_sellers": profile.can_manage_sellers,
        "can_manage_customers": profile.can_manage_customers,
        "can_manage_products": profile.can_manage_products,
        "can_manage_orders": profile.can_manage_orders,
        "can_manage_all": profile.can_manage_all,
        "is_primary_contact": profile.is_primary_contact,
        "notes": profile.notes,
        "created_at": profile.created_at.isoformat(),
        "updated_at": profile.updated_at.isoformat(),
    }


def serialize_group(group):
    """
    Serialize group with permissions and user count
    """
    # Check if group has the annotated count
    users_count = getattr(group, 'admin_users_count', None)
    
    # Fallback to querying if annotation not present
    if users_count is None:
        users_count = group.user_set.filter(user_type=User.UserTypes.ADMIN).count()
    
    return {
        "id": group.id,
        "name": group.name,
        "description": getattr(group, 'description', None),
        "permissions": [
            {
                "id": perm.id,
                "name": perm.name,
                "codename": perm.codename,
                "content_type": str(perm.content_type),
            }
            for perm in group.permissions.all()
        ],
        "users_count": users_count,  # Consistent naming
    }


def get_client_ip(request):
    """Get client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip