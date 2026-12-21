from django.urls import path

from .views import (MyResearcherAccessView, MySubscriptionView,
                    SubscriptionPlanListView)

urlpatterns = [
    path("subscription-plans/", SubscriptionPlanListView.as_view(),
         name="subscription-plans"),
    path("subscriptions/me/", MySubscriptionView.as_view(),
         name="my-subscription"),
    path("researcher-access/me/", MyResearcherAccessView.as_view(),
         name="my-researcher-access"),
]
