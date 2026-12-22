from types import SimpleNamespace

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.permissions import IsAdminUserRole, IsLibrarianUserRole

User = get_user_model()

REGISTER_URL = "/api/auth/register/"
LOGIN_URL = "/api/auth/login/"
LOGOUT_URL = "/api/auth/logout/"
REFRESH_URL = "/api/auth/token/refresh/"
PROFILE_URL = "/api/auth/profile/"
ADMIN_USERS_URL = "/api/auth/admin/users/"
ADMIN_USER_LIST_URL = "/admin/accounts/user/"


def payload(username, email="a@x.com"):
    return {
        "username": username,
        "email": email,
        "password": "Pass12345!",
        "password_confirm": "Pass12345!",
    }


def make_user(username, role=User.Role.MEMBER, **extra):
    return User.objects.create_user(
        username, f"{username}@example.com", "Pass12345!", role=role, **extra)


class RegisterEmailTests(APITestCase):
    def test_register_with_new_email_succeeds(self):
        res = self.client.post(REGISTER_URL, payload("ali"), format="json")
        self.assertEqual(res.status_code, 201)

    def test_duplicate_email_is_rejected(self):
        self.client.post(REGISTER_URL, payload("ali"), format="json")
        res = self.client.post(REGISTER_URL, payload("sara"), format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("email", res.json())
        self.assertEqual(User.objects.filter(email="a@x.com").count(), 1)

    def test_duplicate_email_ignores_letter_case(self):
        self.client.post(REGISTER_URL, payload("ali", "a@x.com"), format="json")
        res = self.client.post(REGISTER_URL, payload("sara", "A@X.com"), format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("email", res.json())

    def test_empty_email_is_allowed_for_several_users(self):
        r1 = self.client.post(REGISTER_URL, payload("ali", ""), format="json")
        r2 = self.client.post(REGISTER_URL, payload("sara", ""), format="json")
        self.assertEqual(r1.status_code, 201)
        self.assertEqual(r2.status_code, 201)


class DjangoAdminUserTests(TestCase):
    def test_user_model_is_registered_in_django_admin(self):
        self.assertIn(User, admin.site._registry)

    def test_superuser_sees_registered_users_in_admin_list(self):
        User.objects.create_superuser("root", "root@example.com", "Pass12345!")
        User.objects.create_user("reader", "reader@example.com", "Pass12345!")
        self.client.login(username="root", password="Pass12345!")
        res = self.client.get(ADMIN_USER_LIST_URL)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "reader")

    def test_regular_member_cannot_open_admin_user_list(self):
        User.objects.create_user("member", "member@example.com", "Pass12345!")
        self.client.login(username="member", password="Pass12345!")
        res = self.client.get(ADMIN_USER_LIST_URL)
        self.assertEqual(res.status_code, 302)


class LogoutTokenRevocationTests(APITestCase):
    def setUp(self):
        User.objects.create_user("ali", "ali@example.com", "Pass12345!")
        res = self.client.post(
            LOGIN_URL,
            {"username": "ali", "password": "Pass12345!"},
            format="json",
        )
        self.access = res.json()["access"]
        self.refresh = res.json()["refresh"]

    def _logout(self, refresh=None, access=None):
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access or self.access}")
        return self.client.post(
            LOGOUT_URL,
            {"refresh": refresh or self.refresh},
            format="json",
        )

    def test_logout_succeeds_with_valid_tokens(self):
        res = self._logout()
        self.assertEqual(res.status_code, 205)

    def test_refresh_token_is_rejected_after_logout(self):
        self._logout()
        self.client.credentials()
        res = self.client.post(
            REFRESH_URL, {"refresh": self.refresh}, format="json")
        self.assertEqual(res.status_code, 401)

    def test_logout_twice_with_same_token_fails(self):
        self._logout()
        res = self._logout()
        self.assertEqual(res.status_code, 400)

    def test_logout_without_refresh_token_returns_400(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        res = self.client.post(LOGOUT_URL, {}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_logout_without_login_returns_401(self):
        self.client.credentials()
        res = self.client.post(
            LOGOUT_URL, {"refresh": self.refresh}, format="json")
        self.assertEqual(res.status_code, 401)

    def test_logout_with_garbage_token_returns_400(self):
        res = self._logout(refresh="not-a-real-token")
        self.assertEqual(res.status_code, 400)

    def test_logout_accepts_another_users_refresh_token(self):
        # Documents current behavior: the logout endpoint does not check that
        # the refresh token belongs to the logged-in user.
        other = User.objects.create_user(
            "sara", "sara@example.com", "Pass12345!")
        other_refresh = str(RefreshToken.for_user(other))
        res = self._logout(refresh=other_refresh)
        self.assertEqual(res.status_code, 205)


class RoleAccessApiTests(APITestCase):
    def setUp(self):
        self.member = make_user("member")
        self.librarian = make_user("librarian", User.Role.LIBRARIAN)
        self.admin = make_user("admin_user", User.Role.ADMIN)
        self.superuser = User.objects.create_superuser(
            "root", "root@example.com", "Pass12345!")

    def test_anonymous_cannot_list_users(self):
        res = self.client.get(ADMIN_USERS_URL)
        self.assertEqual(res.status_code, 401)

    def test_member_cannot_list_users(self):
        self.client.force_authenticate(self.member)
        res = self.client.get(ADMIN_USERS_URL)
        self.assertEqual(res.status_code, 403)

    def test_librarian_cannot_list_users(self):
        self.client.force_authenticate(self.librarian)
        res = self.client.get(ADMIN_USERS_URL)
        self.assertEqual(res.status_code, 403)

    def test_admin_can_list_users(self):
        self.client.force_authenticate(self.admin)
        res = self.client.get(ADMIN_USERS_URL)
        self.assertEqual(res.status_code, 200)
        usernames = {u["username"] for u in res.json()}
        self.assertEqual(
            usernames, {"member", "librarian", "admin_user", "root"})

    def test_superuser_is_treated_as_admin(self):
        self.client.force_authenticate(self.superuser)
        res = self.client.get(ADMIN_USERS_URL)
        self.assertEqual(res.status_code, 200)

    def test_user_list_does_not_expose_passwords(self):
        self.client.force_authenticate(self.admin)
        res = self.client.get(ADMIN_USERS_URL)
        self.assertNotIn("password", res.json()[0])

    def test_member_cannot_change_own_role(self):
        self.client.force_authenticate(self.member)
        res = self.client.patch(PROFILE_URL, {"role": "ADMIN"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.member.refresh_from_db()
        self.assertEqual(self.member.role, User.Role.MEMBER)

    def test_registration_ignores_requested_role(self):
        data = payload("sneaky", "sneaky@example.com")
        data["role"] = "ADMIN"
        res = self.client.post(REGISTER_URL, data, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(
            User.objects.get(username="sneaky").role, User.Role.MEMBER)

    def test_inactive_user_cannot_log_in(self):
        make_user("ghost", is_active=False)
        res = self.client.post(
            LOGIN_URL,
            {"username": "ghost", "password": "Pass12345!"},
            format="json",
        )
        self.assertEqual(res.status_code, 401)


class RolePermissionClassTests(TestCase):
    def setUp(self):
        self.member = make_user("member")
        self.librarian = make_user("librarian", User.Role.LIBRARIAN)
        self.admin = make_user("admin_user", User.Role.ADMIN)
        self.superuser = User.objects.create_superuser(
            "root", "root@example.com", "Pass12345!")

    @staticmethod
    def _request(user):
        return SimpleNamespace(user=user)

    def test_admin_permission_matrix(self):
        perm = IsAdminUserRole()
        self.assertFalse(perm.has_permission(self._request(AnonymousUser()), None))
        self.assertFalse(perm.has_permission(self._request(self.member), None))
        self.assertFalse(perm.has_permission(self._request(self.librarian), None))
        self.assertTrue(perm.has_permission(self._request(self.admin), None))
        self.assertTrue(perm.has_permission(self._request(self.superuser), None))

    def test_librarian_permission_matrix(self):
        perm = IsLibrarianUserRole()
        self.assertFalse(perm.has_permission(self._request(AnonymousUser()), None))
        self.assertFalse(perm.has_permission(self._request(self.member), None))
        self.assertTrue(perm.has_permission(self._request(self.librarian), None))
        self.assertTrue(perm.has_permission(self._request(self.admin), None))
        self.assertTrue(perm.has_permission(self._request(self.superuser), None))