
from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.signals import (m2m_changed, post_delete, post_save,
                                      pre_delete)
from django.dispatch import receiver

from .book_fields import CALENDARS, cover_storage, to_gregorian_year
from .file_rules import book_path, book_storage
from .search import normalize_text


hex_color_validator = RegexValidator(
    regex=r"^#[0-9A-Fa-f]{6}$",
    message="Color must be a HEX code like #B6C79E.",
)

DEFAULT_CATEGORY_COLOR = "#B6C79E"


class Category(models.Model):
    name = models.CharField(max_length=120, unique=True)
    color = models.CharField(
        max_length=7,
        default=DEFAULT_CATEGORY_COLOR,
        validators=[hex_color_validator],
        help_text="HEX color for the app, e.g. #B6C79E",
    )

    class Status(models.TextChoices):
        APPROVED = "approved", "تأییدشده"
        PENDING = "pending", "در انتظار تأیید"
        REJECTED = "rejected", "ردشده"

    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.APPROVED)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Contributor(models.Model):
    """Shared fields of authors and publishers (AP-01 to AP-03)."""

    class Status(models.TextChoices):
        APPROVED = "approved", "تأییدشده"
        PENDING = "pending", "در انتظار تأیید"
        REJECTED = "rejected", "ردشده"

    name = models.CharField(max_length=200)
    # Unique ignoring case, half-spaces and Arabic/Persian letters.
    name_norm = models.CharField(max_length=200, unique=True, editable=False)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.APPROVED)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=300, blank=True)

    class Meta:
        abstract = True
        ordering = ["name"]

    def save(self, *args, **kwargs):
        self.name_norm = normalize_text(self.name)[:200]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Author(Contributor):
    pass


class Publisher(Contributor):
    pass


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
        PUBLIC = "public", "عمومی"
        RESEARCHER = "researcher", "فقط پژوهشگران"

    class FileType(models.TextChoices):
        PDF = "pdf", "PDF"
        EPUB = "epub", "EPUB"

    class Calendar(models.TextChoices):
        GREGORIAN = CALENDARS[0], "میلادی"
        JALALI = CALENDARS[1], "شمسی"

    title = models.CharField(max_length=300)
    summary = models.TextField(max_length=1000, blank=True)
    isbn = models.CharField(max_length=13, blank=True)
    edition = models.CharField(max_length=100, blank=True)

    publication_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
    )

    publication_calendar = models.CharField(
        max_length=10,
        choices=Calendar.choices,
        blank=True,
    )

    publication_year_gregorian = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        editable=False,
        db_index=True,
    )

    cover = models.ImageField(
        upload_to="covers/",
        storage=cover_storage,
        blank=True,
    )

    # Filled from author_list; kept for display, search and sorting.
    authors = models.TextField(blank=True)
    author_list = models.ManyToManyField(
        Author, blank=True, related_name="resources")
    publisher = models.ForeignKey(
        Publisher, null=True, blank=True, on_delete=models.PROTECT,
        related_name="resources")

    categories = models.ManyToManyField(
        Category, blank=True, related_name="resources")

    language = models.CharField(max_length=10, blank=True)

    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    access_type = models.CharField(
        max_length=20,
        choices=AccessType.choices,
        blank=True,
        default="",
    )

    visibility = models.CharField(
        max_length=12,
        choices=Visibility.choices,
        default=Visibility.PUBLIC,
    )

    description = models.TextField(blank=True)

    keywords = models.CharField(
        max_length=500,
        blank=True,
        help_text=(
            "Comma separated, e.g. "
            "\u062a\u0627\u0631\u06cc\u062e, "
            "\u0627\u06cc\u0631\u0627\u0646, "
            "\u0642\u0627\u062c\u0627\u0631"
        ),
    )

    file_type = models.CharField(
        max_length=10,
        choices=FileType.choices,
        blank=True,
    )

    title_norm = models.TextField(
        blank=True,
        default="",
        editable=False,
    )

    authors_norm = models.TextField(
        blank=True,
        default="",
        editable=False,
    )

    keywords_norm = models.TextField(
        blank=True,
        default="",
        editable=False,
    )

    description_norm = models.TextField(
        blank=True,
        default="",
        editable=False,
    )

    is_featured = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    @property
    def category(self):
        """The first category (kept for clients that show only one)."""
        if self.pk is None:
            return None
        return next(iter(self.categories.all()), None)

    @property
    def category_id(self):
        first = self.category
        return first.pk if first else None

    def __str__(self):
        return self.title

    SEARCH_FIELDS = {
        "title_norm": "title",
        "authors_norm": "authors",
        "keywords_norm": "keywords",
        "description_norm": "description",
    }

    def refresh_search_fields(self):
        for norm, source in self.SEARCH_FIELDS.items():
            setattr(
                self,
                norm,
                normalize_text(getattr(self, source) or ""),
            )

    def save(self, *args, **kwargs):
        self.refresh_search_fields()

        self.publication_year_gregorian = to_gregorian_year(
            self.publication_year,
            self.publication_calendar,
        )

        update_fields = kwargs.get("update_fields")

        if update_fields is not None:
            update_fields = set(update_fields)

            if update_fields & {
                "publication_year",
                "publication_calendar",
            }:
                update_fields.add("publication_year_gregorian")

            if update_fields & set(self.SEARCH_FIELDS.values()):
                update_fields.update(self.SEARCH_FIELDS)

            kwargs["update_fields"] = update_fields

        super().save(*args, **kwargs)


class ResourceFile(models.Model):
    """One version of the file of a resource."""

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار پردازش"
        PROCESSING = "processing", "در حال پردازش"
        SUCCEEDED = "succeeded", "موفق"
        FAILED = "failed", "ناموفق"

    resource = models.ForeignKey(
        Resource, on_delete=models.CASCADE, related_name="files")
    version = models.PositiveIntegerField()
    file = models.FileField(upload_to=book_path, storage=book_storage)
    file_type = models.CharField(max_length=10, choices=Resource.FileType.choices)
    size = models.PositiveBigIntegerField()
    checksum = models.CharField(max_length=64, unique=True)
    original_name = models.CharField(max_length=255)
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.PENDING)
    error_message = models.CharField(max_length=255, blank=True)
    extracted_text = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name="+")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-version"]
        constraints = [models.UniqueConstraint(
            fields=["resource", "version"], name="unique_file_version")]

    def __str__(self):
        return f"{self.resource} v{self.version}"


# ------------------------------------------------------------------
# Keep Resource.authors equal to the names in Resource.author_list.
# ------------------------------------------------------------------

def sync_authors_text(resources):
    for resource in resources:
        resource.authors = "، ".join(
            Author.objects.filter(resources=resource)
            .order_by("name").values_list("name", flat=True))
        resource.save(update_fields=["authors"])


@receiver(m2m_changed, sender=Resource.author_list.through)
def authors_changed(sender, instance, action, reverse, pk_set, **kwargs):
    if reverse and action == "pre_clear":
        instance._linked = list(instance.resources.all())
    if action not in ("post_add", "post_remove", "post_clear"):
        return
    if not reverse:
        sync_authors_text([instance])
    elif action == "post_clear":
        sync_authors_text(instance._linked)
    else:
        sync_authors_text(Resource.objects.filter(pk__in=pk_set))


@receiver(post_save, sender=Author)
def author_renamed(sender, instance, created, **kwargs):
    if not created:
        sync_authors_text(instance.resources.all())


@receiver(pre_delete, sender=Author)
def remember_books(sender, instance, **kwargs):
    instance._linked = list(instance.resources.all())


@receiver(post_delete, sender=Author)
def author_deleted(sender, instance, **kwargs):
    sync_authors_text(instance._linked)


class ChangeRequest(models.Model):
    """A librarian's request to edit or delete an approved item (CR-02)."""

    class Type(models.TextChoices):
        EDIT = "edit", "ویرایش"
        DELETE = "delete", "حذف"

    class Target(models.TextChoices):
        CATEGORY = "category", "دسته‌بندی"
        AUTHOR = "author", "نویسنده"
        PUBLISHER = "publisher", "ناشر"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید"
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"

    type = models.CharField(max_length=6, choices=Type.choices)
    target = models.CharField(max_length=10, choices=Target.choices)
    target_id = models.PositiveBigIntegerField()
    # The name is kept so the history is readable after a change or delete.
    old_name = models.CharField(max_length=200)
    old_color = models.CharField(max_length=7, blank=True)
    new_name = models.CharField(max_length=200, blank=True)
    new_color = models.CharField(max_length=7, blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name="+")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+")
    rejection_reason = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [models.UniqueConstraint(
            fields=["target", "target_id"],
            condition=models.Q(status="pending"),
            name="one_pending_change_per_item")]

    def __str__(self):
        return f"{self.type} {self.target} {self.old_name}"
