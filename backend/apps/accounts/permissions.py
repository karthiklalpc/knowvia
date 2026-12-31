"""Custom DRF permissions protecting Knowvia admin-only API endpoints."""

from rest_framework.permissions import BasePermission, SAFE_METHODS
from apps.accounts.serializers import get_or_create_user_profile


class IsKnowviaAdmin(BasePermission):
    """Allows access only to Platform Admin, Institute Admin, or Django staff users."""

    def has_permission(self, request, view) -> bool:
        """Check that the caller is authenticated and holds an admin role."""
        if not request.user or not request.user.is_authenticated:
            return False
        return get_or_create_user_profile(request.user).is_admin_role()


class IsAdminOrReadOnly(BasePermission):
    """Allows everyone to read syllabus data, while restricting writes to admins."""

    def has_permission(self, request, view) -> bool:
        """Allow safe GET/HEAD/OPTIONS calls and require admin role for mutations."""
        if request.method in SAFE_METHODS:
            return True
        if not request.user or not request.user.is_authenticated:
            return False
        return get_or_create_user_profile(request.user).is_admin_role()


class IsTeacherOrAdmin(BasePermission):
    """Allows Teachers and Admins to access Teacher Module endpoints."""

    def has_permission(self, request, view) -> bool:
        """Check that the caller is authenticated as a Teacher or Admin."""
        if not request.user or not request.user.is_authenticated:
            return False
        profile = get_or_create_user_profile(request.user)
        return profile.is_teacher_role() or profile.is_admin_role()
