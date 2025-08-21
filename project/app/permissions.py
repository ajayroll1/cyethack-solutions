from rest_framework.permissions import BasePermission
from django.conf import settings


class HasAgentApiKey(BasePermission):
    """Allow requests only when X-API-KEY matches settings.AGENT_API_KEY.

    Intended for write endpoints used by the Windows agent. Read endpoints
    for the frontend can remain public (or use different auth as needed).
    """

    def has_permission(self, request, view):
        api_key = request.headers.get('X-API-KEY') or request.META.get('HTTP_X_API_KEY')
        if not api_key:
            return False
        return api_key == getattr(settings, 'AGENT_API_KEY', '')

