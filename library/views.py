from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, Resource
from .serializers import CategorySerializer, ResourceCardSerializer

HOME_LIST_SIZE = 10


def visible_resources(user):
    """Published resources this user may see. Drafts/archived never appear."""
    allowed = [Resource.Access.PUBLIC]
    if user.is_authenticated:
        allowed.append(Resource.Access.REGISTERED)
    return Resource.objects.filter(
        status=Resource.Status.PUBLISHED,
        access_policy__in=allowed,
    ).select_related("category")


class HomeView(APIView):
    """GET /api/home/ - everything the home screen needs in one call."""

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
