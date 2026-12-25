"""Category APIs of the panel (CAT-03 to CAT-07)."""
from rest_framework import generics
from rest_framework.response import Response

from accounts.permissions import IsAdminUserRole, IsLibrarianUserRole

from .change_services import close_requests
from .category_services import review_category, submit_category
from .models import Category
from .panel_serializers import (CategoryRejectSerializer,
                                PanelCategorySerializer)
from .panel_services import categories_with_counts, delete_category
from .panel_views import PanelAPIMixin


class CategoryQueryMixin(PanelAPIMixin):
    serializer_class = PanelCategorySerializer

    def get_queryset(self):
        return categories_with_counts(self.request.user)


class AdminWriteMixin(CategoryQueryMixin):
    """Librarians may read; only an admin may create, edit or delete."""

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsLibrarianUserRole()]
        return [IsLibrarianUserRole(), IsAdminUserRole()]


class PanelCategoryListView(AdminWriteMixin, generics.ListCreateAPIView):
    """
    GET  /api/panel/categories/?status=pending - list with status.
    POST /api/panel/categories/ - admin creates {"name", "color"}.
    """
    pagination_class = None

    def get_queryset(self):
        queryset = super().get_queryset()
        status = self.request.query_params.get("status")
        return queryset.filter(status=status) if status else queryset

    def perform_create(self, serializer):
        serializer.instance = submit_category(
            self.request.user, serializer.validated_data, approved=True)


class PanelCategoryDetailView(AdminWriteMixin,
                              generics.RetrieveUpdateDestroyAPIView):
    """GET / PATCH / PUT / DELETE /api/panel/categories/<id>/"""

    def perform_destroy(self, instance):
        pk = instance.pk
        delete_category(instance)
        close_requests("category", pk, self.request.user)


class PanelCategoryRequestView(CategoryQueryMixin, generics.CreateAPIView):
    """POST /api/panel/category-requests/ - CAT-06: ask for a new one."""

    def perform_create(self, serializer):
        serializer.instance = submit_category(
            self.request.user, serializer.validated_data, approved=False)


class PanelCategoryApproveView(generics.GenericAPIView):
    """POST /api/panel/categories/<id>/approve/ (admin only)."""
    permission_classes = [IsLibrarianUserRole, IsAdminUserRole]
    queryset = Category.objects.all()
    approve = True

    def post(self, request, pk):
        reason = ""
        if not self.approve:
            body = CategoryRejectSerializer(data=request.data)
            body.is_valid(raise_exception=True)
            reason = body.validated_data["reason"]
        category = review_category(
            self.get_object(), request.user, self.approve, reason)
        return Response(PanelCategorySerializer(category).data)


class PanelCategoryRejectView(PanelCategoryApproveView):
    """POST /api/panel/categories/<id>/reject/ {"reason": "..."}"""
    approve = False
