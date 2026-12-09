from django.urls import path
from .views import CategoryListView, HomeView, ResourceListView

urlpatterns = [
    path("home/", HomeView.as_view(), name="home"),
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("resources/", ResourceListView.as_view(), name="resource-list"),
]
