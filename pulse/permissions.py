from rest_framework.permissions import BasePermission

from .models import UserProfile


class IsAdminUser(BasePermission):
    """
        - Custom permission: grants access only to users with role = ADMIN.
        - used in views.py for the AdminSummaryView
    """

    def has_permission(self, request, view):
        # Step 1: must be authenticated (has a valid JWT)
        if not request.user or not request.user.is_authenticated:
            return False

        # Step 2: their UserProfile role must be ADMIN
        try:
            return request.user.profile.role == UserProfile.Role.ADMIN
        except UserProfile.DoesNotExist:
            # Edge case: authenticated user has no profile (shouldn't happen normally)
            return False
