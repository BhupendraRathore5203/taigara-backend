from django.db import models
from django.core.validators import EmailValidator, RegexValidator
from core.models.abs_all import ActiveModel, SingletonModel, TimeStampedModel
from django.core.validators import URLValidator

class SiteSettings(SingletonModel, TimeStampedModel):
    """
    Singleton model for managing site-wide settings.
    Only one instance should exist.
    """
    # Basic Information
    site_name = models.CharField(
        max_length=200,
        default='My E-commerce Store',
        help_text='Name of the website'
    )
    site_tagline = models.CharField(
        max_length=300,
        blank=True,
        help_text='Short tagline or slogan'
    )
    site_description = models.TextField(
        blank=True,
        help_text='Brief description of the site'
    )
    
    # Logo and Branding
    logo = models.ImageField(
        upload_to='site/logo/',
        blank=True,
        null=True,
        help_text='Site logo (recommended: 200x80px)'
    )
    favicon = models.ImageField(
        upload_to='site/favicon/',
        blank=True,
        null=True,
        help_text='Site favicon (recommended: 32x32px)'
    )
    
    # Contact Information
    contact_email = models.EmailField(
        validators=[EmailValidator()],
        blank=True,
        help_text='Primary contact email'
    )
    support_email = models.EmailField(
        validators=[EmailValidator()],
        blank=True,
        help_text='Support email address'
    )
    
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
    )
    contact_phone = models.CharField(
        validators=[phone_regex],
        max_length=17,
        blank=True,
        help_text='Contact phone number'
    )
    whatsapp_number = models.CharField(
        validators=[phone_regex],
        max_length=17,
        blank=True,
        help_text='WhatsApp business number'
    )
    
    # Address
    address_line1 = models.CharField(max_length=255, blank=True)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True, default='India')
    pincode = models.CharField(max_length=10, blank=True)
    
    # Business Hours
    business_hours = models.TextField(
        blank=True,
        help_text='e.g., Mon-Fri: 9AM-6PM, Sat: 10AM-4PM'
    )
    
    # Analytics & Tracking
    google_analytics_id = models.CharField(
        max_length=50,
        blank=True,
        help_text='Google Analytics tracking ID'
    )
    facebook_pixel_id = models.CharField(
        max_length=50,
        blank=True,
        help_text='Facebook Pixel ID'
    )
    
    # Features Toggle
    enable_reviews = models.BooleanField(default=True)
    enable_wishlist = models.BooleanField(default=True)
    enable_compare = models.BooleanField(default=True)
    enable_newsletter = models.BooleanField(default=True)
    
    # Maintenance Mode
    maintenance_mode = models.BooleanField(
        default=False,
        help_text='Enable to put site in maintenance mode'
    )
    maintenance_message = models.TextField(
        blank=True,
        help_text='Message to show during maintenance'
    )

    class Meta:
        verbose_name = 'Site Settings'
        verbose_name_plural = 'Site Settings'

    def __str__(self):
        return self.site_name

    def get_full_address(self):
        """Returns the complete formatted address."""
        address_parts = [
            self.address_line1,
            self.address_line2,
            self.city,
            self.state,
            self.country,
            self.pincode
        ]
        return ', '.join(filter(None, address_parts))







class SocialMedia(TimeStampedModel, ActiveModel):
    """
    Model for managing social media links.
    """
    PLATFORM_CHOICES = [
        ('facebook', 'Facebook'),
        ('instagram', 'Instagram'),
        ('twitter', 'Twitter'),
        ('linkedin', 'LinkedIn'),
        ('youtube', 'YouTube'),
        ('pinterest', 'Pinterest'),
        ('tiktok', 'TikTok'),
        ('telegram', 'Telegram'),
        ('whatsapp', 'WhatsApp'),
        ('github', 'GitHub'),
        ('custom', 'Custom'),
    ]
    
    platform = models.CharField(
        max_length=20,
        choices=PLATFORM_CHOICES,
        unique=True,
        help_text='Social media platform'
    )
    profile_url = models.URLField(
        validators=[URLValidator()],
        help_text='Full URL to your social media profile'
    )
    icon_class = models.CharField(
        max_length=50,
        blank=True,
        help_text='Font Awesome icon class (e.g., fa-facebook)'
    )
    display_order = models.PositiveIntegerField(
        default=0,
        help_text='Order in which to display (lower numbers first)'
    )
    
    class Meta:
        verbose_name = 'Social Media'
        verbose_name_plural = 'Social Media'
        ordering = ['display_order', 'platform']

    def __str__(self):
        return f'{self.get_platform_display()}'

    def save(self, *args, **kwargs):
        # Auto-set icon class based on platform
        if not self.icon_class:
            icon_mapping = {
                'facebook': 'fa-facebook',
                'instagram': 'fa-instagram',
                'twitter': 'fa-twitter',
                'linkedin': 'fa-linkedin',
                'youtube': 'fa-youtube',
                'pinterest': 'fa-pinterest',
                'tiktok': 'fa-tiktok',
                'telegram': 'fa-telegram',
                'whatsapp': 'fa-whatsapp',
                'github': 'fa-github',
            }
            self.icon_class = icon_mapping.get(self.platform, 'fa-link')
        super().save(*args, **kwargs)
