"""Librarian panel APIs. Every URL starts with /api/panel/."""
from rest_framework import generics

from accounts.permissions import IsLibrarianUserRole

from .panel_serializers import PanelResourceListSerializer
from .panel_services import manageable_resources
from .views import ResourcePagination


class PanelAPIMixin:
    """LB-03: every panel view must inherit this mixin, so none of them can
    forget the role check. Only librarians and admins get through: guests
    receive 401 and ordinary members receive 403."""
    permission_classes = [IsLibrarianUserRole]


class PanelResourceListView(PanelAPIMixin, generics.ListAPIView):
    """GET /api/panel/resources/ - all manageable resources, 20 per page."""
    serializer_class = PanelResourceListSerializer
    pagination_class = ResourcePagination

    def get_queryset(self):
        return manageable_resources(self.request.user)