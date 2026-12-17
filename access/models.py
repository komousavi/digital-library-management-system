"""
Subscriptions and researcher access.

Important idea: these are NOT roles. A user stays MEMBER; having (or losing)
a subscription or researcher permission never changes the role.

Whether an entitlement counts is decided AT REQUEST TIME from its status and
dates (see access/services.py), so cancelling or an expiry date passing takes
effect on the very next request.
"""
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class SubscriptionPlan(models.Model):
    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    duration_days = models.PositiveIntegerField(
        validators=[MinValueValidator(1)])
    can_read = models.BooleanField(
        default=True, help_text="Allows online reading")
    can_download = models.BooleanField(
        default=False, help_text="Allows downloading the file")
    is_active = models.BooleanField(default=True)
    # A plan must say explicitly what it covers. It never covers every
    # resource by accident: either tick this box, or pick resources below.
    covers_all_resources = models.BooleanField(
        default=False,
        help_text="Tick to cover every subscription resource. "
                  "Otherwise only the resources chosen below are covered.")
    resources = models.ManyToManyField(
        "library.Resource", blank=True, related_name="subscription_plans")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def covers(self, resource):
        return self.covers_all_resources or \
            self.resources.filter(pk=resource.pk).exists()


class Subscription(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "در انتظار"
        ACTIVE = "ACTIVE", "فعال"
        EXPIRED = "EXPIRED", "منقضی‌شده"
        CANCELLED = "CANCELLED", "لغوشده"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="subscriptions")
    plan = models.ForeignKey(
        SubscriptionPlan, on_delete=models.PROTECT,
        related_name="subscriptions")
    start_date = models.DateTimeField(default=timezone.now)
    # Leave empty to get start_date + plan.duration_days
    end_date = models.DateTimeField(blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-end_date", "-id"]

    def __str__(self):
        return f"{self.user} - {self.plan} ({self.effective_status()})"

    # ---- state at a given moment -------------------------------------
    def effective_status(self, now=None):
        """pending / active / expired / cancelled, judged by status + dates."""
        now = now or timezone.now()
        if self.status == self.Status.ACTIVE:
            if now >= self.end_date:
                return "expired"
            if now < self.start_date:
                return "pending"
            return "active"
        return self.status.lower()

    def is_effective(self, now=None):
        return self.effective_status(now) == "active"

    # ---- validation (rule: no overlapping ACTIVE subscriptions) ---------
    def clean(self):
        if self.end_date is None and self.plan_id and self.start_date:
            self.end_date = self.start_date + timedelta(
                days=self.plan.duration_days)
        if self.end_date and self.start_date and \
                self.end_date <= self.start_date:
            raise ValidationError("end_date must be after start_date.")
        if self.status == self.Status.ACTIVE and self.user_id:
            overlap = Subscription.objects.filter(
                user_id=self.user_id, status=self.Status.ACTIVE,
                start_date__lt=self.end_date, end_date__gt=self.start_date,
            ).exclude(pk=self.pk)
            if overlap.exists():
                raise ValidationError(
                    "This user already has an active subscription in that "
                    "period. Renew or cancel it instead.")

    def save(self, *args, **kwargs):
        self.clean()   # the rules must hold for every save, not only the admin
        super().save(*args, **kwargs)


class ResearcherAccess(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "فعال"
        EXPIRED = "EXPIRED", "منقضی‌شده"
        REVOKED = "REVOKED", "لغوشده"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="researcher_accesses")
    start_date = models.DateTimeField(default=timezone.now)
    end_date = models.DateTimeField()
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.ACTIVE)
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+")
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-end_date", "-id"]
        verbose_name_plural = "researcher accesses"

    def __str__(self):
        return f"{self.user} researcher ({self.effective_status()})"

    def effective_status(self, now=None):
        now = now or timezone.now()
        if self.status == self.Status.ACTIVE:
            if now >= self.end_date:
                return "expired"
            if now < self.start_date:
                return "pending"
            return "active"
        return self.status.lower()

    def is_effective(self, now=None):
        return self.effective_status(now) == "active"

    def clean(self):
        if self.end_date and self.start_date and \
                self.end_date <= self.start_date:
            raise ValidationError("end_date must be after start_date.")
