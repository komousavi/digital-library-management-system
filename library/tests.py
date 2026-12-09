from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import Category, Resource

User = get_user_model()
URL = "/api/home/"


def make(title, **kw):
    kw.setdefault("status", Resource.Status.PUBLISHED)
    kw.setdefault("access_policy", Resource.Access.PUBLIC)
    return Resource.objects.create(title=title, **kw)


def titles(items):
    return [i["title"] for i in items]


class HomeApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("ali", password="Pass12345!")

    def login(self):
        self.client.force_authenticate(self.user)

    def test_requires_login(self):
        self.assertEqual(self.client.get(URL).status_code, 401)

    def test_empty_database_returns_empty_lists(self):
        self.login()
        data = self.client.get(URL).json()
        self.assertEqual(
            data, {"categories": [], "featured": [], "latest": []})

    def test_published_public_resource_appears(self):
        self.login()
        make("Visible")
        self.assertEqual(titles(self.client.get(URL).json()["latest"]), ["Visible"])

    def test_draft_and_archived_are_hidden(self):
        self.login()
        make("Draft", status=Resource.Status.DRAFT)
        make("Old", status=Resource.Status.ARCHIVED)
        self.assertEqual(self.client.get(URL).json()["latest"], [])

    def test_restricted_resource_is_hidden(self):
        self.login()
        make("Secret", access_policy=Resource.Access.RESTRICTED)
        make("Paid", access_policy=Resource.Access.SUBSCRIPTION)
        self.assertEqual(self.client.get(URL).json()["latest"], [])

    def test_registered_resource_visible_to_logged_in_user(self):
        self.login()
        make("Members", access_policy=Resource.Access.REGISTERED)
        self.assertEqual(titles(self.client.get(URL).json()["latest"]), ["Members"])

    def test_featured_list_only_has_featured(self):
        self.login()
        make("Plain")
        make("Star", is_featured=True)
        data = self.client.get(URL).json()
        self.assertEqual(titles(data["featured"]), ["Star"])

    def test_latest_is_newest_first(self):
        self.login()
        make("first")
        make("second")
        self.assertEqual(
            titles(self.client.get(URL).json()["latest"]), ["second", "first"])

    def test_categories_are_listed(self):
        self.login()
        Category.objects.create(name="History")
        names = [c["name"] for c in self.client.get(URL).json()["categories"]]
        self.assertEqual(names, ["History"])

    def test_response_does_not_leak_internal_fields(self):
        self.login()
        make("X")
        item = self.client.get(URL).json()["latest"][0]
        self.assertNotIn("status", item)
        self.assertNotIn("access_policy", item)
