from rest_framework.permissions import BasePermission

from .models import Company


class HasCompany(BasePermission):
    """The user must have a Company profile (avoids a 500 on orphaned users)."""

    message = "No company profile is linked to this account."

    def has_permission(self, request, view):
        return getattr(request.user, "company", None) is not None


class IsAdminUser(BasePermission):
    """Platform admin, decided by Company.role only (not is_staff/is_superuser)."""

    message = "Platform admin access is required."

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        company = getattr(request.user, "company", None)
        return company is not None and company.role == Company.Role.ADMIN
