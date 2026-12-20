from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

User = get_user_model()
REGISTER_URL = "/api/auth/register/"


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