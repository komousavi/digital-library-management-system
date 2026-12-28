"""Sample data for DEVELOPMENT only.

    python manage.py seed_library                 books, categories, plans
    python manage.py seed_library --demo-users    + 4 demo accounts (password
                                                    Demo12345!) to try each
                                                    kind of user in the app
Running it twice is safe (nothing is duplicated)."""
import io
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from access.models import ResearcherAccess, Subscription, SubscriptionPlan
from library.book_fields import clean_isbn
from library.models import Author, Category, Publisher, Resource
from library.search import normalize_text

from . import sample_books

R = Resource
BOOKS = [
    # title, authors, category, featured, status, access, visibility, type, keywords, description
    ("بوف کور", "صادق هدایت", "ادبیات", True, "published", "public", "public", "pdf",
     "رمان، ادبیات معاصر", "رمانی کوتاه و تأثیرگذار در ادبیات فارسی."),
    ("تاریخ بیهقی", "ابوالفضل بیهقی", "تاریخ", True, "published", "registered", "public", "pdf",
     "تاریخ، غزنویان", "یکی از مهم‌ترین متون نثر تاریخی فارسی."),
    ("مهندسی نرم‌افزار", "سامرویل", "علوم کامپیوتر", False, "published", "subscription", "public", "epub",
     "نرم‌افزار، مهندسی", "مرجع درسی مهندسی نرم‌افزار."),
    ("پایگاه داده پیشرفته", "الماسری", "علوم کامپیوتر", True, "published", "subscription", "public", "pdf",
     "پایگاه داده، SQL", "مباحث پیشرفته طراحی پایگاه داده."),
    ("مقالات پژوهشی تاریخ شفاهی", "گروه پژوهش", "تاریخ", False, "published", "subscription", "researcher", "pdf",
     "تاریخ شفاهی، پژوهش", "مجموعه مقالات ویژه پژوهشگران."),
    ("کتاب در دست آماده‌سازی", "", "ادبیات", False, "draft", "public", "public", "",
     "", ""),
]
COLORS = {"ادبیات": "#B6C79E", "تاریخ": "#E8C4A0", "علوم کامپیوتر": "#9EC1D9"}


class Command(BaseCommand):
    help = "Create sample categories, books and subscription plans (development only)."

    def add_arguments(self, parser):
        parser.add_argument("--demo-users", action="store_true",
                            help="also create demo member/subscriber/researcher accounts")

    def handle(self, *args, **options):
        cats = {n: Category.objects.update_or_create(
                    name=n, defaults={"color": c})[0] for n, c in COLORS.items()}
        for (title, authors, cat, featured, status, access, vis, ftype,
             keywords, description) in BOOKS:
            resource, _ = Resource.objects.update_or_create(title=title, defaults=dict(
                is_featured=featured,
                language="fa", status=status, access_type=access,
                visibility=vis, file_type=ftype, keywords=keywords,
                description=description))
            resource.categories.set([cats[cat]])
            if authors:
                author, _ = Author.objects.get_or_create(
                    name_norm=normalize_text(authors),
                    defaults={"name": authors})
                resource.author_list.set([author])

        self._full_books()

        basic, _ = SubscriptionPlan.objects.update_or_create(
            name="پایه", defaults=dict(
                description="مطالعه آنلاین", duration_days=30, can_read=True,
                can_download=False, covers_all_resources=True, is_active=True))
        full, _ = SubscriptionPlan.objects.update_or_create(
            name="ویژه", defaults=dict(
                description="مطالعه و دانلود", duration_days=90, can_read=True,
                can_download=True, covers_all_resources=True, is_active=True))

        if options["demo_users"]:
            self._demo_users(basic, full)
        self.stdout.write(self.style.SUCCESS("Sample data created."))

    def _full_books(self):
        """Books with EVERY field filled (see sample_books.py)."""
        cats = {n: Category.objects.update_or_create(
                    name=n, defaults={"color": c})[0]
                for n, c in sample_books.CATEGORIES.items()}
        pubs = [Publisher.objects.get_or_create(
                    name_norm=normalize_text(n), defaults={"name": n})[0]
                for n in sample_books.PUBLISHERS]
        for i, (title, authors, categories, pub, (year, cal), edition, lang,
                ftype, access, vis, featured, summary, keywords,
                description) in enumerate(sample_books.BOOKS, start=1):
            resource, _ = Resource.objects.update_or_create(
                title=title, defaults=dict(
                    summary=summary, isbn=sample_isbn(i), edition=edition,
                    publication_year=year, publication_calendar=cal,
                    publisher=pubs[pub], language=lang, status="published",
                    access_type=access, visibility=vis, file_type=ftype,
                    is_featured=featured, keywords=keywords,
                    description=description))
            resource.categories.set([cats[c] for c in categories])
            resource.author_list.set([
                Author.objects.get_or_create(
                    name_norm=normalize_text(a), defaults={"name": a})[0]
                for a in authors])
            if not resource.cover:
                color = sample_books.CATEGORIES[categories[0]]
                resource.cover.save(f"sample-{i}.png",
                                    ContentFile(sample_cover(color)),
                                    save=True)

    def _demo_users(self, basic, full):
        User = get_user_model()
        now = timezone.now()

        def user(name):
            u, created = User.objects.get_or_create(username=name)
            if created:
                u.set_password("Demo12345!")
                u.save()
            return u

        user("demo_member")
        sub = user("demo_subscriber")
        res = user("demo_researcher")
        if not sub.subscriptions.exists():
            Subscription.objects.create(
                user=sub, plan=basic, status=Subscription.Status.ACTIVE)
        if not res.researcher_accesses.exists():
            ResearcherAccess.objects.create(
                user=res, end_date=now + timedelta(days=365))
        self.stdout.write("Demo users: demo_member, demo_subscriber "
                          "(basic plan: read only), demo_researcher - "
                          "password Demo12345!")


def sample_isbn(number):
    """A made-up ISBN-13 that only passes the checksum (NOT a real book's)."""
    body = f"97860099{number:04d}"
    check = (10 - sum(int(c) * (3 if i % 2 else 1)
                      for i, c in enumerate(body)) % 10) % 10
    return clean_isbn(body + str(check))


def sample_cover(hex_color, size=(300, 450)):
    """A plain placeholder cover (a vertical gradient of the category colour)."""
    from PIL import Image
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    image = Image.new("RGB", size)
    for y in range(size[1]):
        k = 0.55 + 0.45 * (1 - y / size[1])
        image.paste((int(r * k), int(g * k), int(b * k)), (0, y, size[0], y + 1))
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()
