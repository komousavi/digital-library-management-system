from rest_framework import permissions
from django.contrib.auth import get_user_model

User = get_user_model()


class IsAdminUserRole(permissions.BasePermission):
    """
    دسترسی اختصاصی برای نقش مدیر کل سیستم (ADMIN) یا سوپریوزر جنگو.
    """
    def has_permission(self, request, view):
        return bool(
            request.user and 
            request.user.is_authenticated and 
            (request.user.role == User.Role.ADMIN or request.user.is_superuser)
        )


class IsLibrarianUserRole(permissions.BasePermission):
    """
    دسترسی اختصاصی برای نقش کتابدار (LIBRARIAN) و مدیران سیستم.
    """
    def has_permission(self, request, view):
        return bool(
            request.user and 
            request.user.is_authenticated and 
            (request.user.role in [User.Role.ADMIN, User.Role.LIBRARIAN] or request.user.is_superuser)
        )


class IsMemberUserRole(permissions.BasePermission):
    """
    دسترسی اختصاصی برای کاربران احراز هویت شده (MEMBER, LIBRARIAN, ADMIN).
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)


class IsOwnerOrAdmin(permissions.BasePermission):
    """
    دسترسی ویرایش فقط برای صاحب شیء (Owner) یا مدیر سیستم.
    """
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.role == User.Role.ADMIN or request.user.is_superuser:
            return True
        return obj == request.user or getattr(obj, 'user', None) == request.user

