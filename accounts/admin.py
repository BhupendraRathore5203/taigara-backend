from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Count, Sum, Avg
from accounts.models import User, AdminProfile, SellerProfile, CustomerProfile
from django.utils import timezone

class AdminProfileInline(admin.StackedInline):
    """Inline admin profile for User admin"""
    model = AdminProfile
    can_delete = False
    verbose_name_plural = _('Admin Profile')
    fk_name = 'user'  # Specify which ForeignKey to use
    fieldsets = (
        (None, {
            'fields': (
                'role', 
                'department', 
                'employee_id',
            )
        }),
        (_('Permissions'), {
            'fields': (
                'can_manage_sellers',
                'can_manage_customers', 
                'can_manage_products',
                'can_manage_orders',
            )
        }),
        (_('Administrative'), {
            'fields': (
                'is_primary_contact',
                'notes',
            )
        }),
    )


class SellerProfileInline(admin.StackedInline):
    """Inline seller profile for User admin"""
    model = SellerProfile
    can_delete = False
    verbose_name_plural = _('Seller Profile')
    fk_name = 'user'  # Specify which ForeignKey to use
    fieldsets = (
        (None, {
            'fields': (
                'business_name',
                'business_type',
                'status',
            )
        }),
        (_('Business Details'), {
            'fields': (
                'gst_number',
                'pan_number',
                'business_address',
                'business_description',
                'website',
            )
        }),
        (_('Financial'), {
            'fields': (
                'commission_rate',
                'bank_account_number',
                'bank_name',
            )
        }),
        (_('Performance'), {
            'fields': (
                'total_products',
                'total_sales',
                'rating',
            )
        }),
        (_('Verification'), {
            'fields': (
                'verified_at',
                'verification_notes',
            )
        }),
    )
    readonly_fields = ('verified_at', 'total_products', 'total_sales', 'rating')


class CustomerProfileInline(admin.StackedInline):
    """Inline customer profile for User admin"""
    model = CustomerProfile
    can_delete = False
    verbose_name_plural = _('Customer Profile')
    fk_name = 'user'  # Specify which ForeignKey to use
    fieldsets = (
        (None, {
            'fields': (
                'date_of_birth',
            )
        }),
        (_('Address Information'), {
            'fields': (
                'shipping_address',
                'billing_address',
            )
        }),
        (_('Communication Preferences'), {
            'fields': (
                'communication_preference',
                'newsletter_subscribed',
                'marketing_emails',
            )
        }),
        (_('Loyalty Program'), {
            'fields': (
                'loyalty_points',
                'loyalty_tier',
                'total_orders',
                'total_spent',
            )
        }),
        (_('Preferences'), {
            'fields': (
                'preferences',
            )
        }),
    )
    readonly_fields = ('total_orders', 'total_spent')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Custom User admin with enhanced functionality"""
    
    list_display = (
        'email', 
        'first_name',
        'last_name',
        'username',
        'phone_number',
        'user_type', 
        'is_verified',
        'is_active', 
        'date_joined',
        'profile_link'
    )
    
    list_filter = (
        'user_type', 
        'is_verified',
        'is_active', 
        'is_staff', 
        'date_joined',
        'two_factor_enabled',
    )
    
    search_fields = (
        'email', 
        'phone_number',
        'first_name', 
        'last_name',
    )
    
    ordering = ('-date_joined',)
    
    readonly_fields = (
        'last_login', 
        'date_joined', 
        'last_updated',
        'last_password_change',
    )
    
    fieldsets = (
        (None, {
            'fields': ('email', 'password')
        }),
        (_('Personal Info'), {
            'fields': (
                'first_name', 
                'last_name', 
                'username', 
                'phone_number'
            )
        }),
        (_('User Type & Status'), {
            'fields': (
                'user_type',
                'is_verified',
                'is_active', 
                'is_staff', 
                'is_superuser',
            )
        }),
        (_('Security'), {
            'fields': (
                'two_factor_enabled',
                'last_password_change',
            )
        }),
        (_('Important Dates'), {
            'fields': (
                'last_login', 
                'date_joined',
                'last_updated',
            )
        }),
        (_('Permissions'), {
            'fields': (
                'groups', 
                'user_permissions',
            ),
            'classes': ('collapse',),
        }),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'email',
                'first_name',
                'last_name',
                'phone_number',
                'user_type',
                'password1', 
                'password2',
            ),
        }),
    )
    
    # Dynamic inlines based on user type
    def get_inline_instances(self, request, obj=None):
        if not obj:
            return []
        
        inlines = []
        if obj.user_type == User.UserTypes.ADMIN:
            inlines.append(AdminProfileInline(self.model, self.admin_site))
        elif obj.user_type == User.UserTypes.SELLER:
            inlines.append(SellerProfileInline(self.model, self.admin_site))
        elif obj.user_type == User.UserTypes.CUSTOMER:
            inlines.append(CustomerProfileInline(self.model, self.admin_site))
        
        return inlines
    
    def profile_link(self, obj):
        """Display link to the specific profile"""
        if obj.user_type == User.UserTypes.ADMIN and hasattr(obj, 'admin_profile'):
            url = reverse('admin:accounts_adminprofile_change', args=[obj.admin_profile.pk])
            return format_html('<a href="{}">View Admin Profile</a>', url)
        elif obj.user_type == User.UserTypes.SELLER and hasattr(obj, 'seller_profile'):
            url = reverse('admin:accounts_sellerprofile_change', args=[obj.seller_profile.pk])
            return format_html('<a href="{}">View Seller Profile</a>', url)
        elif obj.user_type == User.UserTypes.CUSTOMER and hasattr(obj, 'customer_profile'):
            url = reverse('admin:accounts_customerprofile_change', args=[obj.customer_profile.pk])
            return format_html('<a href="{}">View Customer Profile</a>', url)
        return "No Profile"
    
    profile_link.short_description = _('Profile')
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'admin_profile', 'seller_profile', 'customer_profile'
        )


class IsVerifiedFilter(admin.SimpleListFilter):
    """Custom filter for verified sellers"""
    title = _('Verified Status')
    parameter_name = 'is_verified'

    def lookups(self, request, model_admin):
        return (
            ('verified', _('Verified')),
            ('not_verified', _('Not Verified')),
        )

    def queryset(self, request, queryset):
        if self.value() == 'verified':
            return queryset.filter(verified_at__isnull=False)
        if self.value() == 'not_verified':
            return queryset.filter(verified_at__isnull=True)
        return queryset


@admin.register(AdminProfile)
class AdminProfileAdmin(admin.ModelAdmin):
    """Admin profile administration"""
    
    list_display = (
        'user',
        'role',
        'department',
        'employee_id',
        'is_primary_contact',
        'can_manage_all',
        'created_at',
    )
    
    list_filter = (
        'role',
        'department',
        'is_primary_contact',
        'can_manage_sellers',
        'can_manage_customers',
        'can_manage_products',
        'can_manage_orders',
        'created_at',
    )
    
    search_fields = (
        'user__email',
        'user__first_name',
        'user__last_name',
        'department',
        'employee_id',
    )
    
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        (None, {
            'fields': (
                'user',
                'role',
                'department',
                'employee_id',
            )
        }),
        (_('Permission Flags'), {
            'fields': (
                'can_manage_sellers',
                'can_manage_customers',
                'can_manage_products',
                'can_manage_orders',
            )
        }),
        (_('Administrative Settings'), {
            'fields': (
                'is_primary_contact',
                'notes',
            )
        }),
        (_('Timestamps'), {
            'fields': (
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


class TotalSalesRangeFilter(admin.SimpleListFilter):
    """Custom filter for seller total sales ranges"""
    title = _('Total Sales Range')
    parameter_name = 'sales_range'

    def lookups(self, request, model_admin):
        return (
            ('0-1000', _('0 - 1,000')),
            ('1000-10000', _('1,000 - 10,000')),
            ('10000-50000', _('10,000 - 50,000')),
            ('50000+', _('50,000+')),
        )

    def queryset(self, request, queryset):
        if self.value() == '0-1000':
            return queryset.filter(total_sales__range=(0, 1000))
        if self.value() == '1000-10000':
            return queryset.filter(total_sales__range=(1000, 10000))
        if self.value() == '10000-50000':
            return queryset.filter(total_sales__range=(10000, 50000))
        if self.value() == '50000+':
            return queryset.filter(total_sales__gte=50000)
        return queryset


@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):
    """Seller profile administration"""
    
    list_display = (
        'business_name',
        'user',
        'business_type',
        'status',
        'is_verified_seller',
        'total_products',
        'total_sales',
        'rating',
        'commission_rate',
        'verified_at',
    )
    
    list_filter = (
        'status',
        'business_type',
        IsVerifiedFilter,
        TotalSalesRangeFilter,
        'commission_rate',
        'verified_at',
        'created_at',
    )
    
    search_fields = (
        'business_name',
        'user__email',
        'gst_number',
        'pan_number',
        'business_address',
    )
    
    readonly_fields = (
        'verified_at',
        'created_at',
        'updated_at',
        'total_products',
        'total_sales',
        'rating',
    )
    
    list_editable = ('status', 'commission_rate')
    
    fieldsets = (
        (None, {
            'fields': (
                'user',
                'business_name',
                'business_type',
                'status',
            )
        }),
        (_('Registration Details'), {
            'fields': (
                'gst_number',
                'pan_number',
            )
        }),
        (_('Business Information'), {
            'fields': (
                'business_address',
                'business_description',
                'website',
            )
        }),
        (_('Financial Information'), {
            'fields': (
                'commission_rate',
                'bank_account_number',
                'bank_name',
            )
        }),
        (_('Performance Metrics'), {
            'fields': (
                'total_products',
                'total_sales',
                'rating',
            )
        }),
        (_('Verification'), {
            'fields': (
                'verified_at',
                'verification_notes',
            )
        }),
        (_('Timestamps'), {
            'fields': (
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['approve_sellers', 'suspend_sellers', 'mark_as_under_review']
    
    def approve_sellers(self, request, queryset):
        """Approve selected sellers"""
        updated = queryset.update(
            status=SellerProfile.SellerStatus.APPROVED,
            verified_at=timezone.now()
        )
        self.message_user(
            request, 
            _('Successfully approved %(count)d sellers.') % {'count': updated}
        )
    
    approve_sellers.short_description = _('Approve selected sellers')
    
    def suspend_sellers(self, request, queryset):
        """Suspend selected sellers"""
        updated = queryset.update(status=SellerProfile.SellerStatus.SUSPENDED)
        self.message_user(
            request, 
            _('Successfully suspended %(count)d sellers.') % {'count': updated}
        )
    
    suspend_sellers.short_description = _('Suspend selected sellers')
    
    def mark_as_under_review(self, request, queryset):
        """Mark selected sellers as under review"""
        updated = queryset.update(status=SellerProfile.SellerStatus.UNDER_REVIEW)
        self.message_user(
            request, 
            _('Successfully marked %(count)d sellers as under review.') % {'count': updated}
        )
    
    mark_as_under_review.short_description = _('Mark selected sellers as under review')
    
    def is_verified_seller(self, obj):
        """Display verification status with icon"""
        return obj.is_verified_seller
    
    is_verified_seller.boolean = True
    is_verified_seller.short_description = _('Verified')
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


class LoyaltyTierFilter(admin.SimpleListFilter):
    """Custom filter for customer loyalty tiers"""
    title = _('Loyalty Tier')
    parameter_name = 'loyalty_tier'

    def lookups(self, request, model_admin):
        return (
            ('BRONZE', _('Bronze')),
            ('SILVER', _('Silver')),
            ('GOLD', _('Gold')),
            ('PLATINUM', _('Platinum')),
            ('DIAMOND', _('Diamond')),
        )

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(loyalty_tier=self.value())
        return queryset


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    """Customer profile administration"""
    
    list_display = (
        'user',
        'age',
        'loyalty_tier',
        'loyalty_points',
        'total_orders',
        'total_spent',
        'newsletter_subscribed',
        'is_premium_customer',
        'created_at',
    )
    
    list_filter = (
        LoyaltyTierFilter,
        'communication_preference',
        'newsletter_subscribed',
        'marketing_emails',
        'created_at',
    )
    
    search_fields = (
        'user__email',
        'user__first_name',
        'user__last_name',
        'shipping_address',
        'billing_address',
    )
    
    readonly_fields = (
        'total_orders',
        'total_spent',
        'created_at',
        'updated_at',
    )
    
    fieldsets = (
        (None, {
            'fields': (
                'user',
                'date_of_birth',
            )
        }),
        (_('Address Information'), {
            'fields': (
                'shipping_address',
                'billing_address',
            )
        }),
        (_('Communication Preferences'), {
            'fields': (
                'communication_preference',
                'newsletter_subscribed',
                'marketing_emails',
            )
        }),
        (_('Loyalty Program'), {
            'fields': (
                'loyalty_points',
                'loyalty_tier',
                'total_orders',
                'total_spent',
            )
        }),
        (_('Preferences'), {
            'fields': (
                'preferences',
            )
        }),
        (_('Timestamps'), {
            'fields': (
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',)
        }),
    )
    
    def is_premium_customer(self, obj):
        """Display premium status with icon"""
        return obj.is_premium_customer
    
    is_premium_customer.boolean = True
    is_premium_customer.short_description = _('Premium')
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


# Admin site customization
admin.site.site_header = _('User Management System')
admin.site.site_title = _('User Management Admin')
admin.site.index_title = _('User Management Administration')