# adminpanel/services.py
from core.models.ip_models import IPRestrictionConfig, AllowedIP, BlockedIPLog
from ipware import get_client_ip
import logging

logger = logging.getLogger(__name__)


class IPRestrictionService:
    """Service to handle IP restriction logic"""
    
    @staticmethod
    def get_config():
        """Get or create the IP restriction configuration"""
        config, created = IPRestrictionConfig.objects.get_or_create(
            pk=1,
            defaults={
                'enabled': 'ENABLED',
                'block_message': 'Your IP address is not authorized to access the admin panel.'
            }
        )
        return config
    
    @staticmethod
    def is_ip_allowed(request):
        """Check if the client IP is allowed to access admin API"""
        config = IPRestrictionService.get_config()
        client_ip, is_routable = get_client_ip(request)
        
        if client_ip is None:
            logger.warning("Could not determine client IP address")
            return False, "Could not determine IP address"
        
        # Check global configuration
        if config.enabled == 'DISABLED':
            return True, "IP restrictions are disabled"
        
        if config.enabled == 'WHITELIST_ONLY':
            # Only allow IPs in the whitelist
            allowed_ips = AllowedIP.objects.filter(is_active=True)
            for allowed_ip in allowed_ips:
                if allowed_ip.matches_ip(client_ip):
                    return True, f"IP {client_ip} found in whitelist"
            
            # Log the blocked attempt
            IPRestrictionService.log_blocked_ip(request, client_ip, "Not in whitelist")
            return False, config.block_message
        
        # Default: ENABLED - Use allowed IPs list
        allowed_ips = AllowedIP.objects.filter(is_active=True)
        if not allowed_ips.exists():
            # If no IPs are configured and we're in enabled mode, block all
            IPRestrictionService.log_blocked_ip(request, client_ip, "No allowed IPs configured")
            return False, config.block_message
        
        for allowed_ip in allowed_ips:
            if allowed_ip.matches_ip(client_ip):
                return True, f"IP {client_ip} matches allowed pattern {allowed_ip.ip_address}"
        
        # IP not found in allowed list
        IPRestrictionService.log_blocked_ip(request, client_ip, "IP not in allowed list")
        return False, config.block_message
    
    @staticmethod
    def log_blocked_ip(request, ip_address, reason):
        """Log blocked IP attempts"""
        try:
            BlockedIPLog.objects.create(
                ip_address=ip_address,
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                path=request.path,
                method=request.method,
                reason=reason
            )
        except Exception as e:
            logger.error(f"Failed to log blocked IP: {e}")
    
    @staticmethod
    def get_allowed_ips():
        """Get all active allowed IPs"""
        return AllowedIP.objects.filter(is_active=True)
    
    @staticmethod
    def get_blocked_logs_count():
        """Get count of blocked attempts in last 24 hours"""
        from django.utils import timezone
        from datetime import timedelta
        
        yesterday = timezone.now() - timedelta(hours=24)
        return BlockedIPLog.objects.filter(timestamp__gte=yesterday).count()