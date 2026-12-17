from django.urls import path

from .views import (CategoryListView, HomeView, ResourceDetailView,
                    ResourceListView)

urlpatterns = [
    path("home/", HomeView.as_view(), name="home"),
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("resources/", ResourceListView.as_view(), name="resource-list"),
    path("resources/<int:pk>/", ResourceDetailView.as_view(),
         name="resource-detail"),
]
