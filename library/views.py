from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, Resource
from .serializers import CategorySerializer, ResourceCardSerializer

HOME_LIST_SIZE = 10


def visible_resources(user):
    """Published resources this user may see. Drafts/archived never appear."""
    allowed = [Resource.AccessType.PUBLIC]

    if user.is_authenticated:
        allowed.append(Resource.AccessType.REGISTERED)

    return Resource.objects.filter(
        status=Resource.Status.PUBLISHED,
        access_type__in=allowed,
    ).select_related("category")


class HomeView(APIView):
    """GET /api/home/ - everything the home screen needs in one call.

    Open to guests: they only get public resources (see visible_resources).
    """
    permission_classes = [AllowAny]

    def get(self, request):
        resources = visible_resources(request.user)
        return Response({
            "categories": CategorySerializer(
                Category.objects.all(), many=True).data,
            "featured": ResourceCardSerializer(
                resources.filter(is_featured=True)[:HOME_LIST_SIZE],
                many=True).data,
            "latest": ResourceCardSerializer(
                resources[:HOME_LIST_SIZE], many=True).data,
        })


class CategoryListView(generics.ListAPIView):
    """GET /api/categories/ - all categories (a short list, so no paging)."""
    permission_classes = [AllowAny]
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    pagination_class = None


class ResourcePagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 50


class ResourceListView(generics.ListAPIView):
    """
    GET /api/resources/                -> page 1 of the visible resources
    GET /api/resources/?page=2         -> another page
    GET /api/resources/?category=3     -> only resources in category 3
    """
    permission_classes = [AllowAny]
    serializer_class = ResourceCardSerializer
    pagination_class = ResourcePagination

    def get_queryset(self):
        queryset = visible_resources(self.request.user)
        category = self.request.query_params.get("category")
        if category is not None:
            if not category.isdigit():
                raise ValidationError(
                    {"category": "Category must be a number."})
            queryset = queryset.filter(category_id=int(category))
        return queryset
