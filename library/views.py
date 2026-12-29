from rest_framework import generics
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .query import build_resource_queryset
from .serializers import (CategorySerializer, ResourceCardSerializer,
                          ResourceDetailSerializer)
from .services.access_control import visible_categories, visible_resources

HOME_LIST_SIZE = 10


class HomeView(APIView):
    """GET /api/home/ - everything the home screen needs in one call.
    Open to guests. What each user sees comes from access_control."""
    permission_classes = [AllowAny]

    def get(self, request):
        resources = visible_resources(request.user)
        return Response({
            "categories": CategorySerializer(
                visible_categories(request.user), many=True).data,
            "featured": ResourceCardSerializer(
                resources.filter(is_featured=True)[:HOME_LIST_SIZE],
                many=True).data,
            "latest": ResourceCardSerializer(
                resources[:HOME_LIST_SIZE], many=True).data,
        })


class CategoryListView(generics.ListAPIView):
    """GET /api/categories/ - categories (a short list, so no paging)."""
    permission_classes = [AllowAny]
    serializer_class = CategorySerializer
    pagination_class = None

    def get_queryset(self):
        return visible_categories(self.request.user)


class ResourcePagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 50


class ResourceListView(generics.ListAPIView):
    """
    GET /api/resources/  - visible resources, 20 per page. Optional:
      ?search=word          basic search in the title
      ?title= ?author= ?publisher= ?keywords= ?description=    advanced text search
      ?category=1,2  ?language=fa,en  ?file_type=pdf  ?access_type=public
      ?ordering=newest|oldest|title|-title|year|-year|relevance
      ?year_from= ?year_to= (with ?calendar=gregorian|jalali)
      ?page=2  ?page_size=10
    Different parameters are combined with AND; several values inside one
    parameter (1,2) are combined with OR.
    """
    permission_classes = [AllowAny]
    serializer_class = ResourceCardSerializer
    pagination_class = ResourcePagination

    def get_queryset(self):
        return build_resource_queryset(
            visible_resources(self.request.user), self.request.query_params)


class ResourceDetailView(generics.RetrieveAPIView):
    """GET /api/resources/<id>/ - one book. A book the user may not see gives
    the same 404 as a book that does not exist (its existence is not
    revealed)."""
    permission_classes = [AllowAny]
    serializer_class = ResourceDetailSerializer

    def get_queryset(self):
        return visible_resources(self.request.user)


class LanguageListView(APIView):
    """GET /api/languages/ - the languages used by the books this user can
    see, e.g. ["ar", "en", "fa"]. Built from the database, so a new language
    appears by itself. Lower case (the same form ?language= expects),
    no empty values, no duplicates, alphabetical. Open to guests. Languages
    of hidden books (drafts, research-only) are not revealed."""
    permission_classes = [AllowAny]

    def get(self, request):
        values = visible_resources(request.user).exclude(
            language="").values_list("language", flat=True).distinct()
        return Response(sorted({v.strip().lower() for v in values
                                if v and v.strip()}))
