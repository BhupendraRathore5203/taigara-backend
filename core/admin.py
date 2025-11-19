# core/admin.py
from django.contrib import admin
from core.models.settings import (
    SiteSettings, SocialMedia
)
from django.utils.html import format_html
from core.models.ip_models import IPRestrictionConfig, AllowedIP, BlockedIPLog


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Basic Information', {
            'fields': ('site_name', 'site_tagline', 'site_description')
        }),
        ('Branding', {
            'fields': ('logo', 'favicon')
        }),
        ('Contact Information', {
            'fields': ('contact_email', 'support_email', 'contact_phone', 
                      'whatsapp_number')
        }),
        ('Address', {
            'fields': ('address_line1', 'address_line2', 'city', 'state', 
                      'country', 'pincode', 'business_hours')
        }),
        ('Analytics & Tracking', {
            'fields': ('google_analytics_id', 'facebook_pixel_id')
        }),
        ('Feature Toggles', {
            'fields': ('enable_reviews', 'enable_wishlist', 'enable_compare', 
                      'enable_newsletter')
        }),
        ('Maintenance', {
            'fields': ('maintenance_mode', 'maintenance_message')
        }),
    )


@admin.register(SocialMedia)
class SocialMediaAdmin(admin.ModelAdmin):
    list_display = ('platform', 'profile_url', 'is_active', 'display_order')
    list_filter = ('platform', 'is_active')
    list_editable = ('display_order', 'is_active')
    ordering = ['display_order']






@admin.register(IPRestrictionConfig)
class IPRestrictionConfigAdmin(admin.ModelAdmin):
    list_display = ['enabled', 'block_message', 'updated_at']
    readonly_fields = ['updated_at', 'created_at']
    
    def has_add_permission(self, request):
        # Only allow one configuration
        return not IPRestrictionConfig.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AllowedIP)
class AllowedIPAdmin(admin.ModelAdmin):
    list_display = ['ip_address', 'ip_type', 'description', 'is_active', 'created_at']
    list_filter = ['ip_type', 'is_active', 'created_at']
    search_fields = ['ip_address', 'description']
    list_editable = ['is_active']
    actions = ['activate_ips', 'deactivate_ips']
    
    def activate_ips(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} IPs activated.')
    activate_ips.short_description = "Activate selected IPs"
    
    def deactivate_ips(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} IPs deactivated.')
    deactivate_ips.short_description = "Deactivate selected IPs"


@admin.register(BlockedIPLog)
class BlockedIPLogAdmin(admin.ModelAdmin):
    list_display = ['ip_address', 'path', 'method', 'timestamp', 'country']
    list_filter = ['method', 'timestamp', 'country']
    search_fields = ['ip_address', 'path', 'user_agent']
    readonly_fields = ['ip_address', 'user_agent', 'path', 'method', 'timestamp', 'country', 'reason']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return True