from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import SubscriptionPlan
from .serializers import (ResearcherAccessSerializer, SubscriptionPlanSerializer,
                          SubscriptionSerializer)
from .services import active_subscriptions, has_researcher_access, is_real_user


class SubscriptionPlanListView(generics.ListAPIView):
    """GET /api/subscription-plans/ - active plans and their features.
    Open to everyone (guests can look before they sign up)."""
    permission_classes = [AllowAny]
    queryset = SubscriptionPlan.objects.filter(is_active=True)
    serializer_class = SubscriptionPlanSerializer
    pagination_class = None


class MySubscriptionView(APIView):
    """GET /api/subscriptions/me/ - the user's current subscription status.
    `subscription` is the active one, or else the most recent one."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        current = active_subscriptions(request.user).order_by("-end_date").first()
        latest = current or request.user.subscriptions.select_related(
            "plan").order_by("-end_date", "-id").first()
        return Response({
            "is_active": current is not None,
            "subscription": SubscriptionSerializer(latest).data if latest else None,
        })


class MyResearcherAccessView(APIView):
    """GET /api/researcher-access/me/ - the user's researcher-access status."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        current = None
        if is_real_user(user):
            accesses = user.researcher_accesses.order_by("-end_date", "-id")
            current = next((a for a in accesses if a.is_effective()), None)
            latest = current or accesses.first()
        else:
            latest = None
        return Response({
            "is_active": has_researcher_access(user),
            "access": ResearcherAccessSerializer(latest).data if latest else None,
        })
