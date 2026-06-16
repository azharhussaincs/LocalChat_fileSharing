import ipaddress
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from .config import settings

class LANIsolationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        client_host = request.client.host
        if not self.is_lan_ip(client_host):
            raise HTTPException(status_code=403, detail="Access denied: External traffic blocked.")
        
        response = await call_next(request)
        
        # Security Headers
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self';"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    def is_lan_ip(self, ip_str: str) -> bool:
        try:
            ip = ipaddress.ip_address(ip_str)
            if ip.is_loopback:
                return True
            for network in settings.ALLOWED_NETWORKS:
                if ip in ipaddress.ip_network(network):
                    return True
            return False
        except ValueError:
            return False
