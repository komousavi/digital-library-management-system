"""Author and publisher APIs of the panel (AP-05 to AP-07)."""
from django.db.models import Count, Q
from rest_framework import generics, serializers
from rest_framework.response import Response

from accounts.permissions import IsAdminUserRole, IsLibrarianUserRole

from .change_services import delete_item, rename_item, with_pending_change
from .contributor_services import review_contributor, submit_contributor
from .models import Author, Publisher
from .search import normalize_text


class ContributorSerializer(serializers.Serializer):
    """Used for both authors and publishers."""
    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(max_length=200)
    status = serializers.CharField(read_only=True)
    rejection_reason = serializers.CharField(read_only=True)
    resource_count = serializers.SerializerMethodField()
    pending_change = serializers.SerializerMethodField()

    def get_pending_change(self, item):
        return getattr(item, "pending_change", None)

    def get_resource_count(self, item):
        count = getattr(item, "resource_count", None)
        return item.resources.count() if count is None else count


class RejectSerializer(serializers.Serializer):
    reason = serializers.CharField(
        max_length=300, required=False, allow_blank=True, default="")


class ContributorListView(generics.ListAPIView):
    """
    GET ?status=pending&search=name. An admin sees everything; a
    librarian sees approved items and his or her own requests.
    """
    permission_classes = [IsLibrarianUserRole]
    serializer_class = ContributorSerializer
    pagination_class = None
    model = None

    def get_queryset(self):
        user, params = self.request.user, self.request.query_params
        queryset = with_pending_change(
            self.model.objects.annotate(resource_count=Count("resources")),
            self.model._meta.model_name).order_by("name")
        if not user.is_admin():
            queryset = queryset.filter(
                Q(status=self.model.Status.APPROVED) | Q(requested_by=user))
        if params.get("status"):
            queryset = queryset.filter(status=params["status"])
        for word in normalize_text(params.get("search", "")).split():
            queryset = queryset.filter(name_norm__contains=word)
        return queryset


class ContributorRequestView(generics.GenericAPIView):
    """POST {"name": "..."}"""
    permission_classes = [IsLibrarianUserRole]
    serializer_class = ContributorSerializer
    model = None

    def post(self, request):
        body = self.get_serializer(data=request.data)
        body.is_valid(raise_exception=True)
        item = submit_contributor(
            self.model, request.user, body.validated_data["name"])
        return Response(self.get_serializer(item).data, status=201)


class ContributorReviewView(generics.GenericAPIView):
    """POST .../approve/ or .../reject/ {"reason": "..."} (admin only)."""
    permission_classes = [IsLibrarianUserRole, IsAdminUserRole]
    model = None
    approve = True

    def get_queryset(self):
        return self.model.objects.all()

    def post(self, request, pk):
        body = RejectSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        item = review_contributor(
            self.get_object(), request.user, self.approve,
            body.validated_data["reason"])
        return Response(ContributorSerializer(item).data)


class ContributorDetailView(generics.GenericAPIView):
    """
    GET: librarian or admin. PATCH {"name"} and DELETE: admin only
    (CR-03); librarians send a change request instead.
    """
    serializer_class = ContributorSerializer
    model = None

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsLibrarianUserRole()]
        return [IsLibrarianUserRole(), IsAdminUserRole()]

    permission_classes = [IsLibrarianUserRole]

    def get_queryset(self):
        queryset = with_pending_change(
            self.model.objects.all(), self.model._meta.model_name)
        user = self.request.user
        if not user.is_admin():
            queryset = queryset.filter(
                Q(status=self.model.Status.APPROVED) | Q(requested_by=user))
        return queryset

    def get(self, request, pk):
        return Response(self.get_serializer(self.get_object()).data)

    def patch(self, request, pk):
        body = self.get_serializer(data=request.data)
        body.is_valid(raise_exception=True)
        item = rename_item(
            self.model._meta.model_name, self.get_object(),
            body.validated_data["name"])
        return Response(self.get_serializer(item).data)

    def delete(self, request, pk):
        delete_item(
            self.model._meta.model_name, self.get_object(), request.user)
        return Response(status=204)


def contributor_urls():
    """(path, view, name) for both kinds."""
    for kind, model in (("author", Author), ("publisher", Publisher)):
        yield (f"panel/{kind}s/",
               ContributorListView.as_view(model=model),
               f"panel-{kind}-list")
        yield (f"panel/{kind}s/<int:pk>/",
               ContributorDetailView.as_view(model=model),
               f"panel-{kind}-detail")
        yield (f"panel/{kind}-requests/",
               ContributorRequestView.as_view(model=model),
               f"panel-{kind}-request")
        for action in ("approve", "reject"):
            yield (f"panel/{kind}s/<int:pk>/{action}/",
                   ContributorReviewView.as_view(
                       model=model, approve=action == "approve"),
                   f"panel-{kind}-{action}")
