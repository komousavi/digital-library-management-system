"""Librarian panel tests. Step 1 (LB-01, LB-02): role, permission, sign-in."""
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from rest_framework.test import APITestCase

from accounts.permissions import IsAdminUserRole, IsLibrarianUserRole
from library import urls as library_urls
from library.models import Author, Category, Resource
from library.testing import make, titles

User = get_user_model()
Role = User.Role

LOGIN_URL = "/api/auth/login/"
PROFILE_URL = "/api/auth/profile/"
REGISTER_URL = "/api/auth/register/"
PASSWORD = "Pass12345!"
PANEL_LIST_URL = "/api/panel/resources/"


def make_account(username, role=Role.MEMBER, **extra):
    return User.objects.create_user(
        username, f"{username}@example.com", PASSWORD, role=role, **extra)


def login(client, username, password=PASSWORD):
    return client.post(
        LOGIN_URL, {"username": username, "password": password},
        format="json")


def detail_url(resource):
    return f"{PANEL_LIST_URL}{resource.pk}/"


def category_url(resource):
    return f"{PANEL_LIST_URL}{resource.pk}/category/"


class LibrarianRoleTests(TestCase):
    """LB-01: who counts as a librarian, and what the permission allows."""

    def setUp(self):
        self.member = make_account("member")
        self.librarian = make_account("lib", Role.LIBRARIAN)
        self.admin = make_account("boss", Role.ADMIN)
        self.superuser = User.objects.create_superuser(
            "root", "root@example.com", PASSWORD)

    @staticmethod
    def _request(user):
        return SimpleNamespace(user=user)

    def test_is_librarian_helper(self):
        self.assertFalse(self.member.is_librarian())
        self.assertTrue(self.librarian.is_librarian())
        self.assertTrue(self.admin.is_librarian())
        self.assertTrue(self.superuser.is_librarian())

    def test_librarian_permission_matrix(self):
        perm = IsLibrarianUserRole()
        allowed = {
            "anonymous": (AnonymousUser(), False),
            "member": (self.member, False),
            "librarian": (self.librarian, True),
            "admin": (self.admin, True),
            "superuser": (self.superuser, True),
        }
        for name, (user, expected) in allowed.items():
            with self.subTest(user=name):
                self.assertEqual(
                    perm.has_permission(self._request(user), None), expected)

    def test_librarian_is_not_an_admin(self):
        perm = IsAdminUserRole()
        self.assertFalse(
            perm.has_permission(self._request(self.librarian), None))


class LibrarianAuthTests(APITestCase):
    """LB-02: a librarian account can sign in, and only while it is active."""

    def setUp(self):
        self.librarian = make_account("lib", Role.LIBRARIAN)

    def test_librarian_can_log_in(self):
        res = login(self.client, "lib")
        self.assertEqual(res.status_code, 200)
        self.assertIn("access", res.json())
        self.assertIn("refresh", res.json())

    def test_wrong_password_is_rejected(self):
        res = login(self.client, "lib", "wrong-password")
        self.assertEqual(res.status_code, 401)

    def test_profile_shows_librarian_role(self):
        token = login(self.client, "lib").json()["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        res = self.client.get(PROFILE_URL)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["role"], "LIBRARIAN")

    def test_inactive_librarian_cannot_log_in(self):
        make_account("sleepy", Role.LIBRARIAN, is_active=False)
        res = login(self.client, "sleepy")
        self.assertEqual(res.status_code, 401)

    def test_deactivated_librarian_token_stops_working(self):
        token = login(self.client, "lib").json()["access"]
        self.librarian.is_active = False
        self.librarian.save()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        res = self.client.get(PROFILE_URL)
        self.assertEqual(res.status_code, 401)

    def test_nobody_can_register_as_librarian(self):
        res = self.client.post(REGISTER_URL, {
            "username": "sneaky", "email": "s@example.com",
            "password": PASSWORD, "password_confirm": PASSWORD,
            "role": "LIBRARIAN",
        }, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(User.objects.get(username="sneaky").role, Role.MEMBER)

    def test_librarian_cannot_promote_self_through_profile(self):
        token = login(self.client, "lib").json()["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.client.patch(PROFILE_URL, {"role": "ADMIN"}, format="json")
        self.librarian.refresh_from_db()
        self.assertEqual(self.librarian.role, Role.LIBRARIAN)


class PanelPermissionTests(APITestCase):
    """Step 2 (LB-03): only librarians and admins can use the panel APIs."""

    def setUp(self):
        self.member = make_account("member")
        self.librarian = make_account("lib", Role.LIBRARIAN)
        self.admin = make_account("boss", Role.ADMIN)

    def test_guest_gets_401(self):
        self.assertEqual(self.client.get(PANEL_LIST_URL).status_code, 401)

    def test_member_gets_403(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.get(PANEL_LIST_URL).status_code, 403)

    def test_librarian_gets_200(self):
        self.client.force_authenticate(self.librarian)
        self.assertEqual(self.client.get(PANEL_LIST_URL).status_code, 200)

    def test_admin_gets_200(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get(PANEL_LIST_URL).status_code, 200)

    def test_every_panel_url_requires_the_librarian_permission(self):
        # Guards future panel APIs too: a new view that forgets the
        # PanelAPIMixin makes this test fail.
        panel_urls = [p for p in library_urls.urlpatterns
                      if str(p.pattern).startswith("panel/")]
        self.assertTrue(panel_urls)
        for pattern in panel_urls:
            with self.subTest(url=str(pattern.pattern)):
                view_class = pattern.callback.cls
                self.assertIn(IsLibrarianUserRole, view_class.permission_classes)

    def test_role_change_applies_to_an_existing_token(self):
        token = login(self.client, "lib").json()["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(self.client.get(PANEL_LIST_URL).status_code, 200)
        self.librarian.role = Role.MEMBER
        self.librarian.save()
        self.assertEqual(self.client.get(PANEL_LIST_URL).status_code, 403)


class PanelScopeTests(APITestCase):
    """Step 2 (LB-04): a librarian manages every resource, in any state."""

    def setUp(self):
        self.client.force_authenticate(make_account("lib", Role.LIBRARIAN))

    def _titles(self):
        res = self.client.get(PANEL_LIST_URL)
        self.assertEqual(res.status_code, 200)
        return set(titles(res.json()["results"]))

    def test_all_statuses_are_listed(self):
        make("draft one", status=Resource.Status.DRAFT)
        make("published one")
        make("archived one", status=Resource.Status.ARCHIVED)
        self.assertEqual(
            self._titles(), {"draft one", "published one", "archived one"})

    def test_hidden_from_readers_but_listed_for_librarians(self):
        make("research", visibility=Resource.Visibility.RESEARCHER)
        make("paid", access_type=Resource.AccessType.SUBSCRIPTION)
        make("restricted", access_type=Resource.AccessType.RESTRICTED)
        self.assertEqual(self._titles(), {"research", "paid", "restricted"})

    def test_row_shows_status_and_visibility(self):
        make("draft one", status=Resource.Status.DRAFT)
        row = self.client.get(PANEL_LIST_URL).json()["results"][0]
        self.assertEqual(row["status"], "draft")
        self.assertEqual(row["visibility"], "public")

    def test_readers_still_do_not_see_drafts(self):
        make("draft one", status=Resource.Status.DRAFT)
        self.client.force_authenticate(None)
        res = self.client.get("/api/resources/")
        self.assertEqual(res.json()["results"], [])


class PanelListSearchTests(APITestCase):
    """Step 3 (LB-12): searching the panel list."""

    def setUp(self):
        self.client.force_authenticate(make_account("lib", Role.LIBRARIAN))

    def _titles(self, **params):
        res = self.client.get(PANEL_LIST_URL, params)
        self.assertEqual(res.status_code, 200)
        return titles(res.json()["results"])

    def test_search_in_title(self):
        make("Clean Code")
        make("Refactoring")
        self.assertEqual(self._titles(search="clean"), ["Clean Code"])

    def test_search_in_authors(self):
        make("Clean Code", authors="Robert Martin")
        make("Refactoring", authors="Martin Fowler")
        make("Other", authors="Someone")
        self.assertEqual(
            set(self._titles(search="martin")), {"Clean Code", "Refactoring"})

    def test_search_in_keywords(self):
        make("A book", keywords="history, iran")
        make("Another", keywords="math")
        self.assertEqual(self._titles(search="iran"), ["A book"])

    def test_every_word_must_match_in_any_field(self):
        make("Clean Code", authors="Robert Martin")
        make("Clean Water", authors="Someone")
        self.assertEqual(self._titles(search="clean martin"), ["Clean Code"])

    def test_search_ignores_letter_case(self):
        make("Clean Code")
        self.assertEqual(self._titles(search="CLEAN code"), ["Clean Code"])

    def test_arabic_letters_find_persian_letters(self):
        make("مهندسی نرم‌افزار")
        self.assertEqual(self._titles(search="مهندسي"), ["مهندسی نرم‌افزار"])

    def test_persian_letters_find_arabic_letters(self):
        make("كتاب مرجع")
        self.assertEqual(self._titles(search="کتاب"), ["كتاب مرجع"])

    def test_half_space_and_space_are_the_same(self):
        make("مهندسی نرم‌افزار")
        self.assertEqual(
            self._titles(search="نرم افزار"), ["مهندسی نرم‌افزار"])
        self.assertEqual(
            self._titles(search="نرم‌افزار"), ["مهندسی نرم‌افزار"])

    def test_half_space_in_query_finds_a_normal_space_in_title(self):
        make("مهندسی نرم افزار")
        self.assertEqual(
            self._titles(search="نرم\u200cافزار"), ["مهندسی نرم افزار"])

    def test_special_characters_are_taken_literally(self):
        make("Clean Code")
        self.assertEqual(self._titles(search="%"), [])
        self.assertEqual(self._titles(search="_"), [])

    def test_search_finds_drafts_and_archived_too(self):
        make("Secret draft", status=Resource.Status.DRAFT)
        make("Old archived", status=Resource.Status.ARCHIVED)
        self.assertEqual(self._titles(search="secret"), ["Secret draft"])
        self.assertEqual(self._titles(search="old"), ["Old archived"])

    def test_no_result_is_not_an_error(self):
        make("Clean Code")
        res = self.client.get(PANEL_LIST_URL, {"search": "zzzz"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["count"], 0)
        self.assertEqual(res.json()["results"], [])

    def test_empty_search_returns_everything(self):
        make("One")
        make("Two")
        self.assertEqual(len(self._titles(search="")), 2)

    def test_too_long_search_is_rejected(self):
        res = self.client.get(PANEL_LIST_URL, {"search": "a" * 101})
        self.assertEqual(res.status_code, 400)
        self.assertIn("search", res.json())


class PanelListFilterTests(APITestCase):
    """Step 3 (LB-12): filtering and ordering the panel list."""

    def setUp(self):
        self.client.force_authenticate(make_account("lib", Role.LIBRARIAN))

    def _titles(self, **params):
        res = self.client.get(PANEL_LIST_URL, params)
        self.assertEqual(res.status_code, 200, res.content)
        return titles(res.json()["results"])

    def test_filter_by_one_status(self):
        make("d", status=Resource.Status.DRAFT)
        make("p")
        make("a", status=Resource.Status.ARCHIVED)
        self.assertEqual(self._titles(status="draft"), ["d"])

    def test_several_statuses_are_combined_with_or(self):
        make("d", status=Resource.Status.DRAFT)
        make("p")
        make("a", status=Resource.Status.ARCHIVED)
        self.assertEqual(
            set(self._titles(status="draft,archived")), {"d", "a"})

    def test_status_value_ignores_letter_case(self):
        make("d", status=Resource.Status.DRAFT)
        self.assertEqual(self._titles(status="DRAFT"), ["d"])

    def test_filter_by_file_type(self):
        make("p", file_type="pdf")
        make("e", file_type="epub")
        make("n")
        self.assertEqual(self._titles(file_type="pdf"), ["p"])
        self.assertEqual(set(self._titles(file_type="pdf,epub")), {"p", "e"})

    def test_filter_by_file_status(self):
        make("p", file_type="pdf")
        make("n")
        self.assertEqual(self._titles(file_status="no_file"), ["n"])
        self.assertEqual(self._titles(file_status="registered"), ["p"])
        self.assertEqual(
            set(self._titles(file_status="no_file,registered")), {"p", "n"})

    def test_filter_by_access_type_and_visibility(self):
        make("free")
        make("paid", access_type=Resource.AccessType.SUBSCRIPTION)
        make("research", visibility=Resource.Visibility.RESEARCHER)
        self.assertEqual(self._titles(access_type="subscription"), ["paid"])
        self.assertEqual(self._titles(visibility="researcher"), ["research"])

    def test_filter_by_category(self):
        history = Category.objects.create(name="History")
        math = Category.objects.create(name="Math")
        make("h", category=history)
        make("m", category=math)
        make("none")
        self.assertEqual(self._titles(category=str(history.id)), ["h"])
        self.assertEqual(
            set(self._titles(category=f"{history.id},{math.id}")), {"h", "m"})

    def test_filter_by_language(self):
        make("fa book", language="fa")
        make("en book", language="en")
        self.assertEqual(self._titles(language="en"), ["en book"])

    def test_filter_by_featured(self):
        make("star", is_featured=True)
        make("plain")
        self.assertEqual(self._titles(is_featured="true"), ["star"])
        self.assertEqual(self._titles(is_featured="false"), ["plain"])

    def test_different_filters_are_combined_with_and(self):
        make("Clean Code", file_type="pdf")
        make("Clean Water", file_type="epub")
        make("Draft Code", file_type="pdf", status=Resource.Status.DRAFT)
        self.assertEqual(
            self._titles(search="code", file_type="pdf", status="published"),
            ["Clean Code"])

    def test_default_order_is_newest_first(self):
        make("first")
        make("second")
        make("third")
        self.assertEqual(self._titles(), ["third", "second", "first"])
        self.assertEqual(
            self._titles(ordering="oldest"), ["first", "second", "third"])

    def test_title_order_follows_persian_alphabet(self):
        make("ت")
        make("ب")
        make("پ")
        self.assertEqual(self._titles(ordering="title"), ["ب", "پ", "ت"])
        self.assertEqual(self._titles(ordering="-title"), ["ت", "پ", "ب"])

    def test_pagination(self):
        for i in range(3):
            make(f"book{i}")
        res = self.client.get(PANEL_LIST_URL, {"page_size": 2})
        data = res.json()
        self.assertEqual(data["count"], 3)
        self.assertEqual(len(data["results"]), 2)
        self.assertIsNotNone(data["next"])

    def test_filters_never_hide_the_librarian_scope_rules(self):
        # a filter can only narrow the list; with no filter the list is
        # still the full set, drafts included
        make("d", status=Resource.Status.DRAFT)
        make("p")
        self.assertEqual(set(self._titles()), {"d", "p"})


class PanelListErrorTests(APITestCase):
    """Step 3 (LB-12): wrong parameters give one clear 400 answer."""

    def setUp(self):
        self.client.force_authenticate(make_account("lib", Role.LIBRARIAN))

    def _errors(self, **params):
        res = self.client.get(PANEL_LIST_URL, params)
        self.assertEqual(res.status_code, 400)
        return res.json()

    def test_unknown_status(self):
        self.assertIn("status", self._errors(status="deleted"))

    def test_unknown_file_type(self):
        self.assertIn("file_type", self._errors(file_type="doc"))

    def test_unknown_file_status(self):
        self.assertIn("file_status", self._errors(file_status="broken"))

    def test_unknown_access_type_and_visibility(self):
        self.assertIn("access_type", self._errors(access_type="secret"))
        self.assertIn("visibility", self._errors(visibility="nobody"))

    def test_category_must_be_numbers(self):
        self.assertIn("category", self._errors(category="abc"))

    def test_featured_must_be_true_or_false(self):
        self.assertIn("is_featured", self._errors(is_featured="maybe"))

    def test_unknown_ordering(self):
        self.assertIn("ordering", self._errors(ordering="random"))

    def test_all_problems_are_reported_together(self):
        errors = self._errors(status="deleted", ordering="random")
        self.assertIn("status", errors)
        self.assertIn("ordering", errors)

    def test_error_does_not_reveal_internals(self):
        text = str(self._errors(status="deleted"))
        self.assertNotIn("Traceback", text)
        self.assertNotIn("SELECT", text)


class PanelListStatusTests(APITestCase):
    """Step 3 (LB-13): publication status and file-processing status."""

    def setUp(self):
        self.client.force_authenticate(make_account("lib", Role.LIBRARIAN))

    def _rows(self):
        res = self.client.get(PANEL_LIST_URL, {"ordering": "oldest"})
        return res.json()["results"]

    def test_publication_status_is_returned(self):
        make("d", status=Resource.Status.DRAFT)
        make("p")
        make("a", status=Resource.Status.ARCHIVED)
        self.assertEqual(
            [r["status"] for r in self._rows()],
            ["draft", "published", "archived"])

    def test_file_status_is_no_file_without_a_file_format(self):
        make("n")
        self.assertEqual(self._rows()[0]["file_status"], "no_file")

    def test_file_status_is_registered_with_a_file_format(self):
        make("p", file_type="pdf")
        row = self._rows()[0]
        self.assertEqual(row["file_status"], "registered")
        self.assertEqual(row["file_type"], "pdf")

    def test_row_has_every_documented_field(self):
        make("p", file_type="pdf")
        self.assertEqual(set(self._rows()[0]), {
            "id", "title", "authors", "category", "categories",
            "language", "status",
            "file_status", "access_type", "visibility", "file_type",
            "is_featured", "created_at"})


class PanelCreateTests(APITestCase):
    """Step 4 (LB-06): creating a resource."""

    def setUp(self):
        self.client.force_authenticate(make_account("lib", Role.LIBRARIAN))

    def _post(self, **body):
        return self.client.post(PANEL_LIST_URL, body, format="json")

    def test_only_a_title_is_needed(self):
        res = self._post(title="Clean Code")
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["title"], "Clean Code")
        self.assertEqual(data["status"], "draft")
        self.assertIsNone(data["category"])
        self.assertEqual(data["file_status"], "no_file")
        self.assertEqual(Resource.objects.count(), 1)

    def test_all_fields_are_saved(self):
        history = Category.objects.create(name="History")
        res = self._post(
            title="Qajar",
            author_ids=[Author.objects.create(name="Someone").pk], category=history.id,
            language="FA ", description="About the Qajar period",
            keywords="history, iran", file_type="pdf",
            access_type="subscription", visibility="researcher",
            is_featured=True)
        self.assertEqual(res.status_code, 201, res.content)
        resource = Resource.objects.get()
        self.assertEqual(resource.authors, "Someone")
        self.assertEqual(resource.category, history)
        self.assertEqual(resource.language, "fa")
        self.assertEqual(resource.description, "About the Qajar period")
        self.assertEqual(resource.keywords, "history, iran")
        self.assertEqual(resource.file_type, "pdf")
        self.assertEqual(resource.access_type, "subscription")
        self.assertEqual(resource.visibility, "researcher")
        self.assertTrue(resource.is_featured)
        self.assertEqual(res.json()["category_name"], "History")
        self.assertEqual(res.json()["file_status"], "registered")

    def test_new_resource_is_a_draft_that_readers_cannot_see(self):
        self._post(title="Clean Code")
        self.assertEqual(
            self.client.get(PANEL_LIST_URL).json()["count"], 1)
        self.client.force_authenticate(None)
        public = self.client.get("/api/resources/").json()
        self.assertEqual(public["results"], [])

    def test_title_is_required(self):
        res = self._post(authors="Someone")
        self.assertEqual(res.status_code, 400)
        self.assertIn("title", res.json())
        self.assertEqual(Resource.objects.count(), 0)

    def test_blank_title_is_rejected(self):
        res = self._post(title="   ")
        self.assertEqual(res.status_code, 400)
        self.assertIn("title", res.json())

    def test_too_long_title_is_rejected(self):
        res = self._post(title="a" * 301)
        self.assertEqual(res.status_code, 400)
        self.assertIn("title", res.json())

    def test_status_cannot_be_chosen(self):
        res = self._post(title="Sneaky", status="published")
        self.assertEqual(res.status_code, 400)
        self.assertIn("status", res.json())
        self.assertEqual(Resource.objects.count(), 0)

    def test_unknown_category_is_rejected(self):
        res = self._post(title="X", category=9999)
        self.assertEqual(res.status_code, 400)
        self.assertIn("category", res.json())
        self.assertEqual(Resource.objects.count(), 0)

    def test_wrong_choices_are_rejected(self):
        for field, value in (("file_type", "doc"), ("access_type", "secret"),
                             ("visibility", "nobody")):
            with self.subTest(field=field):
                res = self._post(title="X", **{field: value})
                self.assertEqual(res.status_code, 400)
                self.assertIn(field, res.json())

    def test_guest_cannot_create(self):
        self.client.force_authenticate(None)
        self.assertEqual(self._post(title="X").status_code, 401)
        self.assertEqual(Resource.objects.count(), 0)

    def test_member_cannot_create(self):
        self.client.force_authenticate(make_account("member"))
        self.assertEqual(self._post(title="X").status_code, 403)
        self.assertEqual(Resource.objects.count(), 0)


class PanelEditTests(APITestCase):
    """Step 4 (LB-07): reading and editing a resource."""

    def setUp(self):
        self.client.force_authenticate(make_account("lib", Role.LIBRARIAN))
        self.history = Category.objects.create(name="History")
        self.draft = make("Draft", status=Resource.Status.DRAFT)
        self.published = make(
            "Published", category=self.history, language="fa",
            file_type="pdf")

    def _patch(self, resource, **body):
        return self.client.patch(detail_url(resource), body, format="json")

    def test_get_returns_the_whole_resource(self):
        res = self.client.get(detail_url(self.published))
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["category"], self.history.id)
        self.assertEqual(data["category_name"], "History")
        self.assertEqual(data["status"], "published")
        self.assertEqual(data["file_status"], "registered")

    def test_patch_changes_only_the_sent_fields(self):
        author = Author.objects.create(name="New author")
        res = self._patch(self.draft, author_ids=[author.pk])
        self.assertEqual(res.status_code, 200)
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.authors, "New author")
        self.assertEqual(self.draft.title, "Draft")

    def test_put_needs_the_title(self):
        res = self.client.put(
            detail_url(self.draft), {"authors": "A"}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("title", res.json())

    def test_put_changes_the_whole_resource(self):
        res = self.client.put(
            detail_url(self.draft), {"title": "Renamed"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.title, "Renamed")

    def test_status_cannot_be_changed_by_edit(self):
        res = self._patch(self.draft, status="published")
        self.assertEqual(res.status_code, 400)
        self.assertIn("status", res.json())
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, "draft")

    def test_id_and_created_at_are_ignored(self):
        before = self.draft.created_at
        self._patch(self.draft, id=9999, created_at="2000-01-01T00:00:00Z")
        self.draft.refresh_from_db()
        self.assertNotEqual(self.draft.pk, 9999)
        self.assertEqual(self.draft.created_at, before)

    def test_wrong_values_are_rejected_and_nothing_is_saved(self):
        res = self._patch(self.draft, title="", access_type="secret")
        self.assertEqual(res.status_code, 400)
        self.assertIn("title", res.json())
        self.assertIn("access_type", res.json())
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.title, "Draft")

    def test_a_draft_may_empty_its_fields(self):
        self.draft.language = "fa"
        self.draft.save()
        res = self._patch(self.draft, language="")
        self.assertEqual(res.status_code, 200)

    def test_archived_resource_can_still_be_edited(self):
        archived = make("Old", status=Resource.Status.ARCHIVED)
        self.assertEqual(
            self._patch(archived, description="Notes").status_code, 200)

    def test_published_resource_can_change_other_fields(self):
        res = self._patch(self.published, description="Better text")
        self.assertEqual(res.status_code, 200)

    def test_published_resource_keeps_its_category(self):
        res = self._patch(self.published, category=None)
        self.assertEqual(res.status_code, 400)
        self.assertIn("category", res.json())
        self.published.refresh_from_db()
        self.assertEqual(self.published.category, self.history)

    def test_published_resource_keeps_language_and_file_type(self):
        res = self._patch(self.published, language="", file_type="")
        self.assertEqual(res.status_code, 400)
        self.assertIn("language", res.json())
        self.assertIn("file_type", res.json())
        self.published.refresh_from_db()
        self.assertEqual(self.published.language, "fa")
        self.assertEqual(self.published.file_type, "pdf")

    def test_old_published_data_without_a_file_type_can_be_edited(self):
        old = make("Legacy")        # published, but no category or file type
        self.assertEqual(self._patch(old, description="x").status_code, 200)
        self.assertEqual(self._patch(old, file_type="").status_code, 200)

    def test_unknown_resource_is_404(self):
        res = self.client.patch(
            f"{PANEL_LIST_URL}99999/", {"title": "x"}, format="json")
        self.assertEqual(res.status_code, 404)

    def test_guest_and_member_cannot_edit(self):
        self.client.force_authenticate(None)
        self.assertEqual(self._patch(self.draft, title="X").status_code, 401)
        self.client.force_authenticate(make_account("member"))
        self.assertEqual(self._patch(self.draft, title="X").status_code, 403)
        self.assertEqual(
            self.client.get(detail_url(self.draft)).status_code, 403)
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.title, "Draft")


class PanelCategoryTests(APITestCase):
    """Step 4 (LB-08): attaching a category to a resource."""

    def setUp(self):
        self.client.force_authenticate(make_account("lib", Role.LIBRARIAN))
        self.history = Category.objects.create(name="History")
        self.math = Category.objects.create(name="Math")
        self.draft = make("Draft", status=Resource.Status.DRAFT)

    def _put(self, resource, body):
        return self.client.put(category_url(resource), body, format="json")

    def test_attach_a_category(self):
        res = self._put(self.draft, {"category": self.history.id})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["category"], self.history.id)
        self.assertEqual(res.json()["category_name"], "History")
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.category, self.history)

    def test_attaching_again_replaces_the_category(self):
        self._put(self.draft, {"category": self.history.id})
        self._put(self.draft, {"category": self.math.id})
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.category, self.math)

    def test_null_removes_the_category_of_a_draft(self):
        self._put(self.draft, {"category": self.history.id})
        res = self._put(self.draft, {"category": None})
        self.assertEqual(res.status_code, 200)
        self.draft.refresh_from_db()
        self.assertIsNone(self.draft.category)

    def test_published_resource_cannot_lose_its_category(self):
        published = make("Published", category=self.history)
        res = self._put(published, {"category": None})
        self.assertEqual(res.status_code, 400)
        self.assertIn("category", res.json())
        published.refresh_from_db()
        self.assertEqual(published.category, self.history)

    def test_published_resource_can_change_its_category(self):
        published = make("Published", category=self.history)
        res = self._put(published, {"category": self.math.id})
        self.assertEqual(res.status_code, 200)
        published.refresh_from_db()
        self.assertEqual(published.category, self.math)

    def test_unknown_category_is_rejected(self):
        res = self._put(self.draft, {"category": 9999})
        self.assertEqual(res.status_code, 400)
        self.assertIn("category", res.json())

    def test_category_is_required_in_the_body(self):
        res = self._put(self.draft, {})
        self.assertEqual(res.status_code, 400)
        self.assertIn("category", res.json())

    def test_unknown_resource_is_404(self):
        res = self.client.put(
            f"{PANEL_LIST_URL}99999/category/",
            {"category": self.history.id}, format="json")
        self.assertEqual(res.status_code, 404)

    def test_guest_and_member_cannot_attach(self):
        body = {"category": self.history.id}
        self.client.force_authenticate(None)
        self.assertEqual(self._put(self.draft, body).status_code, 401)
        self.client.force_authenticate(make_account("member"))
        self.assertEqual(self._put(self.draft, body).status_code, 403)
        self.draft.refresh_from_db()
        self.assertIsNone(self.draft.category)