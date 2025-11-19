"""
Audit logger for tracking seller actions
"""

import logging
from datetime import datetime
from django.db import models


logger = logging.getLogger(__name__)


class SellerAuditLogger:
    """Audit logger for tracking seller actions"""
    
    def __init__(self):
        self.logger = logging.getLogger('seller_audit')
    
    def log_registration(self, seller_user, success=True, ip_address=None, user_agent=None):
        """
        Log seller registration attempt
        
        Args:
            seller_user: The seller user object (can be None for failed attempts)
            success: Whether registration was successful
            ip_address: IP address of the request
            user_agent: User agent string
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': 'SELLER_REGISTRATION',
            'seller_id': seller_user.id if seller_user and hasattr(seller_user, 'id') else None,
            'email': seller_user.email if seller_user else None,
            'success': success,
            'ip_address': ip_address,
            'user_agent': user_agent,
        }
        
        self.logger.info(f"Seller Registration: {log_entry}")
    
    def log_login(self, seller_user, success=True, ip_address=None, user_agent=None):
        """
        Log seller login attempt
        
        Args:
            seller_user: The seller user attempting login (can be None for failed attempts)
            success: Whether login was successful
            ip_address: IP address of the request
            user_agent: User agent string
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': 'SELLER_LOGIN',
            'seller_id': seller_user.id if seller_user and hasattr(seller_user, 'id') else None,
            'email': seller_user.email if seller_user else None,
            'success': success,
            'ip_address': ip_address,
            'user_agent': user_agent,
        }
        
        self.logger.info(f"Seller Login: {log_entry}")
    
    def log_logout(self, seller_user, success=True, ip_address=None, user_agent=None):
        """
        Log seller logout
        
        Args:
            seller_user: The seller user logging out
            success: Whether logout was successful
            ip_address: IP address of the request
            user_agent: User agent string
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': 'SELLER_LOGOUT',
            'seller_id': seller_user.id if seller_user and hasattr(seller_user, 'id') else None,
            'email': seller_user.email if seller_user else None,
            'success': success,
            'ip_address': ip_address,
            'user_agent': user_agent,
        }
        
        self.logger.info(f"Seller Logout: {log_entry}")
    
    def log_profile_update(self, seller_user, changes=None, ip_address=None, user_agent=None):
        """
        Log seller profile update
        
        Args:
            seller_user: The seller user updating their profile
            changes: Dictionary of changes made
            ip_address: IP address of the request
            user_agent: User agent string
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': 'SELLER_PROFILE_UPDATE',
            'seller_id': seller_user.id,
            'email': seller_user.email,
            'changes': sanitize_seller_data(changes) if changes else {},
            'ip_address': ip_address,
            'user_agent': user_agent,
        }
        
        self.logger.info(f"Seller Profile Update: {log_entry}")
    
    def log_document_upload(self, seller_user, document_type, filename, success=True, ip_address=None, user_agent=None):
        """
        Log seller document upload
        
        Args:
            seller_user: The seller uploading the document
            document_type: Type of document (license, gst, identity, address)
            filename: Name of uploaded file
            success: Whether upload was successful
            ip_address: IP address of the request
            user_agent: User agent string
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': 'SELLER_DOCUMENT_UPLOAD',
            'seller_id': seller_user.id,
            'email': seller_user.email,
            'document_type': document_type,
            'filename': filename,
            'success': success,
            'ip_address': ip_address,
            'user_agent': user_agent,
        }
        
        self.logger.info(f"Seller Document Upload: {log_entry}")
    
    def log_verification_submitted(self, seller_user, ip_address=None, user_agent=None):
        """
        Log when seller submits for verification
        
        Args:
            seller_user: The seller submitting for verification
            ip_address: IP address of the request
            user_agent: User agent string
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': 'SELLER_VERIFICATION_SUBMITTED',
            'seller_id': seller_user.id,
            'email': seller_user.email,
            'business_name': seller_user.seller_profile.business_name if hasattr(seller_user, 'seller_profile') else None,
            'ip_address': ip_address,
            'user_agent': user_agent,
        }
        
        self.logger.info(f"Seller Verification Submitted: {log_entry}")
    
    def log_verification_status_change(self, seller_user, old_status, new_status, changed_by=None, ip_address=None, user_agent=None):
        """
        Log when seller verification status changes
        
        Args:
            seller_user: The seller whose status changed
            old_status: Previous verification status
            new_status: New verification status
            changed_by: User who made the change (if admin)
            ip_address: IP address of the request
            user_agent: User agent string
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': 'SELLER_VERIFICATION_STATUS_CHANGE',
            'seller_id': seller_user.id,
            'email': seller_user.email,
            'old_status': old_status,
            'new_status': new_status,
            'changed_by': changed_by.email if changed_by else 'system',
            'ip_address': ip_address,
            'user_agent': user_agent,
        }
        
        self.logger.info(f"Seller Verification Status Change: {log_entry}")
    
    def log_registration_step(self, seller_user, step, data_keys, success=True, ip_address=None, user_agent=None):
        """
        Log seller registration step completion
        
        Args:
            seller_user: The seller completing registration step
            step: Step number
            data_keys: Keys of data submitted in this step
            success: Whether step completion was successful
            ip_address: IP address of the request
            user_agent: User agent string
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': 'SELLER_REGISTRATION_STEP',
            'seller_id': seller_user.id if seller_user else None,
            'email': seller_user.email if seller_user else None,
            'step': step,
            'data_keys': data_keys,
            'success': success,
            'ip_address': ip_address,
            'user_agent': user_agent,
        }
        
        self.logger.info(f"Seller Registration Step: {log_entry}")
    
    def log_password_change(self, seller_user, success=True, ip_address=None, user_agent=None):
        """
        Log seller password change
        
        Args:
            seller_user: The seller changing password
            success: Whether password change was successful
            ip_address: IP address of the request
            user_agent: User agent string
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': 'SELLER_PASSWORD_CHANGE',
            'seller_id': seller_user.id,
            'email': seller_user.email,
            'success': success,
            'ip_address': ip_address,
            'user_agent': user_agent,
        }
        
        self.logger.info(f"Seller Password Change: {log_entry}")
    
    def log_password_reset_request(self, seller_user, success=True, ip_address=None, user_agent=None):
        """
        Log seller password reset request
        
        Args:
            seller_user: The seller requesting password reset
            success: Whether request was successful
            ip_address: IP address of the request
            user_agent: User agent string
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': 'SELLER_PASSWORD_RESET_REQUEST',
            'seller_id': seller_user.id if seller_user else None,
            'email': seller_user.email if seller_user else None,
            'success': success,
            'ip_address': ip_address,
            'user_agent': user_agent,
        }
        
        self.logger.info(f"Seller Password Reset Request: {log_entry}")
    
    def log_security_event(self, seller_user, event_type, description, ip_address=None, user_agent=None):
        """
        Log general security events
        
        Args:
            seller_user: The seller involved
            event_type: Type of security event
            description: Description of the event
            ip_address: IP address of the request
            user_agent: User agent string
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': 'SELLER_SECURITY_EVENT',
            'seller_id': seller_user.id if seller_user else None,
            'email': seller_user.email if seller_user else None,
            'event_type': event_type,
            'description': description,
            'ip_address': ip_address,
            'user_agent': user_agent,
        }
        
        self.logger.info(f"Seller Security Event: {log_entry}")


def sanitize_seller_data(seller_data):
    """
    Remove sensitive data from seller data before logging/returning
    
    Args:
        seller_data: Dictionary containing seller data
    
    Returns:
        dict: Sanitized data with sensitive information removed or masked
    """
    if not seller_data:
        return {}
    
    sanitized = dict(seller_data)
    
    # Remove sensitive fields
    sensitive_fields = [
        'password', 'token', 'secret_key', 'bank_account_number', 
        'bank_ifsc_code', 'credit_card', 'cvv', 'ssn', 'aadhaar'
    ]
    
    for field in sensitive_fields:
        if field in sanitized:
            if sanitized[field]:
                sanitized[field] = '***MASKED***'
            else:
                sanitized.pop(field, None)
    
    # Mask PAN number (keep first 2 and last 2 characters)
    if 'pan_number' in sanitized and sanitized['pan_number']:
        pan = sanitized['pan_number']
        if len(pan) >= 4:
            sanitized['pan_number'] = f"{pan[:2]}****{pan[-2:]}"
        else:
            sanitized['pan_number'] = '***INVALID***'
    
    # Mask GST number (keep first 2 and last 3 characters)
    if 'gst_number' in sanitized and sanitized['gst_number']:
        gst = sanitized['gst_number']
        if len(gst) >= 5:
            sanitized['gst_number'] = f"{gst[:2]}*****{gst[-3:]}"
        else:
            sanitized['gst_number'] = '***INVALID***'
    
    # Mask phone number (keep last 4 digits)
    if 'phone_number' in sanitized and sanitized['phone_number']:
        phone = sanitized['phone_number']
        if len(phone) >= 4:
            sanitized['phone_number'] = f"******{phone[-4:]}"
        else:
            sanitized['phone_number'] = '***INVALID***'
    
    # Mask email (keep first 3 characters and domain)
    if 'email' in sanitized and sanitized['email']:
        email = sanitized['email']
        if '@' in email:
            local_part, domain = email.split('@', 1)
            if len(local_part) > 3:
                masked_local = local_part[:3] + '***'
            else:
                masked_local = '***'
            sanitized['email'] = f"{masked_local}@{domain}"
    
    return sanitized


def get_client_ip(request):
    """
    Extract client IP address from request
    
    Args:
        request: Django request object
    
    Returns:
        str: Client IP address
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_user_agent(request):
    """
    Extract user agent from request
    
    Args:
        request: Django request object
    
    Returns:
        str: User agent string
    """
    return request.META.get('HTTP_USER_AGENT', 'Unknown')