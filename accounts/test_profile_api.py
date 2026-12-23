
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

User = get_user_model()

PROFILE_URL = "/api/auth/profile/"


class RegularUserProfileTests(APITestCase):

    def setUp(self):
        self.member = User.objects.create_user(
            username="test_member",
            email="member@example.com",
            password="Pass12345!",
            first_name="Ali",
            last_name="Ahmadi",
            role=User.Role.MEMBER,
            phone_number="09120000000",
        )

        self.other_member = User.objects.create_user(
            username="other_member",
            email="other@example.com",
            password="Pass12345!",
            role=User.Role.MEMBER,
        )

    def test_anonymous_user_cannot_access_profile(self):
        response = self.client.get(PROFILE_URL)
        self.assertEqual(response.status_code, 401)

    def test_member_can_view_own_profile(self):
        self.client.force_authenticate(user=self.member)

        response = self.client.get(PROFILE_URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["username"], "test_member")
        self.assertEqual(response.data["email"], "member@example.com")
        self.assertEqual(response.data["first_name"], "Ali")
        self.assertEqual(response.data["last_name"], "Ahmadi")
        self.assertEqual(response.data["role"], User.Role.MEMBER)
        self.assertEqual(response.data["phone_number"], "09120000000")
        self.assertIn("date_joined", response.data)

    def test_query_parameter_cannot_access_another_profile(self):
        self.client.force_authenticate(user=self.member)

        response = self.client.get(
            PROFILE_URL,
            {"user_id": self.other_member.id},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["username"], "test_member")

    def test_member_can_update_own_profile(self):
        self.client.force_authenticate(user=self.member)

        response = self.client.patch(
            PROFILE_URL,
            {
                "first_name": "Reza",
                "last_name": "Karimi",
                "phone_number": "09121111111",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.member.refresh_from_db()

        self.assertEqual(self.member.first_name, "Reza")
        self.assertEqual(self.member.last_name, "Karimi")
        self.assertEqual(self.member.phone_number, "09121111111")

    def test_member_can_update_email(self):
        self.client.force_authenticate(user=self.member)

        response = self.client.patch(
            PROFILE_URL,
            {"email": "new@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.member.refresh_from_db()
        self.assertEqual(self.member.email, "new@example.com")

    def test_member_cannot_change_role(self):
        self.client.force_authenticate(user=self.member)

        response = self.client.patch(
            PROFILE_URL,
            {"role": "ADMIN"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.member.refresh_from_db()
        self.assertEqual(self.member.role, User.Role.MEMBER)

    def test_member_cannot_change_username(self):
        self.client.force_authenticate(user=self.member)

        response = self.client.patch(
            PROFILE_URL,
            {"username": "new_username"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.member.refresh_from_db()
        self.assertEqual(self.member.username, "test_member")

    def test_member_cannot_change_join_date(self):
        original_date = self.member.date_joined

        self.client.force_authenticate(user=self.member)

        response = self.client.patch(
            PROFILE_URL,
            {"date_joined": "2020-01-01T00:00:00Z"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.member.refresh_from_db()
        self.assertEqual(self.member.date_joined, original_date)

    def test_profile_does_not_expose_password(self):
        self.client.force_authenticate(user=self.member)

        response = self.client.get(PROFILE_URL)

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("password", response.data)

    def test_empty_phone_number_is_allowed(self):
        self.client.force_authenticate(user=self.member)

        response = self.client.patch(
            PROFILE_URL,
            {"phone_number": ""},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.member.refresh_from_db()
        self.assertEqual(self.member.phone_number, "")
