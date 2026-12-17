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

    class AccessType(models.TextChoices):
        PUBLIC = "public", "عمومی"
        SUBSCRIPTION = "subscription", "اشتراکی"
        REGISTERED = "registered", "کاربران ثبت‌نام‌شده"
        RESTRICTED = "restricted", "محدود"

    class Visibility(models.TextChoices):
        # WHO may see the book at all (separate from access_type = who may
        # read/download the file, and from status = published or not).
        PUBLIC = "public", "عمومی"
        RESEARCHER = "researcher", "فقط پژوهشگران"

    class FileType(models.TextChoices):
        PDF = "pdf", "PDF"
        EPUB = "epub", "EPUB"

    title = models.CharField(max_length=300)
    authors = models.CharField(max_length=300, blank=True)
    category = models.ForeignKey(
        Category, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="resources",
    )
    language = models.CharField(max_length=10, blank=True)
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.DRAFT)
    
    # added field (access_type)
    access_type = models.CharField(
        max_length=20, choices=AccessType.choices, default=AccessType.PUBLIC)
        
    visibility = models.CharField(
        max_length=12, choices=Visibility.choices, default=Visibility.PUBLIC)
    description = models.TextField(blank=True)
    keywords = models.CharField(
        max_length=500, blank=True,
        help_text="Comma separated, e.g. تاریخ, ایران, قاجار")
    file_type = models.CharField(
        max_length=10, choices=FileType.choices, blank=True)

    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.title

