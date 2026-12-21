"""Librarian panel tests. Step 1 (LB-01, LB-02): role, permission, sign-in."""
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from rest_framework.test import APITestCase

from accounts.permissions import IsAdminUserRole, IsLibrarianUserRole
from library import urls as library_urls
from library.models import Resource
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