# adminpanel/models.py
from django.db import models
from django.core.validators import validate_ipv4_address, validate_ipv6_address
from django.core.exceptions import ValidationError
import ipaddress


class IPRestrictionConfig(models.Model):
    """Global configuration for IP restrictions"""
    
    ENABLED_CHOICES = [
        ('ENABLED', 'Enabled - Restrict by IP'),
        ('DISABLED', 'Disabled - Allow all IPs'),
        ('WHITELIST_ONLY', 'Whitelist Only - Block all except allowed IPs'),
    ]
    
    enabled = models.CharField(
        max_length=20,
        choices=ENABLED_CHOICES,
        default='ENABLED',
        help_text="Enable or disable IP restrictions"
    )
    
    block_message = models.TextField(
        default="Your IP address is not authorized to access the admin panel.",
        help_text="Message to show when IP is blocked"
    )
    
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "IP Restriction Configuration"
        verbose_name_plural = "IP Restriction Configuration"
    
    def __str__(self):
        return f"IP Restriction Config ({self.get_enabled_display()})"
    
    def save(self, *args, **kwargs):
        # Ensure only one configuration exists
        if not self.pk and IPRestrictionConfig.objects.exists():
            # Update the existing instance instead of creating new one
            existing = IPRestrictionConfig.objects.first()
            existing.enabled = self.enabled
            existing.block_message = self.block_message
            return existing.save(*args, **kwargs)
        super().save(*args, **kwargs)


class AllowedIP(models.Model):
    """IP addresses that are allowed to access admin panel"""
    
    IP_TYPE_CHOICES = [
        ('SINGLE', 'Single IP'),
        ('CIDR', 'CIDR Range'),
        ('WILDCARD', 'Wildcard Pattern'),
    ]
    
    ip_type = models.CharField(max_length=10, choices=IP_TYPE_CHOICES, default='SINGLE')
    ip_address = models.CharField(
        max_length=100,
        unique=True,
        help_text="IP address, CIDR notation (192.168.1.0/24), or wildcard (192.168.*)"
    )
    description = models.CharField(max_length=200, blank=True, help_text="Optional description")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Allowed IP"
        verbose_name_plural = "Allowed IPs"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.ip_address} ({self.get_ip_type_display()})"
    
    def clean(self):
        """Validate the IP address based on type"""
        if self.ip_type == 'SINGLE':
            try:
                # Try IPv4
                validate_ipv4_address(self.ip_address)
            except ValidationError:
                try:
                    # Try IPv6
                    validate_ipv6_address(self.ip_address)
                except ValidationError:
                    raise ValidationError({
                        'ip_address': 'Enter a valid IPv4 or IPv6 address.'
                    })
        
        elif self.ip_type == 'CIDR':
            try:
                ipaddress.ip_network(self.ip_address, strict=False)
            except ValueError:
                raise ValidationError({
                    'ip_address': 'Enter a valid CIDR notation (e.g., 192.168.1.0/24).'
                })
        
        elif self.ip_type == 'WILDCARD':
            if '*' not in self.ip_address:
                raise ValidationError({
                    'ip_address': 'Wildcard pattern must contain * (e.g., 192.168.*).'
                })
            # Basic validation for wildcard pattern
            parts = self.ip_address.split('.')
            if len(parts) != 4:
                raise ValidationError({
                    'ip_address': 'Wildcard pattern must have 4 parts (e.g., 192.168.*.*).'
                })
    
    def matches_ip(self, test_ip):
        """Check if a given IP matches this allowed IP rule"""
        try:
            if self.ip_type == 'SINGLE':
                return test_ip == self.ip_address
            
            elif self.ip_type == 'CIDR':
                return ipaddress.ip_address(test_ip) in ipaddress.ip_network(self.ip_address, strict=False)
            
            elif self.ip_type == 'WILDCARD':
                # Convert wildcard to regex pattern
                pattern = self.ip_address.replace('.', '\\.').replace('*', '.*')
                import re
                return bool(re.match(f"^{pattern}$", test_ip))
            
        except (ValueError, ipaddress.AddressValueError):
            return False
        
        return False


class BlockedIPLog(models.Model):
    """Log of blocked IP attempts"""
    
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    path = models.CharField(max_length=500)
    method = models.CharField(max_length=10)
    timestamp = models.DateTimeField(auto_now_add=True)
    country = models.CharField(max_length=100, blank=True)
    reason = models.TextField(blank=True)
    
    class Meta:
        verbose_name = "Blocked IP Log"
        verbose_name_plural = "Blocked IP Logs"
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"Blocked {self.ip_address} at {self.timestamp}"