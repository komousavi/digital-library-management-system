"""Sample data for DEVELOPMENT only.

    python manage.py seed_library                 books, categories, plans
    python manage.py seed_library --demo-users    + 4 demo accounts (password
                                                    Demo12345!) to try each
                                                    kind of user in the app
Running it twice is safe (nothing is duplicated)."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from access.models import ResearcherAccess, Subscription, SubscriptionPlan
from library.models import Author, Category, Resource
from library.search import normalize_text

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
