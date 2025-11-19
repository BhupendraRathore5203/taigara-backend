import os
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone

# from accounts.models import SellerProfile
from autoslug import AutoSlugField
from django.apps import apps
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


from accounts.models import SellerProfile


# User = settings.AUTH_USER_MODEL


class Brand(models.Model):
    """
    Product Brand model for managing brands in the e-commerce system
    """

    class BrandStatus(models.TextChoices):
        ACTIVE = "ACTIVE", _("Active")
        INACTIVE = "INACTIVE", _("Inactive")
        PENDING = "PENDING", _("Pending Review")
        SUSPENDED = "SUSPENDED", _("Suspended")

    class BrandTier(models.TextChoices):
        PREMIUM = "PREMIUM", _("Premium")
        STANDARD = "STANDARD", _("Standard")
        EMERGING = "EMERGING", _("Emerging")
        LOCAL = "LOCAL", _("Local")

    # Basic Information
    name = models.CharField(
        max_length=200,
        db_index=True,
        verbose_name=_("Brand Name"),
        help_text=_("Official brand name"),
    )
    slug = AutoSlugField(
        populate_from="name", unique=True, db_index=True, verbose_name=_("Brand Slug")
    )

    # Brand Identity
    logo = models.ImageField(
        upload_to="brands/logos/%Y/%m/%d/",
        blank=True,
        null=True,
        verbose_name=_("Brand Logo"),
        help_text=_("Brand logo image (recommended: 200x200px)"),
    )
    banner_image = models.ImageField(
        upload_to="brands/banners/%Y/%m/%d/",
        blank=True,
        null=True,
        verbose_name=_("Brand Banner"),
        help_text=_("Brand banner image for brand pages"),
    )
    brand_color = models.CharField(
        max_length=7,
        blank=True,
        default="#000000",
        verbose_name=_("Brand Color"),
        help_text=_("Primary brand color in hex format (e.g., #FF0000)"),
    )

    # Brand Details
    description = models.TextField(
        blank=True,
        verbose_name=_("Brand Description"),
        help_text=_("Detailed description of the brand"),
    )
    short_description = models.CharField(
        max_length=500,
        blank=True,
        verbose_name=_("Short Description"),
        help_text=_("Brief brand description for listings"),
    )
    founding_year = models.PositiveIntegerField(
        blank=True,
        null=True,
        verbose_name=_("Founding Year"),
        help_text=_("Year the brand was established"),
    )
    country_of_origin = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("Country of Origin"),
        help_text=_("Country where the brand originates from"),
    )
    website = models.URLField(
        blank=True,
        verbose_name=_("Official Website"),
        help_text=_("Brand official website URL"),
    )

    # Brand Classification
    tier = models.CharField(
        max_length=20,
        choices=BrandTier.choices,
        default=BrandTier.STANDARD,
        verbose_name=_("Brand Tier"),
        help_text=_("Classification of brand tier"),
    )
    status = models.CharField(
        max_length=20,
        choices=BrandStatus.choices,
        default=BrandStatus.ACTIVE,
        db_index=True,
        verbose_name=_("Brand Status"),
    )

    # SEO & Metadata
    meta_title = models.CharField(
        max_length=60,
        blank=True,
        verbose_name=_("Meta Title"),
        help_text=_("SEO title for brand page (max 60 chars)"),
    )
    meta_description = models.CharField(
        max_length=160,
        blank=True,
        verbose_name=_("Meta Description"),
        help_text=_("SEO description for brand page (max 160 chars)"),
    )
    meta_keywords = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_("Meta Keywords"),
        help_text=_("SEO keywords for brand page"),
    )

    # Brand Metrics
    total_products = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Total Products"),
        help_text=_("Total number of products under this brand"),
    )
    average_rating = models.FloatField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
        verbose_name=_("Average Rating"),
        help_text=_("Average rating of all products in this brand"),
    )
    total_reviews = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Total Reviews"),
        help_text=_("Total number of reviews for brand products"),
    )

    # Brand Verification
    is_verified = models.BooleanField(
        default=False,
        verbose_name=_("Verified Brand"),
        help_text=_("Indicates if the brand is officially verified"),
    )
    is_featured = models.BooleanField(
        default=False,
        db_index=True,
        verbose_name=_("Featured Brand"),
        help_text=_("Featured brands appear in prominent positions"),
    )
    is_trending = models.BooleanField(
        default=False,
        db_index=True,
        verbose_name=_("Trending Brand"),
        help_text=_("Brand is currently trending"),
    )

    # Display & Sorting
    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Sort Order"),
        help_text=_("Sort order for brand display (lower numbers first)"),
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    verified_at = models.DateTimeField(
        blank=True, null=True, verbose_name=_("Verified At")
    )

    class Meta:
        verbose_name = _("Brand")
        verbose_name_plural = _("Brands")
        ordering = ["sort_order", "name"]
        indexes = [
            models.Index(fields=["status", "is_featured"]),
            models.Index(fields=["tier", "status"]),
            models.Index(fields=["is_verified", "created_at"]),
            models.Index(fields=["average_rating", "total_products"]),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return f"/brands/{self.slug}/"

    def save(self, *args, **kwargs):
        # Generate slug if not exists
        if not self.slug:
            self.slug = slugify(self.name)

        # Auto-generate meta fields if empty
        if not self.meta_title and self.name:
            self.meta_title = f"{self.name} - Products & Reviews"[:60]

        if not self.meta_description and self.description:
            self.meta_description = self.description[:160]

        # Update verification timestamp
        if self.is_verified and not self.verified_at:
            self.verified_at = timezone.now()

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        # Delete associated files when brand is deleted
        if self.logo:
            if os.path.isfile(self.logo.path):
                os.remove(self.logo.path)
        if self.banner_image:
            if os.path.isfile(self.banner_image.path):
                os.remove(self.banner_image.path)
        super().delete(*args, **kwargs)

    @property
    def logo_absolute_url(self):
        """Get absolute URL for brand logo"""
        if self.logo:
            return self.logo.url
        return None

    @property
    def banner_absolute_url(self):
        """Get absolute URL for brand banner"""
        if self.banner_image:
            return self.banner_image.url
        return None

    @property
    def is_active(self):
        """Check if brand is active"""
        return self.status == self.BrandStatus.ACTIVE

    def update_product_count(self):
        """Update total products count"""
        count = self.products.count()
        if self.total_products != count:
            self.total_products = count
            self.save(update_fields=["total_products"])

    def update_rating_stats(self):
        """Update average rating and total reviews"""
        from django.db.models import Avg, Count

        stats = self.products.aggregate(
            avg_rating=Avg("average_rating"), total_reviews=Count("reviews")
        )
        self.average_rating = stats["avg_rating"] or 0
        self.total_reviews = stats["total_reviews"] or 0
        self.save(update_fields=["average_rating", "total_reviews"])


class SellerCategory(models.Model):
    """
    Categories for sellers (e.g., Electronics, Textiles, Food & Beverages)
    Each category can have unique product field requirements
    """

    class CategoryType(models.TextChoices):
        ELECTRONICS = "ELECTRONICS", _("Electronics & Gadgets")
        TEXTILES = "TEXTILES", _("Textiles & Apparel")
        FOOD_BEVERAGES = "FOOD_BEVERAGES", _("Food & Beverages")
        FURNITURE = "FURNITURE", _("Furniture & Home Decor")
        BOOKS_MEDIA = "BOOKS_MEDIA", _("Books & Media")
        SPORTS_FITNESS = "SPORTS_FITNESS", _("Sports & Fitness")
        BEAUTY_PERSONAL_CARE = "BEAUTY_PERSONAL_CARE", _("Beauty & Personal Care")
        AUTOMOTIVE = "AUTOMOTIVE", _("Automotive & Parts")
        JEWELRY_ACCESSORIES = "JEWELRY_ACCESSORIES", _("Jewelry & Accessories")
        TOYS_GAMES = "TOYS_GAMES", _("Toys & Games")
        HEALTH_WELLNESS = "HEALTH_WELLNESS", _("Health & Wellness")
        OFFICE_SUPPLIES = "OFFICE_SUPPLIES", _("Office Supplies")
        GENERAL = "GENERAL", _("General Merchandise")

    name = models.CharField(
        max_length=50,
        choices=CategoryType.choices,
        unique=True,
        verbose_name=_("Category Name"),
    )
    display_name = models.CharField(
        max_length=100,
        verbose_name=_("Display Name"),
        help_text=_("Human-readable category name"),
    )
    description = models.TextField(blank=True, verbose_name=_("Category Description"))
    icon = models.CharField(
        max_length=50,
        blank=True,
        verbose_name=_("Icon Class"),
        help_text=_("CSS icon class or emoji for the category"),
    )

    # Product field requirements (JSON)
    required_product_fields = models.JSONField(
        default=dict,
        verbose_name=_("Required Product Fields"),
        help_text=_("JSON defining required fields for products in this category"),
    )
    optional_product_fields = models.JSONField(
        default=dict,
        verbose_name=_("Optional Product Fields"),
        help_text=_("JSON defining optional fields for products in this category"),
    )

    # Commission and limits
    default_commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=10.00,
        verbose_name=_("Default Commission Rate (%)"),
    )
    min_product_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        verbose_name=_("Minimum Product Price"),
    )

    is_active = models.BooleanField(default=True, verbose_name=_("Active"))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Seller Category")
        verbose_name_plural = _("Seller Categories")
        ordering = ["display_name"]

    def __str__(self):
        return self.display_name

    @property
    def product_count(self):
        """Count of products in this category"""
        return self.products.count() if hasattr(self, "products") else 0


class SellerCategoryApproval(models.Model):
    """
    Track seller approval status for each category
    A seller can be approved for multiple categories
    """

    class ApprovalStatus(models.TextChoices):
        PENDING = "PENDING", _("Pending Approval")
        APPROVED = "APPROVED", _("Approved for Category")
        REJECTED = "REJECTED", _("Rejected")
        SUSPENDED = "SUSPENDED", _("Suspended in Category")
        UNDER_REVIEW = "UNDER_REVIEW", _("Under Review")

    seller_profile = models.ForeignKey(
        "accounts.SellerProfile",
        on_delete=models.CASCADE,
        related_name="category_approvals",
        verbose_name=_("Seller Profile"),
    )
    category = models.ForeignKey(
        "SellerCategory",
        on_delete=models.CASCADE,
        related_name="seller_approvals",
        verbose_name=_("Category"),
    )
    status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
        verbose_name=_("Approval Status"),
    )

    # Approval tracking
    requested_at = models.DateTimeField(
        auto_now_add=True, verbose_name=_("Requested At")
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_seller_categories",
        verbose_name=_("Approved By"),
    )
    approved_at = models.DateTimeField(
        null=True, blank=True, verbose_name=_("Approved At")
    )
    rejection_reason = models.TextField(blank=True, verbose_name=_("Rejection Reason"))
    rejection_feedback = models.TextField(
        blank=True, verbose_name=_("Feedback for Rejection")
    )
    rejected_at = models.DateTimeField(
        null=True, blank=True, verbose_name=_("Rejected At")
    )

    # Additional notes
    admin_notes = models.TextField(blank=True, verbose_name=_("Admin Notes"))
    seller_response = models.TextField(
        blank=True, verbose_name=_("Seller Response to Rejection")
    )

    class Meta:
        verbose_name = _("Seller Category Approval")
        verbose_name_plural = _("Seller Category Approvals")
        unique_together = ("seller_profile", "category")
        ordering = ["-requested_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["seller_profile", "status"]),
        ]

    def __str__(self):
        return f"{self.seller_profile.business_name} - {self.category.display_name} ({self.status})"

    @property
    def is_approved(self):
        return self.status == self.ApprovalStatus.APPROVED

    @property
    def is_rejected(self):
        return self.status == self.ApprovalStatus.REJECTED

    @property
    def is_under_review(self):
        return self.status == self.ApprovalStatus.UNDER_REVIEW


class SellerDocumentVerification(models.Model):
    """
    Track individual document verification status
    Each document has its own verification workflow
    """

    class DocumentType(models.TextChoices):
        BUSINESS_LICENSE = "BUSINESS_LICENSE", _("Business License")
        GST_CERTIFICATE = "GST_CERTIFICATE", _("GST Certificate")
        PAN_CERTIFICATE = "PAN_CERTIFICATE", _("PAN Certificate")
        IDENTITY_PROOF = "IDENTITY_PROOF", _("Identity Proof")
        ADDRESS_PROOF = "ADDRESS_PROOF", _("Address Proof")
        BANK_STATEMENT = "BANK_STATEMENT", _("Bank Statement")
        INCORPORATION_CERTIFICATE = "INCORPORATION_CERTIFICATE", _(
            "Incorporation Certificate"
        )

    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", _("Pending Verification")
        VERIFIED = "VERIFIED", _("Verified")
        REJECTED = "REJECTED", _("Rejected")
        RESUBMISSION_REQUIRED = "RESUBMISSION_REQUIRED", _("Resubmission Required")

    seller_profile = models.ForeignKey(
        "accounts.SellerProfile",
        on_delete=models.CASCADE,
        related_name="document_verifications",
        verbose_name=_("Seller Profile"),
    )
    document_type = models.CharField(
        max_length=30, choices=DocumentType.choices, verbose_name=_("Document Type")
    )
    document_file = models.FileField(
        upload_to="seller_documents/%Y/%m/%d/", verbose_name=_("Document File")
    )
    status = models.CharField(
        max_length=30,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
        verbose_name=_("Verification Status"),
    )

    # Verification metadata
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Uploaded At"))
    verified_at = models.DateTimeField(
        null=True, blank=True, verbose_name=_("Verified At")
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_seller_documents",
        verbose_name=_("Verified By"),
    )

    # Rejection details
    rejection_reason = models.CharField(
        max_length=200, blank=True, verbose_name=_("Rejection Reason")
    )
    rejection_details = models.TextField(
        blank=True, verbose_name=_("Rejection Details")
    )

    # Resubmission tracking
    resubmissions_count = models.PositiveIntegerField(
        default=0, verbose_name=_("Resubmissions Count")
    )
    last_resubmitted_at = models.DateTimeField(
        null=True, blank=True, verbose_name=_("Last Resubmitted At")
    )

    # Extracted data (for reference)
    extracted_data = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_("Extracted Data"),
        help_text=_("OCR/Extracted information from document"),
    )

    class Meta:
        verbose_name = _("Seller Document Verification")
        verbose_name_plural = _("Seller Document Verifications")
        unique_together = ("seller_profile", "document_type")
        ordering = ["-uploaded_at"]
        indexes = [
            models.Index(fields=["seller_profile", "status"]),
            models.Index(fields=["status", "uploaded_at"]),
        ]

    def __str__(self):
        return (
            f"{self.seller_profile.business_name} - {self.get_document_type_display()}"
        )

    @property
    def is_verified(self):
        return self.status == self.VerificationStatus.VERIFIED

    def mark_as_rejected(self, reason, details, verified_by):
        """Mark document as rejected"""
        self.status = self.VerificationStatus.REJECTED
        self.rejection_reason = reason
        self.rejection_details = details
        self.verified_by = verified_by
        self.verified_at = timezone.now()
        self.resubmissions_count = 0
        self.save()

    def mark_as_verified(self, verified_by):
        """Mark document as verified"""
        self.status = self.VerificationStatus.VERIFIED
        self.verified_by = verified_by
        self.verified_at = timezone.now()
        self.save()

    def mark_for_resubmission(self, reason):
        """Request resubmission"""
        self.status = self.VerificationStatus.RESUBMISSION_REQUIRED
        self.rejection_reason = reason
        self.resubmissions_count += 1
        self.save()


class SellerVerificationChecklist(models.Model):
    """
    Track verification checklist items for each seller
    Helps admin and seller know what's pending
    """

    class ChecklistItemStatus(models.TextChoices):
        NOT_STARTED = "NOT_STARTED", _("Not Started")
        IN_PROGRESS = "IN_PROGRESS", _("In Progress")
        COMPLETED = "COMPLETED", _("Completed")
        FAILED = "FAILED", _("Failed - Resubmit")

    seller_profile = models.OneToOneField(
        "accounts.SellerProfile",
        on_delete=models.CASCADE,
        related_name="verification_checklist",
        verbose_name=_("Seller Profile"),
    )

    # Step 1: Basic Information
    step1_basic_info = models.CharField(
        max_length=20,
        choices=ChecklistItemStatus.choices,
        default=ChecklistItemStatus.NOT_STARTED,
        verbose_name=_("Step 1: Basic Information"),
    )

    # Step 2: Business Details
    step2_business_details = models.CharField(
        max_length=20,
        choices=ChecklistItemStatus.choices,
        default=ChecklistItemStatus.NOT_STARTED,
        verbose_name=_("Step 2: Business Details"),
    )

    # Step 3: Documents
    step3_documents = models.CharField(
        max_length=20,
        choices=ChecklistItemStatus.choices,
        default=ChecklistItemStatus.NOT_STARTED,
        verbose_name=_("Step 3: Documents"),
    )

    # Step 4: Financial Information
    step4_financial = models.CharField(
        max_length=20,
        choices=ChecklistItemStatus.choices,
        default=ChecklistItemStatus.NOT_STARTED,
        verbose_name=_("Step 4: Financial Information"),
    )

    # Overall verification status
    overall_status = models.CharField(
        max_length=20,
        choices=ChecklistItemStatus.choices,
        default=ChecklistItemStatus.NOT_STARTED,
        verbose_name=_("Overall Status"),
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Seller Verification Checklist")
        verbose_name_plural = _("Seller Verification Checklists")

    def __str__(self):
        return f"Checklist - {self.seller_profile.business_name}"

    @property
    def all_steps_completed(self):
        return all(
            [
                self.step1_basic_info == self.ChecklistItemStatus.COMPLETED,
                self.step2_business_details == self.ChecklistItemStatus.COMPLETED,
                self.step3_documents == self.ChecklistItemStatus.COMPLETED,
                self.step4_financial == self.ChecklistItemStatus.COMPLETED,
            ]
        )

    @property
    def completion_percentage(self):
        completed = sum(
            [
                1
                for status in [
                    self.step1_basic_info,
                    self.step2_business_details,
                    self.step3_documents,
                    self.step4_financial,
                ]
                if status == self.ChecklistItemStatus.COMPLETED
            ]
        )
        return (completed / 4) * 100


# Signal to create verification checklist
from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender="accounts.SellerProfile")
def create_verification_checklist(sender, instance, created, **kwargs):
    """Create verification checklist when seller profile is created"""
    if created:
        SellerVerificationChecklist.objects.get_or_create(seller_profile=instance)


# from django.db import models
# from django.contrib.auth.models import User
from django.utils.text import slugify
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.core.cache import cache
from eav.decorators import register_eav
from django_extensions.db.fields import AutoSlugField
import uuid


# ============================================================================
# 2. CATEGORY & ATTRIBUTE MODELS
# ============================================================================


class Category(models.Model):
    """Product categories with hierarchical structure"""

    name = models.CharField(max_length=200, db_index=True)
    description = models.TextField(blank=True)
    slug = AutoSlugField(populate_from="name", unique=True)

    # Hierarchy
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.CASCADE, related_name="children"
    )

    # SEO & Display
    meta_title = models.CharField(
        max_length=60, blank=True, help_text="For SEO (max 60 chars)"
    )
    meta_description = models.CharField(
        max_length=160, blank=True, help_text="For SEO (max 160 chars)"
    )
    meta_keywords = models.CharField(max_length=255, blank=True)

    # Media
    icon = models.ImageField(upload_to="category_icons/", blank=True, null=True)
    banner_image = models.ImageField(
        upload_to="category_banners/", blank=True, null=True
    )

    # Sorting & Visibility
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)
    is_featured = models.BooleanField(default=False, db_index=True)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["sort_order", "name"]
        indexes = [
            models.Index(fields=["parent", "is_active"]),
            models.Index(fields=["is_featured", "sort_order"]),
            models.Index(fields=["slug"]),
        ]

    def save(self, *args, **kwargs):
        # Generate slug if not exists
        if not self.slug:
            from django.utils.text import slugify

            self.slug = slugify(self.name)

        # If instance exists, check if name changed to update folder structure
        if self.pk:
            try:
                old_instance = Category.objects.get(pk=self.pk)
                if old_instance.name != self.name:
                    # Name changed, we should handle file movement
                    # For simplicity, we'll keep old files in old structure
                    # In production, you might want to move files
                    pass
            except Category.DoesNotExist:
                pass

        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return f"/category/{self.slug}/"

    def get_hierarchy_path(self):
        """Get complete category hierarchy"""
        path = [self.name]
        current = self.parent
        while current:
            path.insert(0, current.name)
            current = current.parent
        return " > ".join(path)

    def delete(self, *args, **kwargs):
        # Delete associated files when category is deleted
        if self.icon:
            if os.path.isfile(self.icon.path):
                os.remove(self.icon.path)
        if self.banner_image:
            if os.path.isfile(self.banner_image.path):
                os.remove(self.banner_image.path)
        super().delete(*args, **kwargs)


class Attribute(models.Model):
    """Product attributes (e.g., Size, Color, RAM)"""

    TYPE_CHOICES = [
        ("text", "Text"),
        ("number", "Number"),
        ("boolean", "Boolean"),
        ("select", "Select"),
        ("multiselect", "Multi Select"),
        ("date", "Date"),
    ]

    INPUT_CHOICES = [
        ("text_field", "Text Field"),
        ("textarea", "Text Area"),
        ("select_dropdown", "Select Dropdown"),
        ("checkbox", "Checkbox"),
        ("radio", "Radio Button"),
        ("date_picker", "Date Picker"),
    ]

    name = models.CharField(max_length=100, db_index=True)
    code = models.SlugField(
        unique=True, db_index=True, help_text="Unique code for attribute"
    )
    description = models.TextField(blank=True)
    data_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    input_type = models.CharField(max_length=30, choices=INPUT_CHOICES)

    # Validation & Display
    is_required = models.BooleanField(default=False)
    is_filterable = models.BooleanField(default=True)
    is_comparable = models.BooleanField(default=False)
    is_searchable = models.BooleanField(default=True)

    # Display Settings
    sort_order = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)

    # Validation Rules
    min_value = models.IntegerField(blank=True, null=True)
    max_value = models.IntegerField(blank=True, null=True)
    regex_pattern = models.CharField(
        max_length=255, blank=True, help_text="Regex for validation"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "name"]
        indexes = [
            models.Index(fields=["code"]),
            models.Index(fields=["data_type", "is_filterable"]),
        ]

    def __str__(self):
        return self.name


class AttributeOption(models.Model):
    """Options for select/multiselect attributes"""

    attribute = models.ForeignKey(
        Attribute, related_name="options", on_delete=models.CASCADE
    )
    value = models.CharField(max_length=100, db_index=True)
    label = models.CharField(max_length=100, help_text="Display label")
    sort_order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["attribute", "value"]
        ordering = ["sort_order", "value"]
        indexes = [
            models.Index(fields=["attribute", "sort_order"]),
        ]

    def __str__(self):
        return f"{self.attribute.name} - {self.value}"


class CategoryAttribute(models.Model):
    """Maps attributes to categories"""

    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="category_attributes"
    )
    attribute = models.ForeignKey(Attribute, on_delete=models.CASCADE)

    is_required = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["category", "attribute"]
        ordering = ["sort_order"]
        indexes = [
            models.Index(fields=["category", "is_required"]),
        ]

    def __str__(self):
        return f"{self.category.name} - {self.attribute.name}"


# ============================================================================
# 3. PRODUCT MODEL WITH EAV (ENTITY-ATTRIBUTE-VALUE)
# ============================================================================


@register_eav()
class Product(models.Model):
    """Minimal Product model - all product-specific fields moved to EAV attributes"""

    STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("ACTIVE", "Active"),
        ("INACTIVE", "Inactive"),
        ("DISCONTINUED", "Discontinued"),
    ]

    # Core relationships (cannot be attributes)
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    seller = models.ForeignKey(
        SellerProfile, on_delete=models.CASCADE, related_name="products"
    )
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="products", db_index=True
    )
    brand = models.ForeignKey(
        Brand,
        on_delete=models.PROTECT,
        related_name="products",
        null=True,
        blank=True,
        db_index=True,
    )

    # Essential identifiers (cannot be attributes)
    name = models.CharField(max_length=300, db_index=True)
    sku = models.CharField(max_length=100, unique=True, db_index=True)
    slug = AutoSlugField(populate_from="name", unique=True, db_index=True)

    # Core system fields (cannot be attributes)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="DRAFT", db_index=True
    )
    is_active = models.BooleanField(default=True, db_index=True)

    # Ratings & Reviews (system calculated - cannot be attributes)
    average_rating = models.FloatField(
        default=0, validators=[MinValueValidator(0), MaxValueValidator(5)]
    )
    total_reviews = models.PositiveIntegerField(default=0)

    # Timestamps (system managed - cannot be attributes)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["seller", "category"]),
            models.Index(fields=["status", "is_active"]),
            models.Index(fields=["sku"]),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return f"/products/{self.slug}/"

    def increment_review_count(self, rating):
        """Update total reviews and average rating"""
        total = self.total_reviews + 1
        avg = (self.average_rating * self.total_reviews + rating) / total
        self.average_rating = round(avg, 2)
        self.total_reviews = total
        self.save(update_fields=["average_rating", "total_reviews"])


class ProductImage(models.Model):
    """Product image gallery"""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="images"
    )
    image = models.ImageField(upload_to="products/")
    alt_text = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False, db_index=True)
    sort_order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order"]
        indexes = [
            models.Index(fields=["product", "is_primary"]),
        ]

    def __str__(self):
        return f"{self.product.name} - Image {self.sort_order}"

    def save(self, *args, **kwargs):
        # Ensure only one primary image per product
        if self.is_primary:
            ProductImage.objects.filter(product=self.product).exclude(
                pk=self.pk
            ).update(is_primary=False)
        super().save(*args, **kwargs)


# ============================================================================
# 4. INVENTORY & STOCK MANAGEMENT
# ============================================================================


class Warehouse(models.Model):
    """Warehouse/fulfillment center locations"""

    name = models.CharField(max_length=200, unique=True, db_index=True)
    code = models.CharField(max_length=20, unique=True)
    address = models.TextField()
    city = models.CharField(max_length=100, db_index=True)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=10)

    manager_name = models.CharField(max_length=100)
    manager_phone = models.CharField(max_length=15)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["code"]),
            models.Index(fields=["city", "is_active"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"


class ProductInventory(models.Model):
    """Inventory/Stock management for each warehouse"""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="inventory"
    )
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE)

    quantity = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(default=0)
    reorder_quantity = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ["product", "warehouse"]
        ordering = ["warehouse"]
        indexes = [
            models.Index(fields=["product", "warehouse"]),
            models.Index(fields=["quantity"]),
        ]

    def __str__(self):
        return f"{self.product.name} - {self.warehouse.name} ({self.quantity})"

    def is_low_stock(self):
        return self.quantity <= self.reorder_level

    def reserve_quantity(self, qty):
        """Reserve quantity for order"""
        if self.quantity >= qty:
            self.quantity -= qty
            self.save()
            return True
        return False

    def add_quantity(self, qty):
        """Add quantity back to stock"""
        self.quantity += qty
        self.save()


class InventoryLog(models.Model):
    """Audit log for inventory changes"""

    MOVEMENT_TYPE_CHOICES = [
        ("IN", "Stock In"),
        ("OUT", "Stock Out"),
        ("ADJUSTMENT", "Adjustment"),
        ("RETURN", "Return"),
        ("DAMAGE", "Damage"),
        ("TRANSFER", "Transfer"),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT)

    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPE_CHOICES)
    quantity_change = models.IntegerField()
    reference_number = models.CharField(
        max_length=100, blank=True, help_text="Order ID or Ref"
    )
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["product", "warehouse", "created_at"]),
            models.Index(fields=["movement_type", "created_at"]),
        ]

    def __str__(self):
        return f"{self.product.name} - {self.movement_type} ({self.quantity_change})"


# ============================================================================
# 5. PRODUCT REVIEWS & RATINGS
# ============================================================================


class ProductReview(models.Model):
    """Customer reviews and ratings"""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="reviews"
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    title = models.CharField(max_length=200)
    review_text = models.TextField()

    is_verified_purchase = models.BooleanField(default=False)
    is_helpful_count = models.PositiveIntegerField(default=0)
    is_unhelpful_count = models.PositiveIntegerField(default=0)

    is_approved = models.BooleanField(default=False, db_index=True)
    is_featured = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ["product", "user"]  # One review per user per product
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["product", "is_approved"]),
            models.Index(fields=["rating", "created_at"]),
            models.Index(fields=["user", "created_at"]),
        ]

    def __str__(self):
        return f"{self.product.name} - {self.user.username} ({self.rating}⭐)"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update product rating when review is approved
        if self.is_approved:
            self.product.increment_review_count(self.rating)


class ReviewComment(models.Model):
    """Replies to reviews"""

    review = models.ForeignKey(
        ProductReview, on_delete=models.CASCADE, related_name="comments"
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    comment_text = models.TextField()
    is_seller_reply = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["review", "created_at"]),
        ]

    def __str__(self):
        return f"Comment on {self.review.product.name}"


# ============================================================================
# 6. PRODUCT TAGS & SEO
# ============================================================================


class Tag(models.Model):
    """Product tags for better search and filtering"""

    name = models.CharField(max_length=100, unique=True, db_index=True)
    slug = AutoSlugField(populate_from="name", unique=True)
    description = models.TextField(blank=True)

    meta_title = models.CharField(max_length=60, blank=True)
    meta_description = models.CharField(max_length=160, blank=True)

    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "name"]
        indexes = [
            models.Index(fields=["slug"]),
        ]

    def __str__(self):
        return self.name


class ProductTag(models.Model):
    """Many-to-many relationship for products and tags"""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="product_tags"
    )
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE)

    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["product", "tag"]
        indexes = [
            models.Index(fields=["product", "tag"]),
            models.Index(fields=["tag"]),
        ]

    def __str__(self):
        return f"{self.product.name} - {self.tag.name}"


class SEOOptimization(models.Model):
    """Additional SEO optimization fields"""

    product = models.OneToOneField(
        Product, on_delete=models.CASCADE, related_name="seo_optimization"
    )

    canonical_url = models.URLField(blank=True)
    robots_meta = models.CharField(
        max_length=50,
        default="index, follow",
        help_text="e.g., index,follow or noindex,nofollow",
    )

    og_title = models.CharField(
        max_length=100, blank=True, help_text="Open Graph Title"
    )
    og_description = models.CharField(max_length=160, blank=True)
    og_image = models.ImageField(upload_to="seo/og_images/", blank=True, null=True)

    schema_markup = models.TextField(blank=True, help_text="JSON-LD schema markup")

    sitemap_priority = models.FloatField(
        default=0.5,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        help_text="0.0 - 1.0",
    )
    sitemap_changefreq = models.CharField(
        max_length=20,
        choices=[
            ("always", "Always"),
            ("hourly", "Hourly"),
            ("daily", "Daily"),
            ("weekly", "Weekly"),
            ("monthly", "Monthly"),
            ("yearly", "Yearly"),
            ("never", "Never"),
        ],
        default="weekly",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"SEO - {self.product.name}"


# ============================================================================
# 7. PRODUCT VARIANTS
# ============================================================================


class ProductVariant(models.Model):
    """Product variants (e.g., different sizes/colors of same product)"""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="variants"
    )

    name = models.CharField(max_length=300)
    sku = models.CharField(max_length=100, unique=True, db_index=True)

    price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    cost_price = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True
    )

    weight = models.FloatField(blank=True, null=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["product", "is_active"]),
            models.Index(fields=["sku"]),
        ]

    def __str__(self):
        return f"{self.product.name} - {self.name}"


class VariantAttribute(models.Model):
    """Attributes for a specific variant"""

    variant = models.ForeignKey(
        ProductVariant, on_delete=models.CASCADE, related_name="attributes"
    )
    attribute = models.ForeignKey(Attribute, on_delete=models.PROTECT)
    value = models.CharField(max_length=255)

    class Meta:
        unique_together = ["variant", "attribute"]
        indexes = [
            models.Index(fields=["variant"]),
            models.Index(fields=["attribute"]),
        ]

    def __str__(self):
        return f"{self.variant.name} - {self.attribute.name}: {self.value}"


# ============================================================================
# 8. PRODUCT RELATED & TRENDING
# ============================================================================


class RelatedProduct(models.Model):
    """Related products recommendations"""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="related_from"
    )
    related_product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="related_to"
    )

    relation_type = models.CharField(
        max_length=50,
        choices=[
            ("similar", "Similar Product"),
            ("complementary", "Complementary"),
            ("bundle", "Bundle"),
            ("upsell", "Upsell"),
        ],
    )

    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["product", "related_product"]
        ordering = ["sort_order"]
        indexes = [
            models.Index(fields=["product", "relation_type"]),
        ]

    def __str__(self):
        return (
            f"{self.product.name} -> {self.related_product.name} ({self.relation_type})"
        )


class ProductView(models.Model):
    """Track product views for analytics"""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="views")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )

    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)

    viewed_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=["product", "viewed_at"]),
            models.Index(fields=["user", "viewed_at"]),
        ]

    def __str__(self):
        return f"{self.product.name} viewed at {self.viewed_at}"
