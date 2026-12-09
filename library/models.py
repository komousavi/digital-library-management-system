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
