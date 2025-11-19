from django.contrib import admin
from django.contrib.auth.models import Group
from django.utils.html import format_html
from django.urls import reverse
from django.utils.text import Truncator
from django import forms

from .models import (
    # Seller models
    Brand, SellerCategory, SellerCategoryApproval, SellerDocumentVerification,
    SellerVerificationChecklist,
    
    # Category & Attribute models
    Category, Attribute, AttributeOption, CategoryAttribute,
    
    # Product models
    Product, ProductImage,
    
    # Inventory models
    Warehouse, ProductInventory, InventoryLog,
    
    # Review models
    ProductReview, ReviewComment,
    
    # Tag & SEO models
    Tag, ProductTag, SEOOptimization,
    
    # Variant models
    ProductVariant, VariantAttribute,
    
    # Related products
    RelatedProduct, ProductView
)


# ============================================================================
# SELLER MODELS ADMIN
# ============================================================================

@admin.register(SellerCategory)
class SellerCategoryAdmin(admin.ModelAdmin):
    list_display = ['display_name', 'name', 'default_commission_rate', 'is_active', 'created_at']
    list_filter = ['is_active', 'name']
    search_fields = ['display_name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'display_name', 'description', 'icon')
        }),
        ('Product Fields Configuration', {
            'fields': ('required_product_fields', 'optional_product_fields'),
            'classes': ('collapse',)
        }),
        ('Pricing & Commission', {
            'fields': ('default_commission_rate', 'min_product_price')
        }),
        ('Status', {
            'fields': ('is_active', 'created_at', 'updated_at')
        })
    )


class SellerCategoryApprovalInline(admin.TabularInline):
    model = SellerCategoryApproval
    extra = 0
    readonly_fields = ['requested_at', 'approved_at', 'rejected_at']
    fields = ['category', 'status', 'requested_at', 'approved_at']


@admin.register(SellerCategoryApproval)
class SellerCategoryApprovalAdmin(admin.ModelAdmin):
    list_display = ['seller_profile', 'category', 'status', 'requested_at', 'approved_at']
    list_filter = ['status', 'category', 'requested_at']
    search_fields = ['seller_profile__business_name', 'category__display_name']
    readonly_fields = ['requested_at', 'approved_at', 'rejected_at']
    list_editable = ['status']
    
    fieldsets = (
        ('Approval Information', {
            'fields': ('seller_profile', 'category', 'status')
        }),
        ('Approval Details', {
            'fields': ('requested_at', 'approved_by', 'approved_at')
        }),
        ('Rejection Details', {
            'fields': ('rejection_reason', 'rejection_feedback', 'rejected_at'),
            'classes': ('collapse',)
        }),
        ('Additional Information', {
            'fields': ('admin_notes', 'seller_response'),
            'classes': ('collapse',)
        })
    )


@admin.register(SellerDocumentVerification)
class SellerDocumentVerificationAdmin(admin.ModelAdmin):
    list_display = ['seller_profile', 'document_type', 'status', 'uploaded_at', 'verified_at']
    list_filter = ['status', 'document_type', 'uploaded_at']
    search_fields = ['seller_profile__business_name']
    readonly_fields = ['uploaded_at', 'verified_at', 'resubmissions_count']
    list_editable = ['status']
    
    fieldsets = (
        ('Document Information', {
            'fields': ('seller_profile', 'document_type', 'document_file', 'status')
        }),
        ('Verification Details', {
            'fields': ('uploaded_at', 'verified_by', 'verified_at')
        }),
        ('Rejection Details', {
            'fields': ('rejection_reason', 'rejection_details'),
            'classes': ('collapse',)
        }),
        ('Resubmission Tracking', {
            'fields': ('resubmissions_count', 'last_resubmitted_at'),
            'classes': ('collapse',)
        }),
        ('Extracted Data', {
            'fields': ('extracted_data',),
            'classes': ('collapse',)
        })
    )


@admin.register(SellerVerificationChecklist)
class SellerVerificationChecklistAdmin(admin.ModelAdmin):
    list_display = ['seller_profile', 'step1_basic_info', 'step2_business_details', 
                   'step3_documents', 'step4_financial', 'overall_status', 'completion_percentage']
    list_filter = ['overall_status', 'step1_basic_info', 'step2_business_details', 
                  'step3_documents', 'step4_financial']
    search_fields = ['seller_profile__business_name']
    readonly_fields = ['created_at', 'updated_at', 'completion_percentage', 'all_steps_completed']
    
    def completion_percentage(self, obj):
        return f"{obj.completion_percentage:.1f}%"
    completion_percentage.short_description = 'Completion %'


# ============================================================================
# CATEGORY & ATTRIBUTE MODELS ADMIN
# ============================================================================

class CategoryAttributeInline(admin.TabularInline):
    model = CategoryAttribute
    extra = 1
    fields = ['attribute', 'is_required', 'sort_order']


class AttributeOptionInline(admin.TabularInline):
    model = AttributeOption
    extra = 1
    fields = ['value', 'label', 'sort_order']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'is_active', 'is_featured', 'sort_order', 'product_count']
    list_filter = ['is_active', 'is_featured', 'parent']
    search_fields = ['name', 'description']
    readonly_fields = ['slug', 'created_at', 'updated_at']
    inlines = [CategoryAttributeInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'parent', 'description')
        }),
        ('Display & Media', {
            'fields': ('icon', 'banner_image', 'sort_order')
        }),
        ('SEO Information', {
            'fields': ('meta_title', 'meta_description', 'meta_keywords'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_active', 'is_featured')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = 'Products'


@admin.register(Attribute)
class AttributeAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'data_type', 'input_type', 'is_required', 
                   'is_filterable', 'is_visible', 'sort_order']
    list_filter = ['data_type', 'input_type', 'is_required', 'is_filterable', 'is_visible']
    search_fields = ['name', 'code']
    prepopulated_fields = {'code': ['name']}
    readonly_fields = ['created_at', 'updated_at']
    inlines = [AttributeOptionInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'code', 'description', 'data_type', 'input_type')
        }),
        ('Validation & Display', {
            'fields': ('is_required', 'is_filterable', 'is_comparable', 'is_searchable')
        }),
        ('Display Settings', {
            'fields': ('sort_order', 'is_visible')
        }),
        ('Validation Rules', {
            'fields': ('min_value', 'max_value', 'regex_pattern'),
            'classes': ('collapse',)
        })
    )


@admin.register(AttributeOption)
class AttributeOptionAdmin(admin.ModelAdmin):
    list_display = ['attribute', 'value', 'label', 'sort_order']
    list_filter = ['attribute']
    search_fields = ['attribute__name', 'value', 'label']
    readonly_fields = ['created_at']


@admin.register(CategoryAttribute)
class CategoryAttributeAdmin(admin.ModelAdmin):
    list_display = ['category', 'attribute', 'is_required', 'sort_order']
    list_filter = ['category', 'attribute', 'is_required']
    search_fields = ['category__name', 'attribute__name']


# ============================================================================
# PRODUCT MODELS ADMIN (UPDATED FOR EAV-ONLY FIELDS)
# ============================================================================

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ['image', 'alt_text', 'is_primary', 'sort_order']
    readonly_fields = ['created_at']


class ProductInventoryInline(admin.TabularInline):
    model = ProductInventory
    extra = 1
    fields = ['warehouse', 'quantity', 'reorder_level', 'reorder_quantity']
    readonly_fields = ['created_at', 'updated_at']


class ProductReviewInline(admin.TabularInline):
    model = ProductReview
    extra = 0
    fields = ['user', 'rating', 'title', 'is_approved']
    readonly_fields = ['created_at']
    can_delete = False


# Custom form for handling EAV attributes dynamically
class ProductAdminForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = '__all__'
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        instance = kwargs.get('instance')
        
        # Add dynamic fields for EAV attributes if we have a product instance with category
        if instance and instance.category:
            self.add_eav_fields(instance)
    
    def add_eav_fields(self, product):
        """Dynamically add form fields for EAV attributes"""
        category_attrs = CategoryAttribute.objects.filter(
            category=product.category
        ).select_related('attribute')
        
        for cat_attr in category_attrs:
            attr = cat_attr.attribute
            field_name = f"eav_{attr.code}"
            
            # Get current value
            initial_value = None
            try:
                initial_value = getattr(product.eav, attr.code, None)
            except:
                pass
            
            # Create appropriate form field based on data type
            if attr.data_type == 'text':
                if attr.input_type == 'textarea':
                    self.fields[field_name] = forms.CharField(
                        widget=forms.Textarea,
                        required=cat_attr.is_required,
                        label=attr.name,
                        initial=initial_value,
                        help_text=attr.description
                    )
                else:
                    self.fields[field_name] = forms.CharField(
                        required=cat_attr.is_required,
                        label=attr.name,
                        initial=initial_value,
                        help_text=attr.description,
                        max_length=255
                    )
            elif attr.data_type == 'number':
                self.fields[field_name] = forms.FloatField(
                    required=cat_attr.is_required,
                    label=attr.name,
                    initial=initial_value,
                    help_text=attr.description
                )
            elif attr.data_type == 'boolean':
                self.fields[field_name] = forms.BooleanField(
                    required=False,
                    label=attr.name,
                    initial=bool(initial_value),
                    help_text=attr.description
                )
            elif attr.data_type in ['select', 'multiselect']:
                choices = [(opt.value, opt.label) for opt in attr.options.all()]
                if attr.data_type == 'select':
                    self.fields[field_name] = forms.ChoiceField(
                        choices=choices,
                        required=cat_attr.is_required,
                        label=attr.name,
                        initial=initial_value,
                        help_text=attr.description
                    )
                else:
                    self.fields[field_name] = forms.MultipleChoiceField(
                        choices=choices,
                        required=cat_attr.is_required,
                        label=attr.name,
                        initial=initial_value.split(',') if initial_value else [],
                        help_text=attr.description
                    )
    
    def save(self, commit=True):
        product = super().save(commit=False)
        
        if commit:
            product.save()
            
            # Save EAV attributes
            if product.category:
                for field_name, value in self.cleaned_data.items():
                    if field_name.startswith('eav_'):
                        attr_code = field_name[4:]  # Remove 'eav_' prefix
                        try:
                            setattr(product.eav, attr_code, value)
                        except Exception as e:
                            # Log error but don't break the save
                            print(f"Error setting attribute {attr_code}: {e}")
        
        return product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductAdminForm
    list_display = ['name', 'sku', 'seller', 'category', 'status', 'is_active', 
                   'average_rating', 'total_reviews', 'created_at', 'eav_price']
    list_filter = ['status', 'is_active', 'category', 'created_at']
    search_fields = ['name', 'sku', 'seller__business_name']
    list_editable = ['status', 'is_active']
    readonly_fields = ['slug', 'created_at', 'updated_at', 'published_at', 
                      'average_rating', 'total_reviews', 'eav_attributes_display']
    inlines = [ProductImageInline, ProductInventoryInline, ProductReviewInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('seller', 'category', 'brand', 'name', 'sku')
        }),
        ('Status & Visibility', {
            'fields': ('status', 'is_active')
        }),
        ('Dynamic Attributes', {
            'fields': (),
            'description': 'Attributes will appear below based on the selected category',
            'classes': ('collapse',)
        }),
        ('Ratings & Reviews', {
            'fields': ('average_rating', 'total_reviews'),
            'classes': ('collapse',)
        }),
        ('Current Attributes Preview', {
            'fields': ('eav_attributes_display',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'published_at'),
            'classes': ('collapse',)
        })
    )
    
    def eav_price(self, obj):
        """Display price from EAV in list view"""
        try:
            price = getattr(obj.eav, 'price', None)
            if price:
                return f"${float(price):.2f}"
        except:
            pass
        return "-"
    eav_price.short_description = 'Price'
    
    def eav_attributes_display(self, obj):
        """Display EAV attributes in read-only format"""
        if not obj.pk:
            return "Save product first to view attributes"
        
        attributes = []
        try:
            # Get category attributes
            category_attrs = CategoryAttribute.objects.filter(
                category=obj.category
            ).select_related('attribute')
            
            for cat_attr in category_attrs:
                attr = cat_attr.attribute
                try:
                    value = getattr(obj.eav, attr.code, None)
                    if value is not None:
                        attributes.append(f"<strong>{attr.name}:</strong> {value}")
                except:
                    continue
            
            if attributes:
                return format_html('<br>'.join(attributes))
            else:
                return "No attributes set"
                
        except Exception as e:
            return f"Error loading attributes: {str(e)}"
    
    eav_attributes_display.short_description = "Current Attributes"
    eav_attributes_display.allow_tags = True
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('seller', 'category', 'brand')
    
    def get_fieldsets(self, request, obj=None):
        """Dynamically add EAV fields to fieldsets"""
        fieldsets = super().get_fieldsets(request, obj)
        
        if obj and obj.category:
            # Convert fieldsets to list to modify it
            fieldsets = list(fieldsets)
            
            # Find the Dynamic Attributes fieldset and add actual fields
            for i, (name, data) in enumerate(fieldsets):
                if name == 'Dynamic Attributes':
                    # Get EAV fields for this category
                    eav_fields = []
                    category_attrs = CategoryAttribute.objects.filter(
                        category=obj.category
                    ).select_related('attribute')
                    
                    for cat_attr in category_attrs:
                        eav_fields.append(f"eav_{cat_attr.attribute.code}")
                    
                    # Update the fieldset with actual fields
                    fieldsets[i] = (
                        'Dynamic Attributes', 
                        {
                            'fields': tuple(eav_fields),
                            'classes': data.get('classes', [])
                        }
                    )
                    break
        
        return fieldsets
    
    def render_change_form(self, request, context, add=False, change=False, form_url='', obj=None):
        """Add custom context for EAV attributes"""
        if obj and obj.category:
            context['show_eav_fields'] = True
        else:
            context['show_eav_fields'] = False
            
        return super().render_change_form(request, context, add, change, form_url, obj)


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ['product', 'image_preview', 'is_primary', 'sort_order', 'created_at']
    list_filter = ['is_primary', 'created_at']
    search_fields = ['product__name', 'alt_text']
    list_editable = ['is_primary', 'sort_order']
    readonly_fields = ['created_at']
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" />', obj.image.url)
        return "-"
    image_preview.short_description = 'Preview'


# ============================================================================
# INVENTORY MODELS ADMIN
# ============================================================================

@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'city', 'state', 'is_active', 'created_at']
    list_filter = ['is_active', 'state', 'city']
    search_fields = ['name', 'code', 'city']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'code', 'is_active')
        }),
        ('Address', {
            'fields': ('address', 'city', 'state', 'country', 'postal_code')
        }),
        ('Contact Information', {
            'fields': ('manager_name', 'manager_phone')
        })
    )


@admin.register(ProductInventory)
class ProductInventoryAdmin(admin.ModelAdmin):
    list_display = ['product', 'warehouse', 'quantity', 'reorder_level', 'is_low_stock', 'updated_at']
    list_filter = ['warehouse', 'updated_at']
    search_fields = ['product__name', 'warehouse__name']
    readonly_fields = ['created_at', 'updated_at', 'is_low_stock']
    
    def is_low_stock(self, obj):
        return obj.is_low_stock()
    is_low_stock.boolean = True
    is_low_stock.short_description = 'Low Stock'


@admin.register(InventoryLog)
class InventoryLogAdmin(admin.ModelAdmin):
    list_display = ['product', 'warehouse', 'movement_type', 'quantity_change', 
                   'reference_number', 'created_at', 'created_by']
    list_filter = ['movement_type', 'warehouse', 'created_at']
    search_fields = ['product__name', 'reference_number', 'notes']
    readonly_fields = ['created_at']
    
    fieldsets = (
        ('Movement Information', {
            'fields': ('product', 'warehouse', 'movement_type', 'quantity_change')
        }),
        ('Reference', {
            'fields': ('reference_number', 'notes')
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at')
        })
    )


# ============================================================================
# REVIEW MODELS ADMIN
# ============================================================================

class ReviewCommentInline(admin.TabularInline):
    model = ReviewComment
    extra = 0
    readonly_fields = ['created_at', 'updated_at']
    fields = ['user', 'comment_text', 'is_seller_reply', 'created_at']


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating', 'title_preview', 'is_verified_purchase', 
                   'is_approved', 'is_featured', 'created_at']
    list_filter = ['rating', 'is_approved', 'is_featured', 'is_verified_purchase', 'created_at']
    search_fields = ['product__name', 'user__username', 'title', 'review_text']
    list_editable = ['is_approved', 'is_featured']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [ReviewCommentInline]
    
    fieldsets = (
        ('Review Information', {
            'fields': ('product', 'user', 'rating', 'title', 'review_text')
        }),
        ('Verification', {
            'fields': ('is_verified_purchase', 'is_approved', 'is_featured')
        }),
        ('Helpfulness', {
            'fields': ('is_helpful_count', 'is_unhelpful_count'),
            'classes': ('collapse',)
        })
    )
    
    def title_preview(self, obj):
        return Truncator(obj.title).chars(50)
    title_preview.short_description = 'Title'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('product', 'user')


@admin.register(ReviewComment)
class ReviewCommentAdmin(admin.ModelAdmin):
    list_display = ['review', 'user', 'is_seller_reply', 'comment_preview', 'created_at']
    list_filter = ['is_seller_reply', 'created_at']
    search_fields = ['review__product__name', 'user__username', 'comment_text']
    readonly_fields = ['created_at', 'updated_at']
    
    def comment_preview(self, obj):
        return Truncator(obj.comment_text).chars(50)
    comment_preview.short_description = 'Comment'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('review__product', 'user')


# ============================================================================
# TAG & SEO MODELS ADMIN
# ============================================================================

class ProductTagInline(admin.TabularInline):
    model = ProductTag
    extra = 1
    readonly_fields = ['added_at']


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'is_active', 'sort_order', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    list_editable = ['is_active', 'sort_order']
    prepopulated_fields = {'slug': ['name']}
    readonly_fields = ['created_at']
    inlines = [ProductTagInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'description')
        }),
        ('SEO Information', {
            'fields': ('meta_title', 'meta_description'),
            'classes': ('collapse',)
        }),
        ('Display', {
            'fields': ('is_active', 'sort_order')
        })
    )


@admin.register(ProductTag)
class ProductTagAdmin(admin.ModelAdmin):
    list_display = ['product', 'tag', 'added_at']
    list_filter = ['tag', 'added_at']
    search_fields = ['product__name', 'tag__name']
    readonly_fields = ['added_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('product', 'tag')


@admin.register(SEOOptimization)
class SEOOptimizationAdmin(admin.ModelAdmin):
    list_display = ['product', 'robots_meta', 'sitemap_priority', 'sitemap_changefreq', 'updated_at']
    list_filter = ['robots_meta', 'sitemap_changefreq']
    search_fields = ['product__name']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('product',)
        }),
        ('Canonical & Robots', {
            'fields': ('canonical_url', 'robots_meta')
        }),
        ('Open Graph', {
            'fields': ('og_title', 'og_description', 'og_image'),
            'classes': ('collapse',)
        }),
        ('Schema Markup', {
            'fields': ('schema_markup',),
            'classes': ('collapse',)
        }),
        ('Sitemap', {
            'fields': ('sitemap_priority', 'sitemap_changefreq')
        })
    )


# ============================================================================
# VARIANT MODELS ADMIN
# ============================================================================

class VariantAttributeInline(admin.TabularInline):
    model = VariantAttribute
    extra = 1
    fields = ['attribute', 'value']


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ['product', 'name', 'sku', 'price', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['product__name', 'name', 'sku']
    list_editable = ['is_active']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [VariantAttributeInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('product', 'name', 'sku')
        }),
        ('Pricing', {
            'fields': ('price', 'cost_price')
        }),
        ('Weight', {
            'fields': ('weight',)
        }),
        ('Status', {
            'fields': ('is_active',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('product')


@admin.register(VariantAttribute)
class VariantAttributeAdmin(admin.ModelAdmin):
    list_display = ['variant', 'attribute', 'value']
    list_filter = ['attribute']
    search_fields = ['variant__product__name', 'attribute__name', 'value']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('variant__product', 'attribute')


# ============================================================================
# RELATED PRODUCTS & ANALYTICS ADMIN
# ============================================================================

@admin.register(RelatedProduct)
class RelatedProductAdmin(admin.ModelAdmin):
    list_display = ['product', 'related_product', 'relation_type', 'sort_order', 'created_at']
    list_filter = ['relation_type', 'created_at']
    search_fields = ['product__name', 'related_product__name']
    list_editable = ['relation_type', 'sort_order']
    readonly_fields = ['created_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('product', 'related_product')


@admin.register(ProductView)
class ProductViewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'ip_address', 'viewed_at']
    list_filter = ['viewed_at']
    search_fields = ['product__name', 'user__username', 'ip_address']
    readonly_fields = ['viewed_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('product', 'user')


# ============================================================================
# ADMIN SITE CONFIGURATION
# ============================================================================

# Customize admin site header and title
# admin.site.site_header = "E-commerce Platform Administration"
# admin.site.site_title = "E-commerce Admin"
# admin.site.index_title = "Welcome to E-commerce Platform Admin"

# Unregister default Group if not needed
# admin.site.unregister(Group)

# Optional: Custom admin ordering
def get_app_list(self, request, app_label=None):
    """
    Return a sorted list of all the installed apps that have been
    registered in this site.
    """
    app_dict = self._build_app_dict(request, app_label)
    
    # Sort the apps alphabetically
    app_list = sorted(app_dict.values(), key=lambda x: x['name'].lower())
    
    # Sort the models alphabetically within each app
    for app in app_list:
        app['models'].sort(key=lambda x: x['name'])
    
    return app_list

admin.AdminSite.get_app_list = get_app_list


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'founding_year', 'country_of_origin']