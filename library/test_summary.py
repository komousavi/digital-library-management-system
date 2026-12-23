
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import Resource
from .testing import make


User = get_user_model()

PANEL_URL = "/api/panel/resources/"


class ResourceSummaryTests(APITestCase):

    def setUp(self):
        self.librarian = User.objects.create_user(
            username="summary_librarian",
            email="summary@example.com",
            password="Pass12345!",
            role=User.Role.LIBRARIAN,
        )

        self.client.force_authenticate(self.librarian)

    def test_librarian_can_create_resource_with_summary(self):
        response = self.client.post(
            PANEL_URL,
            {
                "title": "Clean Code",
                "summary": "A book about writing clean software.",
                "description": "Detailed information about the book.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        resource = Resource.objects.get(title="Clean Code")

        self.assertEqual(
            resource.summary,
            "A book about writing clean software.",
        )

        self.assertEqual(
            resource.description,
            "Detailed information about the book.",
        )

    def test_summary_and_description_are_independent(self):
        response = self.client.post(
            PANEL_URL,
            {
                "title": "Clean Code",
                "summary": "Short summary.",
                "description": "Long description.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        resource = Resource.objects.get(title="Clean Code")

        self.assertNotEqual(
            resource.summary,
            resource.description,
        )

    def test_summary_is_optional(self):
        response = self.client.post(
            PANEL_URL,
            {
                "title": "Book Without Summary",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        resource = Resource.objects.get(
            title="Book Without Summary"
        )

        self.assertEqual(resource.summary, "")

    def test_librarian_can_update_summary(self):
        resource = make(
            "Draft Book",
            status=Resource.Status.DRAFT,
        )

        response = self.client.patch(
            f"{PANEL_URL}{resource.id}/",
            {
                "summary": "Updated summary.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        resource.refresh_from_db()

        self.assertEqual(
            resource.summary,
            "Updated summary.",
        )

    def test_summary_is_returned_in_panel_detail(self):
        resource = make(
            "Panel Book",
            status=Resource.Status.DRAFT,
            summary="Panel summary.",
        )

        response = self.client.get(
            f"{PANEL_URL}{resource.id}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["summary"],
            "Panel summary.",
        )

    def test_summary_is_returned_in_panel_preview(self):
        resource = make(
            "Preview Book",
            status=Resource.Status.DRAFT,
            summary="Preview summary.",
        )

        response = self.client.get(
            f"{PANEL_URL}{resource.id}/preview/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["summary"],
            "Preview summary.",
        )


class PublicResourceSummaryTests(APITestCase):

    def test_summary_is_returned_in_resource_list(self):
        make(
            "Public Book",
            summary="Public summary.",
        )

        response = self.client.get("/api/resources/")

        self.assertEqual(response.status_code, 200)

        item = response.json()["results"][0]

        self.assertEqual(
            item["summary"],
            "Public summary.",
        )

    def test_summary_is_returned_in_home_page(self):
        make(
            "Home Book",
            summary="Home summary.",
            is_featured=True,
        )

        response = self.client.get("/api/home/")

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(
            data["latest"][0]["summary"],
            "Home summary.",
        )

        self.assertEqual(
            data["featured"][0]["summary"],
            "Home summary.",
        )

    def test_summary_is_returned_in_resource_detail(self):
        resource = make(
            "Detail Book",
            summary="Detail summary.",
        )

        response = self.client.get(
            f"/api/resources/{resource.id}/"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["summary"],
            "Detail summary.",
        )

    def test_summary_is_visible_even_when_user_cannot_read_content(self):
        resource = make(
            "Subscription Book",
            summary="This summary is public.",
            access_type=Resource.AccessType.SUBSCRIPTION,
        )

        response = self.client.get(
            f"/api/resources/{resource.id}/"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(
            data["summary"],
            "This summary is public.",
        )

        self.assertFalse(data["can_read"])
