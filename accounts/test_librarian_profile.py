"""Librarian profile tests (LPT-01, LPT-02, LPT-09)."""
from rest_framework.test import APITestCase

from accounts.models import User

PROFILE_URL = "/api/auth/profile/"


class LibrarianProfileTests(APITestCase):
    def setUp(self):
        self.librarian = User.objects.create_user(
            "lib", "lib@example.com", "Pass12345!", first_name="Sara",
            last_name="Ahmadi", role=User.Role.LIBRARIAN)
        self.client.force_authenticate(self.librarian)

    def test_shows_the_profile_information(self):
        data = self.client.get(PROFILE_URL).json()
        expected = {"username": "lib", "email": "lib@example.com",
                    "first_name": "Sara", "last_name": "Ahmadi",
                    "role": "LIBRARIAN", "is_active": True}
        for field, value in expected.items():
            self.assertEqual(data[field], value)
        self.assertNotIn("password", data)

    def test_role_and_status_cannot_be_changed(self):
        res = self.client.patch(
            PROFILE_URL, {"role": "ADMIN", "is_active": False})
        self.assertEqual(res.status_code, 200)
        self.librarian.refresh_from_db()
        self.assertEqual(self.librarian.role, User.Role.LIBRARIAN)
        self.assertTrue(self.librarian.is_active)

    def test_email_of_another_account_is_rejected(self):
        User.objects.create_user("other", "other@example.com")
        res = self.client.patch(PROFILE_URL, {"email": "OTHER@example.com"})
        self.assertEqual(res.status_code, 400)
        self.assertIn("email", res.json())

    def test_own_email_can_be_saved_again(self):
        res = self.client.patch(PROFILE_URL, {"email": "lib@example.com"})
        self.assertEqual(res.status_code, 200)