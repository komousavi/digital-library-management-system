from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=120, unique=True)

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
        
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.title

