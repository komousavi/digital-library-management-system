from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()

REGISTER_URL = "/api/auth/register/"
LOGIN_URL = "/api/auth/login/"
LOGOUT_URL = "/api/auth/logout/"
REFRESH_URL = "/api/auth/token/refresh/"
ADMIN_USER_LIST_URL = "/admin/accounts/user/"


def payload(username, email="a@x.com"):
    return {
        "username": username,
        "email": email,
        "password": "Pass12345!",
        "password_confirm": "Pass12345!",
    }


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