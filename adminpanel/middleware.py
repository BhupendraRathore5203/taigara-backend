# adminpanel/middleware.py
from django.http import JsonResponse
from .services import IPRestrictionService
import logging
from ipware import get_client_ip

logger = logging.getLogger(__name__)


class AdminAPIIPRestrictMiddleware:
    """
    Middleware to restrict admin API access based on database configuration
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.admin_api_paths = [
            '/adminapi/',
        ]
        
        # Exclude IP check endpoint from restrictions
        self.excluded_paths = [
            '/adminapi/auth/ip-check',
        ]

    def __call__(self, request):
        # Check if this is an admin API request and not excluded
        if (self._is_admin_api_request(request) and 
            not self._is_excluded_path(request)):
            
            # Check IP restriction using database configuration
            is_allowed, message = IPRestrictionService.is_ip_allowed(request)
            
            if not is_allowed:
                client_ip, is_routable = get_client_ip(request)
                logger.warning(
                    f"Admin API access denied for IP: {client_ip} | "
                    f"Path: {request.path} | Method: {request.method} | Reason: {message}"
                )
                
                return JsonResponse(
                    {
                        "error": "IP_NOT_ALLOWED",
                        "message": message,
                        "client_ip": client_ip,
                        "status": 403
                    },
                    status=403
                )

        return self.get_response(request)

    def _is_admin_api_request(self, request):
        """Check if the request is for the admin API"""
        path = request.path
        return any(path.startswith(api_path) for api_path in self.admin_api_paths)

    def _is_excluded_path(self, request):
        """Check if the request path is excluded from IP restrictions"""
        path = request.path
        return any(path == excluded_path for excluded_path in self.excluded_paths)