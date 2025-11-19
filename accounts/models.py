from django.contrib.auth.models import AbstractUser, Group, Permission, BaseUserManager
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.crypto import get_random_string
from datetime import timedelta

# from django.apps import apps
# from django.conf import settings


# from seller.models import SellerCategory


class UserManager(BaseUserManager):
    """Custom user manager for email-based authentication"""
    
    def create_user(self, email, password=None, **extra_fields):
        """Create and return a regular user with an email and password"""
        if not email:
            raise ValueError(_('The Email must be set'))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Create and return a superuser with an email and password"""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_verified', True)
        extra_fields.setdefault('user_type', User.UserTypes.ADMIN)

        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """
    Extended User model with comprehensive user type classification
    and enhanced security features.
    """
    class UserTypes(models.TextChoices):
        ADMIN = 'ADMIN', _('Admin')
        SELLER = 'SELLER', _('Seller')
        CUSTOMER = 'CUSTOMER', _('Customer')
    
    # Remove the username field entirely and use email as username
    username = models.CharField(
        _('username'),
        max_length=256,
        blank=True,
        null=True,
        help_text=_('Required. Maximum 256 characters.')
    )
    
    # Make first_name and last_name required with max_length=256
    first_name = models.CharField(
        _('first name'),
        max_length=256,
        blank=False,
        help_text=_('Required. Maximum 256 characters.')
    )
    last_name = models.CharField(
        _('last name'),
        max_length=256,
        blank=False,
        help_text=_('Required. Maximum 256 characters.')
    )
    
    # Email is the main identifier
    email = models.EmailField(
        _('email address'),
        unique=True,
        help_text=_('Required. Unique email address for authentication.')
    )
    
    user_type = models.CharField(
        max_length=20,
        choices=UserTypes.choices,
        default=UserTypes.CUSTOMER,
        verbose_name=_('User Type'),
        help_text=_('Determines the role and permissions of the user')
    )
    phone_number = models.CharField(
        max_length=15,
        blank=True,
        null=True,
        unique=True,
        verbose_name=_('Phone Number'),
        help_text=_('Unique phone number for authentication and contact')
    )
    is_verified = models.BooleanField(
        default=False,
        verbose_name=_('Verified Status'),
        help_text=_('Designates whether the user has verified their email')
    )
    date_joined = models.DateTimeField(
        _('date joined'),
        default=timezone.now
    )
    last_updated = models.DateTimeField(
        auto_now=True,
        verbose_name=_('Last Updated')
    )
    
    # Security fields
    two_factor_enabled = models.BooleanField(
        default=False,
        verbose_name=_('2FA Enabled')
    )
    last_password_change = models.DateTimeField(
        default=timezone.now,
        verbose_name=_('Last Password Change')
    )
    
    # Set email as the username field
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']
    
    # Use custom manager
    objects = UserManager()
    
    # Fix: Add custom related_name for groups and user_permissions to avoid clash
    groups = models.ManyToManyField(
        Group,
        verbose_name=_('groups'),
        blank=True,
        help_text=_(
            'The groups this user belongs to. A user will get all permissions '
            'granted to each of their groups.'
        ),
        related_name='custom_user_set',
        related_query_name='user',
    )
    user_permissions = models.ManyToManyField(
        Permission,
        verbose_name=_('user permissions'),
        blank=True,
        help_text=_('Specific permissions for this user.'),
        related_name='custom_user_set',
        related_query_name='user',
    )
    
    email_verification_token = models.CharField(
        max_length=64, 
        blank=True, 
        null=True,
        verbose_name=_('Email Verification Token')
    )
    email_verification_token_created = models.DateTimeField(
        blank=True, 
        null=True,
        verbose_name=_('Token Created At')
    )
    email_verified_at = models.DateTimeField(
        blank=True, 
        null=True,
        verbose_name=_('Email Verified At')
    )
    
    def generate_email_verification_token(self):
        """Generate a unique token for email verification"""
        self.email_verification_token = get_random_string(64)
        self.email_verification_token_created = timezone.now()
        self.save()
        return self.email_verification_token
    
    def generate_username(self):
        self.username = self.first_name[0:2] + self.email[0:3] + get_random_string(6)
    
    def verify_email_token(self, token):
        """Verify email with token and check expiry (24 hours)"""
        if not self.email_verification_token:
            return False
        
        # Check token match
        if self.email_verification_token != token:
            return False
        
        # Check token expiry (24 hours)
        expiry_time = self.email_verification_token_created + timedelta(hours=24)
        if timezone.now() > expiry_time:
            return False
        
        # Mark email as verified
        self.is_verified = True
        self.email_verified_at = timezone.now()
        self.email_verification_token = None
        self.save()
        return True
    
    class Meta:
        verbose_name = _('User')
        verbose_name_plural = _('Users')
        ordering = ['-date_joined']
        indexes = [
            models.Index(fields=['user_type']),
            models.Index(fields=['is_active']),
            models.Index(fields=['date_joined']),
        ]
        permissions = [
            ("manage_users", _("Can manage user accounts")),
            ("manage_roles", _("Can manage user roles and permissions")),
            ("view_analytics", _("Can view analytics dashboard")),
            ("export_user_data", _("Can export user data")),
        ]
    
    def __str__(self):
        return f"{self.email} ({self.get_user_type_display()})"
    
    def clean(self):
        """Validate model data"""
        super().clean()
        if self.phone_number and not self.phone_number.isdigit():
            raise ValidationError(_('Phone number must contain only digits.'))
        if not self.first_name:
            raise ValidationError(_('First name is required.'))
        if not self.last_name:
            raise ValidationError(_('Last name is required.'))
    
    def save(self, *args, **kwargs):
        self.generate_username()
        self.clean()
        super().save(*args, **kwargs)
    
    @property
    def full_name(self):
        """Return the full name of the user"""
        return f"{self.first_name} {self.last_name}".strip()
    
    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('user-detail', kwargs={'pk': self.pk})


class AdminProfile(models.Model):
    """
    Extended profile for Admin users with enhanced role management capabilities
    """
    class AdminRole(models.TextChoices):
        SUPERADMIN = 'SUPERADMIN', _('Super Admin')
        ADMIN = 'ADMIN', _('Admin')
        MODERATOR = 'MODERATOR', _('Moderator')
        SUPPORT = 'SUPPORT', _('Support Agent')
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='admin_profile',
        verbose_name=_('User')
    )
    role = models.CharField(
        max_length=20,
        choices=AdminRole.choices,
        default=AdminRole.ADMIN,
        verbose_name=_('Admin Role')
    )
    department = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_('Department'),
        help_text=_('Department or team the admin belongs to')
    )
    employee_id = models.CharField(
        max_length=50,
        blank=True,
        unique=True,
        null=True,
        verbose_name=_('Employee ID')
    )
    
    # Permission flags
    can_manage_sellers = models.BooleanField(
        default=True,
        verbose_name=_('Can Manage Sellers')
    )
    can_manage_customers = models.BooleanField(
        default=True,
        verbose_name=_('Can Manage Customers')
    )
    can_manage_products = models.BooleanField(
        default=False,
        verbose_name=_('Can Manage Products')
    )
    can_manage_orders = models.BooleanField(
        default=False,
        verbose_name=_('Can Manage Orders')
    )
    
    # Administrative fields
    is_primary_contact = models.BooleanField(
        default=False,
        verbose_name=_('Primary Contact'),
        help_text=_('Designates if this admin is a primary contact')
    )
    notes = models.TextField(
        blank=True,
        verbose_name=_('Admin Notes'),
        help_text=_('Additional notes or information about the admin')
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('Admin Profile')
        verbose_name_plural = _('Admin Profiles')
        ordering = ['role', 'user__email']
        permissions = [
            ("approve_sellers", _("Can approve seller registrations")),
            ("suspend_users", _("Can suspend user accounts")),
            ("view_system_logs", _("Can view system logs")),
            ("manage_payments", _("Can manage payment systems")),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.get_role_display()}"
    
    @property
    def can_manage_all(self):
        """Check if admin has full management permissions"""
        return all([
            self.can_manage_sellers,
            self.can_manage_customers,
            self.can_manage_products,
            self.can_manage_orders
        ])


class SellerProfile(models.Model):
    """
    Extended profile for Seller users with comprehensive business information
    """
    class SellerStatus(models.TextChoices):
        PENDING = 'PENDING', _('Pending Approval')
        APPROVED = 'APPROVED', _('Approved')
        SUSPENDED = 'SUSPENDED', _('Suspended')
        REJECTED = 'REJECTED', _('Rejected')
        UNDER_REVIEW = 'UNDER_REVIEW', _('Under Review')
    
    class BusinessType(models.TextChoices):
        INDIVIDUAL = 'INDIVIDUAL', _('Individual')
        PARTNERSHIP = 'PARTNERSHIP', _('Partnership')
        PRIVATE_LTD = 'PRIVATE_LTD', _('Private Limited')
        PUBLIC_LTD = 'PUBLIC_LTD', _('Public Limited')
        LLC = 'LLC', _('Limited Liability Company')
        OTHER = 'OTHER', _('Other')
    
    # id = models.AutoField(primary_key=True)
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=False,
        related_name='seller_profile',
        verbose_name=_('User')
    )
    business_name = models.CharField(
        max_length=200,
        verbose_name=_('Business Name'),
        help_text=_('Official name of the business')
    )
    business_type = models.CharField(
        max_length=20,
        choices=BusinessType.choices,
        default=BusinessType.INDIVIDUAL,
        verbose_name=_('Business Type')
    )
    gst_number = models.CharField(
        max_length=15,
        blank=True,
        null=True,
        unique=True,
        verbose_name=_('GST Number'),
        help_text=_('Goods and Services Tax identification number')
    )
    pan_number = models.CharField(
        max_length=10,
        blank=True,
        null=True,
        unique=True,
        verbose_name=_('PAN Number'),
        help_text=_('Permanent Account Number for taxation')
    )
    status = models.CharField(
        max_length=20,
        choices=SellerStatus.choices,
        default=SellerStatus.PENDING,
        verbose_name=_('Seller Status')
    )
    
    # Business details
    business_address = models.TextField(
        verbose_name=_('Business Address')
    )
    business_description = models.TextField(
        blank=True,
        verbose_name=_('Business Description'),
        help_text=_('Detailed description of the business and products')
    )
    website = models.URLField(
        blank=True,
        verbose_name=_('Website URL')
    )
    
    # Financial details
    commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=10.00,
        verbose_name=_('Commission Rate (%)'),
        help_text=_('Platform commission rate for this seller')
    )
    bank_account_number = models.CharField(
        max_length=50,
        blank=True,
        verbose_name=_('Bank Account Number')
    )
    bank_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_('Bank Name')
    )
    
    # Verification and tracking
    verified_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Verified At')
    )
    verification_notes = models.TextField(
        blank=True,
        verbose_name=_('Verification Notes'),
        help_text=_('Notes from the verification process')
    )
    
    # Performance metrics
    total_products = models.PositiveIntegerField(
        default=0,
        verbose_name=_('Total Products')
    )
    total_sales = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
        verbose_name=_('Total Sales')
    )
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00,
        verbose_name=_('Seller Rating')
    )
    
    # FIXED: Remove on_delete and null from ManyToManyField
    # seller_category = models.ManyToManyField(
    #     'seller.SellerCategory',
    #     blank=True,
    #     related_name='sellers',
    #     verbose_name=_('Seller Category'),
    #     help_text=_('Primary business category')
    # )
    
    # Registration specific fields
    registration_step = models.IntegerField(
        default=1,
        verbose_name=_('Registration Step'),
        help_text=_('Current step in registration process')
    )
    
    registration_completed = models.BooleanField(
        default=False,
        verbose_name=_('Registration Completed')
    )
    
    # Documents
    business_license = models.FileField(
        upload_to='seller_documents/licenses/',
        blank=True,
        null=True,
        verbose_name=_('Business License')
    )
    gst_certificate = models.FileField(
        upload_to='seller_documents/gst/',
        blank=True,
        null=True,
        verbose_name=_('GST Certificate')
    )
    identity_proof = models.FileField(
        upload_to='seller_documents/identity/',
        blank=True,
        null=True,
        verbose_name=_('Identity Proof')
    )
    address_proof = models.FileField(
        upload_to='seller_documents/address/',
        blank=True,
        null=True,
        verbose_name=_('Address Proof')
    )
    
    # Approval tracking
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_sellers',
        verbose_name=_('Approved By')
    )
    approved_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Approved At')
    )
    rejection_reason = models.TextField(
        blank=True,
        verbose_name=_('Rejection Reason')
    )
    rejected_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rejected_sellers',
        verbose_name=_('Rejected By')
    )
    rejected_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Rejected At')
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('Seller Profile')
        verbose_name_plural = _('Seller Profiles')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['business_type']),
            models.Index(fields=['verified_at']),
        ]
        permissions = [
            ("manage_products", _("Can manage products")),
            ("view_seller_dashboard", _("Can view seller dashboard")),
            ("manage_orders", _("Can manage seller orders")),
            ("view_sales_reports", _("Can view sales reports")),
            ("manage_inventory", _("Can manage inventory")),
        ]
    
    def __str__(self):
        return f"{self.business_name} ({self.user.email})"
    
    @property
    def is_verified_seller(self):
        """Check if seller is verified and approved"""
        return self.status == self.SellerStatus.APPROVED and self.verified_at is not None
    
    def clean(self):
        from django.core.exceptions import ValidationError
        """Validate GST and PAN numbers"""
        if self.gst_number and len(self.gst_number) != 15:
            raise ValidationError(_('GST number must be 15 characters long.'))
        if self.pan_number and len(self.pan_number) != 10:
            raise ValidationError(_('PAN number must be 10 characters long.'))
        
        
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
        

class CustomerProfile(models.Model):
    """
    Extended profile for Customer users with enhanced personalization features
    """
    class CommunicationPreference(models.TextChoices):
        EMAIL = 'EMAIL', _('Email')
        SMS = 'SMS', _('SMS')
        BOTH = 'BOTH', _('Both')
        NONE = 'NONE', _('None')
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='customer_profile',
        verbose_name=_('User')
    )
    date_of_birth = models.DateField(
        null=True,
        blank=True,
        verbose_name=_('Date of Birth')
    )
    
    # Address information
    shipping_address = models.TextField(
        blank=True,
        verbose_name=_('Shipping Address')
    )
    billing_address = models.TextField(
        blank=True,
        verbose_name=_('Billing Address')
    )
    
    # Communication preferences
    communication_preference = models.CharField(
        max_length=10,
        choices=CommunicationPreference.choices,
        default=CommunicationPreference.EMAIL,
        verbose_name=_('Communication Preference')
    )
    newsletter_subscribed = models.BooleanField(
        default=True,
        verbose_name=_('Newsletter Subscribed')
    )
    marketing_emails = models.BooleanField(
        default=True,
        verbose_name=_('Marketing Emails')
    )
    
    # Loyalty and engagement
    loyalty_points = models.IntegerField(
        default=0,
        verbose_name=_('Loyalty Points')
    )
    loyalty_tier = models.CharField(
        max_length=20,
        default='BRONZE',
        verbose_name=_('Loyalty Tier')
    )
    total_orders = models.PositiveIntegerField(
        default=0,
        verbose_name=_('Total Orders')
    )
    total_spent = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
        verbose_name=_('Total Amount Spent')
    )
    
    # Personalization
    preferences = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('Customer Preferences'),
        help_text=_('Stores customer preferences and settings')
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('Customer Profile')
        verbose_name_plural = _('Customer Profiles')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['loyalty_tier']),
            models.Index(fields=['total_orders']),
        ]
        permissions = [
            ("place_orders", _("Can place orders")),
            ("view_order_history", _("Can view order history")),
            ("write_reviews", _("Can write product reviews")),
            ("manage_wishlist", _("Can manage wishlist")),
            ("track_orders", _("Can track orders")),
        ]
    
    def __str__(self):
        return f"{self.user.email} - Customer"
    
    @property
    def age(self):
        """Calculate customer age from date of birth"""
        if self.date_of_birth:
            today = timezone.now().date()
            return today.year - self.date_of_birth.year - (
                (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
            )
        return None
    
    @property
    def is_premium_customer(self):
        """Check if customer is in premium loyalty tier"""
        return self.loyalty_tier in ['GOLD', 'PLATINUM', 'DIAMOND']


# Signal handlers for automatic profile creation
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Automatically create the appropriate profile based on user type
    """
    if created:
        if instance.user_type == User.UserTypes.ADMIN:
            AdminProfile.objects.create(user=instance)
        elif instance.user_type == User.UserTypes.SELLER:
            SellerProfile.objects.create(user=instance)
        elif instance.user_type == User.UserTypes.CUSTOMER:
            CustomerProfile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """
    Automatically save the appropriate profile when user is saved
    """
    try:
        if instance.user_type == User.UserTypes.ADMIN:
            instance.admin_profile.save()
        elif instance.user_type == User.UserTypes.SELLER:
            instance.seller_profile.save()
        elif instance.user_type == User.UserTypes.CUSTOMER:
            instance.customer_profile.save()
    except (AdminProfile.DoesNotExist, SellerProfile.DoesNotExist, CustomerProfile.DoesNotExist):
        # Profile doesn't exist yet, will be created by create_user_profile
        pass