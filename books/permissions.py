from rest_framework.permissions import BasePermission, SAFE_METHODS




class IsAdminOrReadOnly(BasePermission):
    """
    Safe methods (GET, HEAD, OPTIONS) - available for everyone.
    Not safe methods (POST, PUT, PATCH, DELETE) - only for admins.
    """
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return request.user and request.user.is_staff
