import logging
from datetime import datetime
from django.db import models

logger = logging.getLogger(__name__)


class AuditLogger:
    """Audit logger for tracking admin actions"""
    
    def __init__(self):
        self.logger = logging.getLogger('admin_audit')
    
    def log(self, admin_user, action, target_user=None, changes=None, ip_address=None):
        """
        Log an admin action
        
        Args:
            admin_user: The admin performing the action
            action: The action performed (e.g., 'CREATE_USER', 'UPDATE_PERMISSIONS')
            target_user: The user being acted upon (if applicable)
            changes: Dictionary of changes made
            ip_address: IP address of the request
        """
        
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'admin_user_id': admin_user.id if admin_user else None,
            'admin_email': admin_user.email if admin_user else None,
            'action': action,
            'target_user_id': target_user.id if target_user else None,
            'target_email': target_user.email if target_user else None,
            'changes': changes,
            'ip_address': ip_address,
        }
        
        self.logger.info(log_entry)
        
        # You can also save to database if you create an AuditLog model
        try:
            # Uncomment if you have an AuditLog model
            # from .models import AuditLog
            # AuditLog.objects.create(
            #     admin_user=admin_user,
            #     action=action,
            #     target_user=target_user,
            #     changes=changes,
            #     ip_address=ip_address
            # )
            pass
        except Exception as e:
            logger.error(f"Error saving audit log: {str(e)}")


def sanitize_user_data(user_data):
    """
    Remove sensitive data from user data before logging/returning
    """
    sanitized = dict(user_data)
    
    # Remove sensitive fields
    sensitive_fields = ['password', 'token', 'secret_key']
    for field in sensitive_fields:
        sanitized.pop(field, None)
    
    return sanitized


def check_permission(user, permission_codename):
    """
    Check if user has a specific permission
    
    Args:
        user: User object
        permission_codename: Permission codename (e.g., 'manage_users')
    
    Returns:
        Boolean indicating if user has permission
    """
    return user.has_perm(f'users.{permission_codename}')


def get_admin_permissions(user):
    """
    Get all permissions for an admin user
    
    Returns:
        List of permission codenames
    """
    if user.user_type != 'ADMIN':
        return []
    
    # Get direct permissions
    direct_perms = user.user_permissions.values_list('codename', flat=True)
    
    # Get group permissions
    group_perms = user.groups.values_list(
        'permissions__codename', flat=True
    ).distinct()
    
    return list(set(direct_perms) | set(group_perms))


def has_admin_role(user, role):
    """
    Check if admin user has a specific role
    
    Args:
        user: User object
        role: Role name (SUPERADMIN, ADMIN, MODERATOR, SUPPORT)
    
    Returns:
        Boolean
    """
    try:
        return user.admin_profile.role == role
    except:
        return False


def can_manage_resource(user, resource_type):
    """
    Check if admin can manage a specific resource
    
    Args:
        user: User object
        resource_type: Type of resource (sellers, customers, products, orders)
    
    Returns:
        Boolean
    """
    try:
        profile = user.admin_profile
        
        resource_map = {
            'sellers': profile.can_manage_sellers,
            'customers': profile.can_manage_customers,
            'products': profile.can_manage_products,
            'orders': profile.can_manage_orders,
        }
        
        return resource_map.get(resource_type, False)
    except:
        return False