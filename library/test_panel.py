"""Librarian panel tests. Step 1 (LB-01, LB-02): role, permission, sign-in."""
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from rest_framework.test import APITestCase

from accounts.permissions import IsAdminUserRole, IsLibrarianUserRole

User = get_user_model()
Role = User.Role

LOGIN_URL = "/api/auth/login/"
PROFILE_URL = "/api/auth/profile/"
REGISTER_URL = "/api/auth/register/"
PASSWORD = "Pass12345!"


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