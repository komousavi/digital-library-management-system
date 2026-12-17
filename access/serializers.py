from rest_framework import serializers

from .models import ResearcherAccess, Subscription, SubscriptionPlan


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = ("id", "name", "description", "duration_days",
                  "can_read", "can_download", "covers_all_resources")


class SubscriptionSerializer(serializers.ModelSerializer):
    plan = SubscriptionPlanSerializer(read_only=True)
    effective_status = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = Subscription
        fields = ("id", "plan", "start_date", "end_date", "status",
                  "effective_status", "is_active")

    def get_effective_status(self, obj):
        return obj.effective_status()

    def get_is_active(self, obj):
        return obj.is_effective()


class ResearcherAccessSerializer(serializers.ModelSerializer):
    effective_status = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = ResearcherAccess
        fields = ("id", "start_date", "end_date", "status",
                  "effective_status", "is_active")

    def get_effective_status(self, obj):
        return obj.effective_status()

    def get_is_active(self, obj):
        return obj.is_effective()
