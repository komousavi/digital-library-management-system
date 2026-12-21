from django.urls import path

from .panel_views import PanelResourceListView
from .views import (CategoryListView, HomeView, ResourceDetailView,
                    ResourceListView)

urlpatterns = [
    path("home/", HomeView.as_view(), name="home"),
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("resources/", ResourceListView.as_view(), name="resource-list"),
    path("resources/<int:pk>/", ResourceDetailView.as_view(),
         name="resource-detail"),
    path("panel/resources/", PanelResourceListView.as_view(),
         name="panel-resource-list"),
]