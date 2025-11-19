# utils/email_utils.py

from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

def send_email(subject, message, recipient_list, html_message=None, from_email=None):
    """
    Send email with both plain text and HTML versions
    
    Args:
        subject (str): Email subject
        message (str): Plain text message
        recipient_list (list): List of recipient emails
        html_message (str, optional): HTML version of email
        from_email (str, optional): Sender email
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        from_email = from_email or settings.DEFAULT_FROM_EMAIL
        
        if html_message:
            # Send both text and HTML versions
            email = EmailMultiAlternatives(
                subject=subject,
                body=message,
                from_email=from_email,
                to=recipient_list
            )
            email.attach_alternative(html_message, "text/html")
            result = email.send()
        else:
            # Send plain text only
            result = send_mail(
                subject=subject,
                message=message,
                from_email=from_email,
                recipient_list=recipient_list,
                fail_silently=False
            )
        
        logger.info(f"Email sent successfully to {recipient_list}. Result: {result}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send email to {recipient_list}: {str(e)}")
        return False

def send_seller_welcome_email(user, seller_profile):
    """
    Send welcome email to new seller after registration
    
    Args:
        user: User object
        seller_profile: SellerProfile object
    
    Returns:
        bool: True if email sent successfully
    """
    subject = "Welcome to Our Seller Platform!"
    
    # Plain text message
    plain_message = f"""
    Dear {user.first_name} {user.last_name},
    
    Welcome to our seller platform! Your seller account has been created successfully.
    
    Account Details:
    - Business Name: {seller_profile.business_name}
    - Status: {seller_profile.status}
    - Email: {user.email}
    
    Your account is currently under review. You will be notified once it's approved.
    
    You can now:
    - Complete your seller profile
    - Add your products
    - Set up your store
    
    If you have any questions, please contact our support team.
    
    Best regards,
    Seller Support Team
    """
    
    # HTML message
    html_message = render_to_string('email/seller_welcome.html', {
        'user': user,
        'seller_profile': seller_profile,
    })
    
    return send_email(
        subject=subject,
        message=plain_message,
        recipient_list=[user.email],
        html_message=html_message
    )

def send_seller_verification_email(user, verification_url):
    """
    Send email verification email to seller
    
    Args:
        user: User object
        verification_url: URL for email verification
    
    Returns:
        bool: True if email sent successfully
    """
    subject = "Verify Your Email Address"
    
    plain_message = f"""
    Hello {user.first_name},
    
    Please verify your email address by clicking the link below:
    
    {verification_url}
    
    This link will expire in 24 hours.
    
    If you didn't create an account, please ignore this email.
    
    Best regards,
    Seller Support Team
    """
    
    html_message = render_to_string('emails/email_verification.html', {
        'user': user,
        'verification_url': verification_url,
    })
    
    return send_email(
        subject=subject,
        message=plain_message,
        recipient_list=[user.email],
        html_message=html_message
    )

def send_seller_status_update_email(user, seller_profile, old_status, new_status):
    """
    Send email when seller status changes
    
    Args:
        user: User object
        seller_profile: SellerProfile object
        old_status: Previous status
        new_status: New status
    
    Returns:
        bool: True if email sent successfully
    """
    subject = f"Seller Account Status Updated: {new_status}"
    
    plain_message = f"""
    Dear {user.first_name},
    
    Your seller account status has been updated.
    
    Previous Status: {old_status}
    New Status: {new_status}
    
    Business: {seller_profile.business_name}
    
    """
    
    if new_status == "APPROVED":
        plain_message += """
        Congratulations! Your seller account has been approved.
        You can now start listing products and managing your store.
        
        Login to your seller dashboard to get started.
        """
    elif new_status == "REJECTED":
        plain_message += """
        Your seller account application has been reviewed and unfortunately rejected.
        Please contact our support team for more information.
        """
    elif new_status == "SUSPENDED":
        plain_message += """
        Your seller account has been suspended.
        Please contact our support team to resolve this issue.
        """
    
    html_message = render_to_string('emails/status_update.html', {
        'user': user,
        'seller_profile': seller_profile,
        'old_status': old_status,
        'new_status': new_status,
    })
    
    return send_email(
        subject=subject,
        message=plain_message,
        recipient_list=[user.email],
        html_message=html_message
    )

def send_password_reset_email(user, reset_url):
    """
    Send password reset email
    
    Args:
        user: User object
        reset_url: Password reset URL
    
    Returns:
        bool: True if email sent successfully
    """
    subject = "Password Reset Request"
    
    plain_message = f"""
    Hello {user.first_name},
    
    You requested a password reset for your seller account.
    
    Click the link below to reset your password:
    {reset_url}
    
    This link will expire in 1 hour.
    
    If you didn't request this, please ignore this email.
    
    Best regards,
    Seller Support Team
    """
    
    html_message = render_to_string('emails/password_reset.html', {
        'user': user,
        'reset_url': reset_url,
    })
    
    return send_email(
        subject=subject,
        message=plain_message,
        recipient_list=[user.email],
        html_message=html_message
    )