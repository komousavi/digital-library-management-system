"""The access matrix: who may SEE, READ and DOWNLOAD what (RV-12, QA-20)."""
from datetime import timedelta

from django.contrib.auth.models import AnonymousUser
from django.utils import timezone
from rest_framework.test import APITestCase

from access import services
from access.models import Subscription
from library.models import Resource
from library.services.access_control import (
    REASON_LOGIN_REQUIRED, REASON_SUBSCRIPTION_REQUIRED, can_download_resource,
    can_read_resource, can_view_resource, check_content_access)
from library.testing import (make, make_plan, make_researcher, make_user,
                             subscribe)

A = Resource.AccessType
V = Resource.Visibility


class AccessMatrixTests(APITestCase):
    def setUp(self):
        self.guest = AnonymousUser()
        self.member = make_user("member")
        self.reader = make_user("reader")        # plan: read only
        self.full = make_user("full")            # plan: read + download
        self.researcher = make_user("researcher")
        make_researcher(self.researcher)
        subscribe(self.reader, make_plan("basic", can_read=True, can_download=False))
        subscribe(self.full, make_plan("full", can_read=True, can_download=True))

        self.free = make("free", access_type=A.PUBLIC)
        self.members_only = make("members", access_type=A.REGISTERED)
        self.paid = make("paid", access_type=A.SUBSCRIPTION)
        self.research = make("research", visibility=V.RESEARCHER,
                             access_type=A.PUBLIC)

    # -- viewing ---------------------------------------------------------
    def test_everyone_sees_every_public_book(self):
        for user in (self.guest, self.member, self.reader, self.researcher):
            for book in (self.free, self.members_only, self.paid):
                self.assertTrue(can_view_resource(user, book), (user, book))

    def test_only_researchers_see_researcher_books(self):
        for user in (self.guest, self.member, self.reader, self.full):
            self.assertFalse(can_view_resource(user, self.research))
        self.assertTrue(can_view_resource(self.researcher, self.research))

    def test_subscription_alone_does_not_show_researcher_books(self):
        self.assertFalse(can_view_resource(self.full, self.research))

    def test_draft_and_archived_are_not_viewable(self):
        for status in (Resource.Status.DRAFT, Resource.Status.ARCHIVED):
            self.assertFalse(can_view_resource(
                self.researcher, make("x" + status, status=status)))

    # -- read / download -------------------------------------------------
    def test_free_book_for_everyone(self):
        for user in (self.guest, self.member):
            self.assertTrue(can_read_resource(user, self.free))
            self.assertTrue(can_download_resource(user, self.free))

    def test_registered_book_needs_login(self):
        self.assertEqual(check_content_access(self.guest, self.members_only, "read"),
                         (False, REASON_LOGIN_REQUIRED))
        self.assertTrue(can_read_resource(self.member, self.members_only))

    def test_subscription_book_for_guest_and_member(self):
        self.assertEqual(check_content_access(self.guest, self.paid, "read"),
                         (False, REASON_LOGIN_REQUIRED))
        self.assertEqual(check_content_access(self.member, self.paid, "read"),
                         (False, REASON_SUBSCRIPTION_REQUIRED))

    def test_plan_features_are_independent(self):
        self.assertTrue(can_read_resource(self.reader, self.paid))
        self.assertFalse(can_download_resource(self.reader, self.paid))
        self.assertTrue(can_read_resource(self.full, self.paid))
        self.assertTrue(can_download_resource(self.full, self.paid))

    def test_researcher_without_subscription_cannot_read_paid_book(self):
        self.assertFalse(can_read_resource(self.researcher, self.paid))

    def test_subscriber_and_researcher_checked_independently(self):
        both = make_user("both")
        make_researcher(both)
        subscribe(both, make_plan("p2", can_read=True, can_download=False))
        research_paid = make("rp", visibility=V.RESEARCHER, access_type=A.SUBSCRIPTION)
        self.assertTrue(can_view_resource(both, research_paid))
        self.assertTrue(can_read_resource(both, research_paid))
        self.assertFalse(can_download_resource(both, research_paid))

    def test_plan_with_selected_resources_covers_only_them(self):
        user = make_user("picky")
        plan = make_plan("picky", covers_all_resources=False)
        plan.resources.add(self.paid)
        subscribe(user, plan)
        other = make("other paid", access_type=A.SUBSCRIPTION)
        self.assertTrue(can_read_resource(user, self.paid))
        self.assertFalse(can_read_resource(user, other))

    def test_plan_covers_nothing_by_default(self):
        user = make_user("nothing")
        subscribe(user, make_plan("empty", covers_all_resources=False))
        self.assertFalse(can_read_resource(user, self.paid))

    def test_inactive_plan_gives_no_access(self):
        user = make_user("oldplan")
        subscribe(user, make_plan("dead", is_active=False))
        self.assertFalse(can_read_resource(user, self.paid))

    # -- immediate effect ------------------------------------------------
    def test_expired_subscription_stops_access_without_any_cron_job(self):
        user = make_user("late")
        past = timezone.now() - timedelta(days=60)
        subscribe(user, make_plan("old"), start_date=past)   # ended 30 days ago
        self.assertFalse(can_read_resource(user, self.paid))

    def test_cancel_takes_effect_on_the_next_check(self):
        sub = Subscription.objects.get(user=self.reader)
        self.assertTrue(can_read_resource(self.reader, self.paid))
        services.cancel_subscription(sub)
        self.assertFalse(can_read_resource(self.reader, self.paid))

    def test_revoking_researcher_access_takes_effect_immediately(self):
        access = self.researcher.researcher_accesses.get()
        self.assertTrue(can_view_resource(self.researcher, self.research))
        services.revoke_researcher_access(access)
        self.assertFalse(can_view_resource(self.researcher, self.research))

    def test_disabled_account_has_no_entitlements(self):
        self.full.is_active = False
        self.full.save()
        self.assertFalse(can_read_resource(self.full, self.paid))


class DetailApiTests(APITestCase):
    def url(self, book):
        return f"/api/resources/{book.pk}/"

    def test_guest_can_open_details_with_reasons(self):
        book = make("paid", access_type=A.SUBSCRIPTION, description="about",
                    keywords="تاریخ، ایران, قاجار", file_type="pdf", language="fa")
        data = self.client.get(self.url(book)).json()
        self.assertEqual(data["title"], "paid")
        self.assertEqual(data["description"], "about")
        self.assertEqual(data["keywords"], ["تاریخ", "ایران", "قاجار"])
        self.assertEqual(data["file_type"], "pdf")
        self.assertFalse(data["can_read"])
        self.assertEqual(data["can_read_reason"], "login_required")
        self.assertEqual(data["can_download_reason"], "login_required")

    def test_member_gets_subscription_required(self):
        book = make("paid", access_type=A.SUBSCRIPTION)
        self.client.force_authenticate(make_user())
        data = self.client.get(self.url(book)).json()
        self.assertEqual(data["can_read_reason"], "subscription_required")

    def test_subscriber_with_read_only_plan(self):
        book = make("paid", access_type=A.SUBSCRIPTION)
        user = make_user()
        subscribe(user, make_plan("basic", can_download=False))
        self.client.force_authenticate(user)
        data = self.client.get(self.url(book)).json()
        self.assertTrue(data["can_read"])
        self.assertIsNone(data["can_read_reason"])
        self.assertFalse(data["can_download"])
        self.assertEqual(data["can_download_reason"], "subscription_required")

    def test_free_book_can_be_read_and_downloaded_by_guest(self):
        data = self.client.get(self.url(make("free"))).json()
        self.assertTrue(data["can_read"] and data["can_download"])

    def test_researcher_book_is_404_for_non_researchers(self):
        book = make("r", visibility=V.RESEARCHER)
        self.assertEqual(self.client.get(self.url(book)).status_code, 404)
        self.client.force_authenticate(make_user())
        self.assertEqual(self.client.get(self.url(book)).status_code, 404)

    def test_researcher_can_open_researcher_book(self):
        book = make("r", visibility=V.RESEARCHER)
        user = make_user()
        make_researcher(user)
        self.client.force_authenticate(user)
        self.assertEqual(self.client.get(self.url(book)).status_code, 200)

    def test_draft_and_archived_are_404(self):
        for status in (Resource.Status.DRAFT, Resource.Status.ARCHIVED):
            self.assertEqual(
                self.client.get(self.url(make("x", status=status))).status_code, 404)

    def test_unknown_id_is_404_with_same_message_as_hidden(self):
        hidden = self.client.get(self.url(make("r", visibility=V.RESEARCHER)))
        missing = self.client.get("/api/resources/99999/")
        self.assertEqual(hidden.json(), missing.json())

    def test_non_numeric_id_is_404(self):
        self.assertEqual(self.client.get("/api/resources/abc/").status_code, 404)

    def test_details_do_not_expose_status(self):
        data = self.client.get(self.url(make("x"))).json()
        self.assertNotIn("status", data)
