from django.urls import path

from . import panel_views as panel
from .category_views import (PanelCategoryApproveView, PanelCategoryDetailView,
                             PanelCategoryListView, PanelCategoryRejectView,
                             PanelCategoryRequestView)
from .change_views import ChangeRequestListView, ChangeReviewView
from .contributor_views import contributor_urls
from .cover_views import PanelResourceCoverView, ResourceCoverView
from .file_views import (PanelResourceFileRetryView,
                         PanelResourceFileVersionsView, PanelResourceFileView,
                         PanelUploadRulesView)
from .views import (CategoryListView, HomeView, LanguageListView,
                    ResourceDetailView, ResourceListView)

urlpatterns = [
    path("home/", HomeView.as_view(), name="home"),
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("languages/", LanguageListView.as_view(), name="language-list"),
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
    path("panel/category-requests/", PanelCategoryRequestView.as_view(),
         name="panel-category-request"),
    path("panel/categories/<int:pk>/approve/",
         PanelCategoryApproveView.as_view(), name="panel-category-approve"),
    path("panel/categories/<int:pk>/reject/",
         PanelCategoryRejectView.as_view(), name="panel-category-reject"),
    path("panel/categories/", PanelCategoryListView.as_view(),
         name="panel-category-list"),
    path("panel/categories/<int:pk>/", PanelCategoryDetailView.as_view(),
         name="panel-category-detail"),
]
urlpatterns += [path(route, view, name=name)
                for route, view, name in contributor_urls()]

urlpatterns += [
    path("panel/change-requests/", ChangeRequestListView.as_view(),
         name="panel-change-list"),
    path("panel/change-requests/<int:pk>/approve/",
         ChangeReviewView.as_view(), name="panel-change-approve"),
    path("panel/change-requests/<int:pk>/reject/",
         ChangeReviewView.as_view(approve=False), name="panel-change-reject"),
]
