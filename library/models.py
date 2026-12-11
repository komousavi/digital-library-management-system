from django.core.validators import RegexValidator
from django.db import models

hex_color_validator = RegexValidator(
    regex=r"^#[0-9A-Fa-f]{6}$",
    message="Color must be a HEX code like #B6C79E.",
)
DEFAULT_CATEGORY_COLOR = "#B6C79E"


class Category(models.Model):
    name = models.CharField(max_length=120, unique=True)
    color = models.CharField(
        max_length=7, default=DEFAULT_CATEGORY_COLOR,
        validators=[hex_color_validator],
        help_text="HEX color for the app, e.g. #B6C79E",
    )

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Resource(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        PUBLISHED = "published", "منتشرشده"
        ARCHIVED = "archived", "بایگانی‌شده"

    class Access(models.TextChoices):
        PUBLIC = "public", "عمومی"
        REGISTERED = "registered", "کاربران ثبت‌نام‌شده"
        SUBSCRIPTION = "subscription", "دارندگان اشتراک"
        RESTRICTED = "restricted", "محدود"

    title = models.CharField(max_length=300)
    authors = models.CharField(max_length=300, blank=True)
    category = models.ForeignKey(
        Category, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="resources",
    )
    language = models.CharField(max_length=10, blank=True)
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.DRAFT)
    access_policy = models.CharField(
        max_length=14, choices=Access.choices, default=Access.PUBLIC)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # newest first; id breaks ties so the order is always stable
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.title
