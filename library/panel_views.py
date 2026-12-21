"""Librarian panel APIs. Every URL starts with /api/panel/."""
from rest_framework import generics

from accounts.permissions import IsLibrarianUserRole

from .panel_serializers import PanelResourceListSerializer
from .panel_services import build_panel_queryset, manageable_resources
from .views import ResourcePagination


class PanelAPIMixin:
    """LB-03: every panel view must inherit this mixin, so none of them can
    forget the role check. Only librarians and admins get through: guests
    receive 401 and ordinary members receive 403."""
    permission_classes = [IsLibrarianUserRole]


class PanelResourceListView(PanelAPIMixin, generics.ListAPIView):
    """
    GET /api/panel/resources/ - every manageable resource, 20 per page.
    Optional parameters:
      ?search=words           in the title, authors or keywords
      ?status=draft,archived  ?file_type=pdf  ?file_status=no_file
      ?access_type=public     ?visibility=researcher
      ?category=1,2  ?language=fa  ?is_featured=true
      ?ordering=newest|oldest|title|-title
      ?page=2  ?page_size=10
    Different parameters are combined with AND; several values inside one
    parameter (draft,archived) are combined with OR.
    """
    serializer_class = PanelResourceListSerializer
    pagination_class = ResourcePagination

    def get_queryset(self):
        return build_panel_queryset(
            manageable_resources(self.request.user),
            self.request.query_params)