"""
Librarian panel tests:
preview, publish, archive, error answers and category management.
"""

from django.contrib.auth import get_user_model

from rest_framework.test import APITestCase

from library.models import Category, Resource, ResourceFile

from library.testing import make, titles


User = get_user_model()

Role = User.Role

PANEL = "/api/panel/resources/"

CATEGORIES = "/api/panel/categories/"


def make_account(username, role=Role.MEMBER):

    return User.objects.create_user(
        username,
        f"{username}@example.com",
        "Pass12345!",
        role=role,
    )


def action(resource, name):

    return f"{PANEL}{resource.pk}/{name}/"


class PanelTestCase(APITestCase):
    """
    Starts every test logged in as a librarian.
    """

    def setUp(self):

        self.client.force_authenticate(
            make_account("lib", Role.LIBRARIAN)
        )

        self.history = Category.objects.create(
            name="History"
        )

    def as_member(self):

        self.client.force_authenticate(
            make_account("member")
        )

    def as_guest(self):

        self.client.force_authenticate(None)

    def complete(self, title="Ready", **extra):
        """
        Creates a draft with all required publication information.
        """

        resource = make(
            title,
            status=Resource.Status.DRAFT,
            category=self.history,
            language="fa",
            file_type="pdf",
            **extra,
        )
        # Publishing also needs a successfully processed file.
        ResourceFile.objects.create(
            resource=resource,
            version=1,
            file="books/test.pdf",
            file_type="pdf",
            size=1,
            checksum=f"test-{resource.pk}",
            original_name="test.pdf",
            status=ResourceFile.Status.SUCCEEDED,
        )
        return resource


# ------------------------------------------------------------------
# Preview tests
# ------------------------------------------------------------------

class PreviewTests(PanelTestCase):

    def test_incomplete_draft_lists_what_is_missing(self):

        draft = make(
            "Draft",
            status=Resource.Status.DRAFT,
            access_type="",
        )

        res = self.client.get(
            action(draft, "preview")
        )

        self.assertEqual(res.status_code, 200)

        publication = res.json()["publication"]

        self.assertEqual(
            publication["status"],
            "draft",
        )

        self.assertFalse(
            publication["ready_to_publish"]
        )

        self.assertEqual(
            publication["missing"],
            [
                "category",
                "language",
                "file_type",
                "access_type",
            ],
        )

    def test_complete_draft_is_ready_to_publish(self):

        data = self.client.get(
            action(self.complete(), "preview")
        ).json()

        self.assertTrue(
            data["publication"]["ready_to_publish"]
        )

        self.assertEqual(
            data["publication"]["missing"],
            [],
        )

        self.assertEqual(
            data["category"],
            "History",
        )

    def test_unknown_resource_and_members(self):

        self.assertEqual(
            self.client.get(
                f"{PANEL}99999/preview/"
            ).status_code,
            404,
        )

        self.as_member()

        self.assertEqual(
            self.client.get(
                action(self.complete(), "preview")
            ).status_code,
            403,
        )


# ------------------------------------------------------------------
# Publish tests
# ------------------------------------------------------------------

class PublishTests(PanelTestCase):

    def publish(self, resource):

        return self.client.post(
            action(resource, "publish")
        )

    def test_complete_draft_is_published_and_readers_see_it(self):

        draft = self.complete()

        res = self.publish(draft)

        self.assertEqual(
            res.status_code,
            200,
        )

        self.assertEqual(
            res.json()["status"],
            "published",
        )

        self.as_guest()

        public = self.client.get(
            "/api/resources/"
        ).json()

        self.assertEqual(
            titles(public["results"]),
            ["Ready"],
        )

    def test_incomplete_draft_is_refused_with_the_missing_fields(self):

        draft = make(
            "Draft",
            status=Resource.Status.DRAFT,
            access_type="",
        )

        res = self.publish(draft)

        self.assertEqual(
            res.status_code,
            400,
        )

        self.assertEqual(
            set(res.json()),
            {
                "category",
                "language",
                "file_type",
                "access_type",
            },
        )

        draft.refresh_from_db()

        self.assertEqual(
            draft.status,
            "draft",
        )

    def test_archived_resource_can_be_published_again(self):

        archived = self.complete()

        archived.status = Resource.Status.ARCHIVED

        archived.save()

        self.assertEqual(
            self.publish(archived).status_code,
            200,
        )

    def test_publishing_twice_changes_nothing(self):

        draft = self.complete()

        self.publish(draft)

        res = self.publish(draft)

        self.assertEqual(
            res.status_code,
            200,
        )

        self.assertEqual(
            res.json()["status"],
            "published",
        )

    def test_guest_member_and_unknown_resource(self):

        draft = self.complete()

        self.as_guest()

        self.assertEqual(
            self.publish(draft).status_code,
            401,
        )

        self.as_member()

        self.assertEqual(
            self.publish(draft).status_code,
            403,
        )

        draft.refresh_from_db()

        self.assertEqual(
            draft.status,
            "draft",
        )

        self.as_guest()

        self.client.force_authenticate(
            make_account("lib2", Role.LIBRARIAN)
        )

        self.assertEqual(
            self.client.post(
                f"{PANEL}99999/publish/"
            ).status_code,
            404,
        )


# ------------------------------------------------------------------
# Archive tests
# ------------------------------------------------------------------

class ArchiveTests(PanelTestCase):

    def setUp(self):

        super().setUp()

        self.book = make(
            "Book",
            category=self.history,
            language="fa",
            file_type="pdf",
        )

    def archive(self, resource):

        return self.client.post(
            action(resource, "archive")
        )

    def test_archived_resource_disappears_for_readers_but_is_kept(self):

        res = self.archive(self.book)

        self.assertEqual(
            res.status_code,
            200,
        )

        self.assertEqual(
            res.json()["status"],
            "archived",
        )

        listed = self.client.get(
            PANEL,
            {"status": "archived"},
        ).json()

        self.assertEqual(
            titles(listed["results"]),
            ["Book"],
        )

        self.as_guest()

        self.assertEqual(
            self.client.get(
                "/api/resources/"
            ).json()["results"],
            [],
        )

        self.assertEqual(
            self.client.get(
                f"/api/resources/{self.book.pk}/"
            ).status_code,
            404,
        )

        self.book.refresh_from_db()

        self.assertEqual(
            self.book.category,
            self.history,
        )

    def test_draft_can_be_archived_and_archiving_twice_is_harmless(self):

        draft = make(
            "Draft",
            status=Resource.Status.DRAFT,
        )

        self.assertEqual(
            self.archive(draft).status_code,
            200,
        )

        self.assertEqual(
            self.archive(draft).status_code,
            200,
        )

        draft.refresh_from_db()

        self.assertEqual(
            draft.status,
            "archived",
        )

    def test_guest_member_and_unknown_resource(self):

        self.as_guest()

        self.assertEqual(
            self.archive(self.book).status_code,
            401,
        )

        self.as_member()

        self.assertEqual(
            self.archive(self.book).status_code,
            403,
        )

        self.book.refresh_from_db()

        self.assertEqual(
            self.book.status,
            "published",
        )

        self.client.force_authenticate(
            make_account("lib2", Role.LIBRARIAN)
        )

        self.assertEqual(
            self.client.post(
                f"{PANEL}99999/archive/"
            ).status_code,
            404,
        )


# ------------------------------------------------------------------
# Error response tests
# ------------------------------------------------------------------

class ErrorAnswerTests(PanelTestCase):
    """
    Wrong requests should return clear JSON responses.
    """

    def test_broken_json_is_a_400(self):

        res = self.client.post(
            PANEL,
            "{not json",
            content_type="application/json",
        )

        self.assertEqual(
            res.status_code,
            400,
        )

        self.assertIn(
            "detail",
            res.json(),
        )

    def test_wrong_method_is_a_405(self):

        draft = make(
            "Draft",
            status=Resource.Status.DRAFT,
        )

        self.assertEqual(
            self.client.get(
                action(draft, "publish")
            ).status_code,
            405,
        )

        self.assertEqual(
            self.client.delete(PANEL).status_code,
            405,
        )

    def test_resources_cannot_be_deleted_from_the_panel(self):

        draft = make(
            "Draft",
            status=Resource.Status.DRAFT,
        )

        self.assertEqual(
            self.client.delete(
                f"{PANEL}{draft.pk}/"
            ).status_code,
            405,
        )

        self.assertTrue(
            Resource.objects.filter(
                pk=draft.pk
            ).exists()
        )

    def test_answers_do_not_leak_internals(self):

        res = self.client.post(
            f"{PANEL}99999/publish/"
        )

        self.assertEqual(
            res.json(),
            {"detail": "Not found."},
        )


# ------------------------------------------------------------------
# Category management tests
# ------------------------------------------------------------------

class CategoryManagementTests(PanelTestCase):

    def setUp(self):

        super().setUp()

        # Creating and editing categories is an admin operation.
        self.client.force_authenticate(
            make_account("boss", Role.ADMIN)
        )

    def post(self, **body):

        return self.client.post(
            CATEGORIES,
            body,
            format="json",
        )

    def test_list_shows_every_category_with_its_resource_count(self):

        Category.objects.create(
            name="Empty"
        )

        make(
            "A",
            category=self.history,
        )

        make(
            "B",
            category=self.history,
            status=Resource.Status.DRAFT,
        )

        rows = {
            row["name"]: row["resource_count"]
            for row in self.client.get(
                CATEGORIES
            ).json()
        }

        self.assertEqual(
            rows,
            {
                "History": 2,
                "Empty": 0,
            },
        )

    def test_create_with_and_without_color(self):

        res = self.post(
            name="  Math ",
            color="#aabbcc",
        )

        self.assertEqual(
            res.status_code,
            201,
        )

        self.assertEqual(
            res.json()["name"],
            "Math",
        )

        self.assertEqual(
            res.json()["color"],
            "#AABBCC",
        )

        self.assertEqual(
            res.json()["resource_count"],
            0,
        )

        self.assertEqual(
            self.post(name="Art").status_code,
            201,
        )

        self.assertEqual(
            Category.objects.get(
                name="Art"
            ).color,
            "#B6C79E",
        )

    def test_wrong_input_is_rejected(self):

        for body in (
            {},
            {"name": "   "},
            {"name": "X", "color": "red"},
            {"name": "history"},
            {"name": "HISTORY"},
        ):

            with self.subTest(body=body):

                self.assertEqual(
                    self.post(**body).status_code,
                    400,
                )

        self.assertEqual(
            Category.objects.count(),
            1,
        )

    def test_persian_and_arabic_spellings_are_the_same_name(self):

        Category.objects.create(
            name="علوم كامپيوتر"
        )

        self.assertEqual(
            self.post(
                name="علوم کامپیوتر"
            ).status_code,
            400,
        )

    def test_edit_name_and_color(self):

        url = f"{CATEGORIES}{self.history.pk}/"

        res = self.client.patch(
            url,
            {
                "name": "Past",
                "color": "#112233",
            },
            format="json",
        )

        self.assertEqual(
            res.status_code,
            200,
        )

        self.history.refresh_from_db()

        self.assertEqual(
            (
                self.history.name,
                self.history.color,
            ),
            (
                "Past",
                "#112233",
            ),
        )

        # Keeping its own name is not a duplicate.
        res = self.client.patch(
            url,
            {"name": "Past"},
            format="json",
        )

        self.assertEqual(
            res.status_code,
            200,
        )

    def test_edit_cannot_take_another_categorys_name(self):

        Category.objects.create(
            name="Math"
        )

        res = self.client.patch(
            f"{CATEGORIES}{self.history.pk}/",
            {"name": "math"},
            format="json",
        )

        self.assertEqual(
            res.status_code,
            400,
        )

    def test_admin_deletes_an_empty_category(self):

        res = self.client.delete(
            f"{CATEGORIES}{self.history.pk}/"
        )

        self.assertEqual(
            res.status_code,
            204,
        )

        self.assertFalse(
            Category.objects.exists()
        )

    def test_category_with_resources_cannot_be_deleted(self):

        book = make(
            "Book",
            category=self.history,
        )

        res = self.client.delete(
            f"{CATEGORIES}{self.history.pk}/"
        )

        self.assertEqual(
            res.status_code,
            400,
        )

        self.assertIn(
            "category",
            res.json(),
        )

        book.refresh_from_db()

        self.assertEqual(
            book.category,
            self.history,
        )

    def test_librarian_cannot_delete_or_edit(self):

        self.client.force_authenticate(
            make_account("lib3", Role.LIBRARIAN)
        )

        url = f"{CATEGORIES}{self.history.pk}/"

        self.assertEqual(
            self.client.delete(url).status_code,
            403,
        )

        self.assertEqual(
            self.client.patch(url, {"name": "X"}).status_code,
            403,
        )

        self.assertTrue(
            Category.objects.filter(
                pk=self.history.pk
            ).exists()
        )

    def test_guest_member_and_unknown_category(self):

        self.as_guest()

        self.assertEqual(
            self.client.get(
                CATEGORIES
            ).status_code,
            401,
        )

        self.as_member()

        self.assertEqual(
            self.client.get(
                CATEGORIES
            ).status_code,
            403,
        )

        self.assertEqual(
            self.post(name="X").status_code,
            403,
        )

        self.client.force_authenticate(
            make_account("lib2", Role.LIBRARIAN)
        )

        self.assertEqual(
            self.client.get(
                f"{CATEGORIES}99999/"
            ).status_code,
            404,
        )