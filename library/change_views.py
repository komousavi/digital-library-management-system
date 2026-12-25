"""Change request APIs (CR-04, CR-06)."""
from rest_framework import generics, serializers
from rest_framework.response import Response

from accounts.permissions import IsAdminUserRole, IsLibrarianUserRole

from .change_services import MODELS, review_change, submit_change
from .contributor_views import RejectSerializer
from .models import ChangeRequest, hex_color_validator


class ChangeRequestSerializer(serializers.ModelSerializer):
    """CR-08: old value, new value and the number of linked books."""
    linked_books = serializers.SerializerMethodField()

    class Meta:
        model = ChangeRequest
        fields = ("id", "type", "target", "target_id", "old_name",
                  "new_name", "old_color", "new_color", "linked_books",
                  "status", "rejection_reason", "requested_by",
                  "reviewed_by", "created_at", "reviewed_at")

    def get_linked_books(self, change):
        item = MODELS[change.target].objects.filter(pk=change.target_id).first()
        return item.resources.count() if item else 0


class ChangeSubmitSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=ChangeRequest.Type.choices)
    target = serializers.ChoiceField(choices=ChangeRequest.Target.choices)
    target_id = serializers.IntegerField(min_value=1)
    name = serializers.CharField(
        max_length=200, required=False, allow_blank=True)
    color = serializers.CharField(
        required=False, allow_blank=True,
        validators=[hex_color_validator])


class ChangeRequestListView(generics.ListAPIView):
    """
    GET  ?status=pending&target=author - admin: all, librarian: own.
    POST {"type": "edit", "target": "author", "target_id": 1, "name": "..."}
    """
    permission_classes = [IsLibrarianUserRole]
    serializer_class = ChangeRequestSerializer
    pagination_class = None

    def get_queryset(self):
        queryset = ChangeRequest.objects.all()
        if not self.request.user.is_admin():
            queryset = queryset.filter(requested_by=self.request.user)
        for name in ("status", "target", "type"):
            value = self.request.query_params.get(name)
            if value:
                queryset = queryset.filter(**{name: value})
        return queryset

    def post(self, request):
        body = ChangeSubmitSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        change = submit_change(request.user, body.validated_data)
        return Response(ChangeRequestSerializer(change).data, status=201)


class ChangeReviewView(generics.GenericAPIView):
    """POST .../approve/ or .../reject/ {"reason": "..."} (admin only)."""
    permission_classes = [IsLibrarianUserRole, IsAdminUserRole]
    queryset = ChangeRequest.objects.all()
    approve = True

    def post(self, request, pk):
        body = RejectSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        change = review_change(
            self.get_object(), request.user, self.approve,
            body.validated_data["reason"])
        return Response(ChangeRequestSerializer(change).data)
