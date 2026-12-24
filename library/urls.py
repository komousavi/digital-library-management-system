from django.urls import path

from . import panel_views as panel
from .cover_views import PanelResourceCoverView, ResourceCoverView
from .file_views import (PanelResourceFileRetryView,
                         PanelResourceFileVersionsView, PanelResourceFileView,
                         PanelUploadRulesView)
from .views import (CategoryListView, HomeView, ResourceDetailView,
                    ResourceListView)

urlpatterns = [
    path("home/", HomeView.as_view(), name="home"),
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("resources/", ResourceListView.as_view(), name="resource-list"),
    path("resources/<int:pk>/", ResourceDetailView.as_view(),
         name="resource-detail"),
    path("resources/<int:pk>/cover/", ResourceCoverView.as_view(),
         name="resource-cover"),

    # Librarian panel
    path("panel/upload-rules/", PanelUploadRulesView.as_view(),
         name="panel-upload-rules"),
    path("panel/resources/<int:pk>/file/", PanelResourceFileView.as_view(),
         name="panel-resource-file"),
    path("panel/resources/<int:pk>/file/retry/",
         PanelResourceFileRetryView.as_view(),
         name="panel-resource-file-retry"),
    path("panel/resources/<int:pk>/file/versions/",
         PanelResourceFileVersionsView.as_view(),
         name="panel-resource-file-versions"),
    path("panel/resources/<int:pk>/cover/", PanelResourceCoverView.as_view(),
         name="panel-resource-cover"),
    path("panel/resources/", panel.PanelResourceListView.as_view(),
         name="panel-resource-list"),
    path("panel/resources/<int:pk>/", panel.PanelResourceDetailView.as_view(),
         name="panel-resource-detail"),
    path("panel/resources/<int:pk>/category/",
         panel.PanelResourceCategoryView.as_view(),
         name="panel-resource-category"),
    path("panel/resources/<int:pk>/preview/",
         panel.PanelResourcePreviewView.as_view(),
         name="panel-resource-preview"),
    path("panel/resources/<int:pk>/publish/",
         panel.PanelResourcePublishView.as_view(),
         name="panel-resource-publish"),
    path("panel/resources/<int:pk>/archive/",
         panel.PanelResourceArchiveView.as_view(),
         name="panel-resource-archive"),
    path("panel/categories/", panel.PanelCategoryListView.as_view(),
         name="panel-category-list"),
    path("panel/categories/<int:pk>/", panel.PanelCategoryDetailView.as_view(),
         name="panel-category-detail"),
]