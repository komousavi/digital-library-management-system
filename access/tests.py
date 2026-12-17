from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APITestCase

from access import services
from access.models import ResearcherAccess, Subscription, SubscriptionPlan
from library.testing import make_plan, make_researcher, make_user, subscribe

S = Subscription.Status


class PlanTests(APITestCase):
    def test_plan_covers_nothing_and_has_no_download_by_default(self):
        plan = SubscriptionPlan.objects.create(name="p", duration_days=10)
        self.assertFalse(plan.covers_all_resources)
        self.assertFalse(plan.can_download)
        self.assertTrue(plan.can_read)


class SubscriptionRuleTests(APITestCase):
    def setUp(self):
        self.user = make_user()
        self.plan = make_plan("basic", duration_days=30)

    def test_end_date_defaults_to_start_plus_duration(self):
        sub = subscribe(self.user, self.plan)
        self.assertEqual(sub.end_date - sub.start_date, timedelta(days=30))

    def test_effective_status(self):
        now = timezone.now()
        active = subscribe(self.user, self.plan)
        self.assertEqual(active.effective_status(), "active")
        self.assertEqual(active.effective_status(now + timedelta(days=31)), "expired")
        pending = Subscription.objects.create(user=self.user, plan=self.plan)
        self.assertEqual(pending.effective_status(), "pending")
        self.assertFalse(pending.is_effective())

    def test_pending_cancelled_and_expired_give_no_access(self):
        make_user("x")
        Subscription.objects.create(user=self.user, plan=self.plan, status=S.PENDING)
        Subscription.objects.create(user=self.user, plan=self.plan, status=S.CANCELLED)
        Subscription.objects.create(user=self.user, plan=self.plan, status=S.EXPIRED)
        self.assertFalse(services.has_active_subscription(self.user))

    def test_overlapping_active_subscriptions_are_rejected(self):
        subscribe(self.user, self.plan)
        with self.assertRaises(ValidationError):
            subscribe(self.user, self.plan)

    def test_cancelled_or_later_subscription_does_not_block(self):
        first = subscribe(self.user, self.plan)
        services.cancel_subscription(first)
        subscribe(self.user, self.plan)                       # fine now
        other = make_user("other")
        subscribe(other, self.plan)                           # other user fine

    def test_back_to_back_subscriptions_are_allowed(self):
        first = subscribe(self.user, self.plan)
        subscribe(self.user, self.plan, start_date=first.end_date)

    def test_end_before_start_is_rejected(self):
        with self.assertRaises(ValidationError):
            subscribe(self.user, self.plan,
                      end_date=timezone.now() - timedelta(days=1))

    def test_renew_running_subscription_extends_from_its_end(self):
        sub = subscribe(self.user, self.plan)
        old_end = sub.end_date
        renewed = services.renew_subscription(sub)
        self.assertEqual(renewed.pk, sub.pk)
        self.assertEqual(renewed.end_date, old_end + timedelta(days=30))

    def test_renew_expired_subscription_creates_a_new_one(self):
        past = timezone.now() - timedelta(days=60)
        old = subscribe(self.user, self.plan, start_date=past)
        new = services.renew_subscription(old)
        self.assertNotEqual(new.pk, old.pk)
        self.assertTrue(new.is_effective())
        self.assertEqual(Subscription.objects.filter(user=self.user).count(), 2)

    def test_renew_cancelled_subscription_creates_a_new_one(self):
        old = services.cancel_subscription(subscribe(self.user, self.plan))
        self.assertTrue(services.renew_subscription(old).is_effective())

    def test_cannot_renew_into_an_inactive_plan(self):
        sub = subscribe(self.user, self.plan)
        self.plan.is_active = False
        self.plan.save()
        with self.assertRaises(ValidationError):
            services.renew_subscription(sub)

    def test_cancel_is_immediate_and_records_time(self):
        sub = subscribe(self.user, self.plan)
        services.cancel_subscription(sub)
        self.assertFalse(services.has_active_subscription(self.user))
        self.assertIsNotNone(Subscription.objects.get(pk=sub.pk).cancelled_at)

    def test_subscription_does_not_change_the_role(self):
        role = self.user.role
        subscribe(self.user, self.plan)
        make_researcher(self.user)
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, role)

    def test_expire_command_marks_finished_entitlements(self):
        past = timezone.now() - timedelta(days=60)
        sub = subscribe(self.user, self.plan, start_date=past)
        access = make_researcher(make_user("r"), days=-1,
                                 start_date=past)
        call_command("expire_entitlements")
        sub.refresh_from_db()
        access.refresh_from_db()
        self.assertEqual(sub.status, S.EXPIRED)
        self.assertEqual(access.status, ResearcherAccess.Status.EXPIRED)


class ResearcherAccessTests(APITestCase):
    def setUp(self):
        self.user = make_user()

    def test_active_access(self):
        make_researcher(self.user)
        self.assertTrue(services.has_researcher_access(self.user))

    def test_expired_future_and_revoked_give_no_access(self):
        now = timezone.now()
        ResearcherAccess.objects.create(
            user=self.user, start_date=now - timedelta(days=10),
            end_date=now - timedelta(days=1))
        ResearcherAccess.objects.create(
            user=self.user, start_date=now + timedelta(days=1),
            end_date=now + timedelta(days=10))
        make_researcher(self.user, status=ResearcherAccess.Status.REVOKED)
        self.assertFalse(services.has_researcher_access(self.user))

    def test_revoke_is_immediate(self):
        access = make_researcher(self.user)
        services.revoke_researcher_access(access)
        self.assertFalse(services.has_researcher_access(self.user))
        self.assertIsNotNone(ResearcherAccess.objects.get(pk=access.pk).revoked_at)

    def test_renew_extends_and_restarts(self):
        access = make_researcher(self.user, days=10)
        end = access.end_date
        services.renew_researcher_access(access, 30)
        self.assertEqual(access.end_date, end + timedelta(days=30))
        past = timezone.now() - timedelta(days=100)
        old = ResearcherAccess.objects.create(
            user=make_user("o"), start_date=past,
            end_date=past + timedelta(days=10),
            status=ResearcherAccess.Status.EXPIRED)
        services.renew_researcher_access(old, 30)
        self.assertTrue(services.has_researcher_access(old.user))

    def test_revoked_access_cannot_be_renewed(self):
        access = services.revoke_researcher_access(make_researcher(self.user))
        with self.assertRaises(ValidationError):
            services.renew_researcher_access(access, 30)

    def test_guest_and_disabled_users_have_no_access(self):
        from django.contrib.auth.models import AnonymousUser
        self.assertFalse(services.has_researcher_access(AnonymousUser()))
        make_researcher(self.user)
        self.user.is_active = False
        self.user.save()
        self.assertFalse(services.has_researcher_access(self.user))


class AccessApiTests(APITestCase):
    def test_plans_are_public_and_hide_inactive_ones(self):
        make_plan("on", can_download=True)
        make_plan("off", is_active=False)
        data = self.client.get("/api/subscription-plans/").json()
        self.assertEqual([p["name"] for p in data], ["on"])
        self.assertEqual(
            sorted(data[0]),
            ["can_download", "can_read", "covers_all_resources", "description",
             "duration_days", "id", "name"])

    def test_my_endpoints_need_login(self):
        for url in ("/api/subscriptions/me/", "/api/researcher-access/me/"):
            self.assertEqual(self.client.get(url).status_code, 401, url)

    def test_my_subscription_without_any(self):
        self.client.force_authenticate(make_user())
        self.assertEqual(self.client.get("/api/subscriptions/me/").json(),
                         {"is_active": False, "subscription": None})

    def test_my_subscription_active(self):
        user = make_user()
        subscribe(user, make_plan("basic"))
        self.client.force_authenticate(user)
        data = self.client.get("/api/subscriptions/me/").json()
        self.assertTrue(data["is_active"])
        self.assertEqual(data["subscription"]["effective_status"], "active")
        self.assertEqual(data["subscription"]["plan"]["name"], "basic")

    def test_my_subscription_shows_latest_when_expired(self):
        user = make_user()
        past = timezone.now() - timedelta(days=60)
        subscribe(user, make_plan("basic"), start_date=past)
        self.client.force_authenticate(user)
        data = self.client.get("/api/subscriptions/me/").json()
        self.assertFalse(data["is_active"])
        self.assertEqual(data["subscription"]["effective_status"], "expired")

    def test_cancelled_subscription_is_reported_immediately(self):
        user = make_user()
        sub = subscribe(user, make_plan("basic"))
        self.client.force_authenticate(user)
        self.assertTrue(self.client.get("/api/subscriptions/me/").json()["is_active"])
        services.cancel_subscription(sub)
        data = self.client.get("/api/subscriptions/me/").json()
        self.assertFalse(data["is_active"])
        self.assertEqual(data["subscription"]["effective_status"], "cancelled")

    def test_my_researcher_access(self):
        user = make_user()
        self.client.force_authenticate(user)
        self.assertEqual(self.client.get("/api/researcher-access/me/").json(),
                         {"is_active": False, "access": None})
        make_researcher(user)
        data = self.client.get("/api/researcher-access/me/").json()
        self.assertTrue(data["is_active"])
        self.assertEqual(data["access"]["effective_status"], "active")

    def test_other_users_data_is_not_visible(self):
        owner, other = make_user("owner"), make_user("other")
        subscribe(owner, make_plan("basic"))
        self.client.force_authenticate(other)
        self.assertIsNone(self.client.get("/api/subscriptions/me/").json()["subscription"])
