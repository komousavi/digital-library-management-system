from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from . import services
from .models import ResearcherAccess, Subscription, SubscriptionPlan


@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ("name", "duration_days", "can_read", "can_download",
                    "covers_all_resources", "is_active")
    list_filter = ("is_active", "can_read", "can_download")
    filter_horizontal = ("resources",)


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "status", "start_date", "end_date",
                    "current_state")
    list_filter = ("status", "plan")
    search_fields = ("user__username",)
    actions = ["cancel_selected", "renew_selected"]

    @admin.display(description="Right now")
    def current_state(self, obj):
        return obj.effective_status()

    @admin.action(description="Cancel selected subscriptions (immediately)")
    def cancel_selected(self, request, queryset):
        for sub in queryset:
            services.cancel_subscription(sub)
        self.message_user(request, f"Cancelled {queryset.count()}.")

    @admin.action(description="Renew selected subscriptions")
    def renew_selected(self, request, queryset):
        done = 0
        for sub in queryset:
            try:
                services.renew_subscription(sub)
                done += 1
            except ValidationError as e:
                self.message_user(request, f"{sub}: {'; '.join(e.messages)}",
                                  level=messages.ERROR)
        self.message_user(request, f"Renewed {done}.")


@admin.register(ResearcherAccess)
class ResearcherAccessAdmin(admin.ModelAdmin):
    list_display = ("user", "status", "start_date", "end_date",
                    "granted_by", "current_state")
    list_filter = ("status",)
    search_fields = ("user__username",)
    readonly_fields = ("granted_by", "revoked_at")
    actions = ["revoke_selected", "extend_one_year"]

    @admin.display(description="Right now")
    def current_state(self, obj):
        return obj.effective_status()

    def save_model(self, request, obj, form, change):
        if not obj.granted_by_id:
            obj.granted_by = request.user   # who approved it
        super().save_model(request, obj, form, change)

    @admin.action(description="Revoke selected researcher access (immediately)")
    def revoke_selected(self, request, queryset):
        for access in queryset:
            services.revoke_researcher_access(access)
        self.message_user(request, f"Revoked {queryset.count()}.")

    @admin.action(description="Extend selected researcher access by 365 days")
    def extend_one_year(self, request, queryset):
        for access in queryset:
            try:
                services.renew_researcher_access(access, 365)
            except ValidationError as e:
                self.message_user(request, f"{access}: {'; '.join(e.messages)}",
                                  level=messages.ERROR)
