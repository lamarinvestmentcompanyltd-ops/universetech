from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from django.urls import reverse

from .models import Service, ServiceBooking


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", SITE_URL="http://testserver")
class ServiceBookingTests(TestCase):
    def setUp(self):
        cache.clear()
        call_command("seed_services", verbosity=0)
        self.user = get_user_model().objects.create_user("amina", "amina@example.rw", "S3cure-pass-123", first_name="Amina")
        self.client.force_login(self.user)
        self.web = Service.objects.get(slug="website-development")
        self.logo = Service.objects.get(slug="logo-design")

    def payload(self, **over):
        d = {"name": "Amina Uwase", "email": "amina@example.rw", "phone": "+250788000000", "company": "Amina Ltd",
             "preferred_date": (date.today() + timedelta(days=3)).isoformat(),
             "preferred_slot": "morning", "meeting_type": "call", "notes": "Need a site and a logo."}
        d.update(over)
        return d

    def add_to_cart(self, *services):
        for svc in services:
            self.client.post(reverse("cart_add", args=[svc.slug]))

    def test_services_page_shows_details_and_cart_buttons(self):
        r = self.client.get(reverse("services"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "What you get")
        self.assertContains(r, "See details")
        self.assertContains(r, reverse("cart_add", args=["website-development"]))
        self.assertContains(r, "Add to booking")
        self.assertNotContains(r, 'name="service"')
        self.assertContains(r, "sx-hero")                      # photo-background hero
        self.assertNotContains(r, "services-showcase")         # the old GIF is gone
        self.assertContains(r, "data-sx-tab")                  # sticky area bar
        self.assertContains(r, "data-sv-card")                 # the cart script finds every service row
        self.assertContains(r, "data-cart-form")

    def test_add_and_remove_from_cart(self):
        r = self.client.post(reverse("cart_add", args=[self.web.slug]), {"next": "book"})
        self.assertRedirects(r, reverse("book_service"))
        self.add_to_cart(self.logo)
        page = self.client.get(reverse("book_service"))
        self.assertEqual([s.pk for s in page.context["chosen"]], sorted([self.web.pk, self.logo.pk], key=lambda i: [s.pk for s in Service.objects.all()].index(i)))
        self.assertContains(page, "Your selected services")
        self.assertNotContains(page, 'type="checkbox"')
        self.client.post(reverse("cart_remove", args=[self.web.slug]), {"next": "book"})
        self.assertEqual([s.pk for s in self.client.get(reverse("book_service")).context["chosen"]], [self.logo.pk])
        r = self.client.post(reverse("cart_remove", args=[self.logo.slug]), {"next": "book"})
        self.assertRedirects(r, reverse("services"))          # last one removed: back to the catalog

    def test_cart_needs_post_and_active_service(self):
        self.assertEqual(self.client.get(reverse("cart_add", args=[self.web.slug])).status_code, 405)
        self.logo.is_active = False
        self.logo.save()
        self.assertEqual(self.client.post(reverse("cart_add", args=[self.logo.slug])).status_code, 404)

    def test_ajax_cart_returns_json_count(self):
        r = self.client.post(reverse("cart_add", args=[self.web.slug]), HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(r.json(), {"ok": True, "count": 1, "slug": self.web.slug, "in_cart": True, "error": ""})
        r = self.client.post(reverse("cart_remove", args=[self.web.slug]), HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(r.json()["count"], 0)

    def test_cart_has_a_limit(self):
        from .cart import MAX_ITEMS
        for i in range(MAX_ITEMS):
            s = Service.objects.create(category=self.web.category, name=f"Extra {i}", slug=f"extra-{i}")
            self.client.post(reverse("cart_add", args=[s.slug]))
        extra = Service.objects.create(category=self.web.category, name="One too many", slug="one-too-many")
        r = self.client.post(reverse("cart_add", args=[extra.slug]), HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(r.status_code, 409)

    def test_booking_page_without_services_goes_to_catalog(self):
        self.assertRedirects(self.client.get(reverse("book_service")), reverse("services"))

    def test_old_service_links_fill_the_cart(self):
        r = self.client.get(reverse("book_service") + "?service=logo-design")
        self.assertRedirects(r, reverse("book_service"))
        self.assertEqual([s.pk for s in self.client.get(reverse("book_service")).context["chosen"]], [self.logo.pk])

    def test_booking_requires_login_and_keeps_cart(self):
        from django.test import Client
        anon = Client()
        anon.post(reverse("cart_add", args=[self.web.slug]))
        r = anon.get(reverse("book_service"))
        self.assertRedirects(r, reverse("login") + "?next=" + reverse("book_service"), fetch_redirect_response=False)
        r = anon.post(reverse("book_service"), self.payload())
        self.assertEqual(r.status_code, 302)
        self.assertEqual(ServiceBooking.objects.count(), 0)
        # logging in brings the person back with the cart intact
        r = anon.post(reverse("login"), {"username": "amina", "password": "S3cure-pass-123", "next": reverse("book_service")})
        self.assertRedirects(r, reverse("book_service"), fetch_redirect_response=False)
        self.assertEqual([s.pk for s in anon.get(reverse("book_service")).context["chosen"]], [self.web.pk])

    def test_signup_returns_to_booking_with_cart(self):
        from django.test import Client
        anon = Client()
        anon.post(reverse("cart_add", args=[self.logo.slug]))
        page = anon.get(reverse("register") + "?next=" + reverse("book_service"))
        self.assertContains(page, 'name="next"')
        r = anon.post(reverse("register"), {"username": "newclient", "first_name": "New Client", "email": "new@example.rw",
                                            "password1": "Another-Str0ng-pass", "password2": "Another-Str0ng-pass",
                                            "next": reverse("book_service")})
        self.assertRedirects(r, reverse("book_service"), fetch_redirect_response=False)
        self.assertEqual([s.pk for s in anon.get(reverse("book_service")).context["chosen"]], [self.logo.pk])

    def test_signup_next_must_stay_on_this_site(self):
        from django.test import Client
        r = Client().post(reverse("register"), {"username": "x1", "first_name": "X", "email": "x1@example.rw",
                                                "password1": "Another-Str0ng-pass", "password2": "Another-Str0ng-pass",
                                                "next": "https://evil.example/steal"})
        self.assertRedirects(r, reverse("dashboard"), fetch_redirect_response=False)

    def test_booking_is_linked_to_the_account_and_prefilled(self):
        self.add_to_cart(self.web)
        page = self.client.get(reverse("book_service"))
        self.assertEqual(page.context["form"].initial["email"], "amina@example.rw")
        self.client.post(reverse("book_service"), self.payload())
        self.assertEqual(ServiceBooking.objects.get().user, self.user)

    def test_menu_shows_booking_count(self):
        self.assertNotContains(self.client.get(reverse("home")), "My Booking")
        self.add_to_cart(self.web, self.logo)
        self.assertContains(self.client.get(reverse("home")), "My Booking")

    def test_booking_is_saved_and_emailed(self):
        self.add_to_cart(self.web, self.logo)
        r = self.client.post(reverse("book_service"), self.payload())
        self.assertRedirects(r, reverse("book_done"))
        b = ServiceBooking.objects.get()
        self.assertEqual(b.services.count(), 2)
        self.assertTrue(b.reference.startswith("UT-B-"))
        self.assertTrue(any(b.reference in m.subject and "amina@example.rw" in m.to for m in mail.outbox))
        self.assertContains(self.client.get(reverse("book_done")), b.reference)
        self.assertEqual(len(self.client.get(reverse("services")).context["cart_ids"]), 0)   # cart is emptied after booking

    def test_rejects_past_date(self):
        self.add_to_cart(self.web)
        r = self.client.post(reverse("book_service"), self.payload(preferred_date=(date.today() - timedelta(days=1)).isoformat()))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(ServiceBooking.objects.count(), 0)

    def test_cannot_book_with_an_empty_cart(self):
        r = self.client.post(reverse("book_service"), self.payload())
        self.assertRedirects(r, reverse("services"))
        self.assertEqual(ServiceBooking.objects.count(), 0)

    def test_honeypot_and_done_without_booking(self):
        self.add_to_cart(self.web)
        self.client.post(reverse("book_service"), self.payload(website="http://spam"))
        self.assertEqual(ServiceBooking.objects.count(), 0)
        self.assertRedirects(self.client.get(reverse("book_done")), reverse("book_service"))

    def test_seed_does_not_overwrite_admin_edits(self):
        self.web.description = "My own text"
        self.web.save()
        call_command("seed_services", verbosity=0)
        self.web.refresh_from_db()
        self.assertEqual(self.web.description, "My own text")

    def test_hero_has_photo_background_and_no_gif(self):
        self.add_to_cart(self.web)          # the booking page needs at least one chosen service
        for name in ("about", "contact", "pricing", "portfolio", "quote", "book_service", "faq", "how_we_work"):
            r = self.client.get(reverse(name))
            self.assertContains(r, "sp-hero-bg", msg_prefix=name)
            self.assertNotContains(r, "services-showcase", msg_prefix=name)
        home = self.client.get(reverse("home"))
        self.assertNotContains(home, "services-showcase")
        self.assertNotContains(home, "hm-showcase")             # the "One Team" band is removed from the home page


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", SITE_URL="http://testserver")
class BookingStatusNotificationTests(TestCase):
    def setUp(self):
        cache.clear()
        call_command("seed_services", verbosity=0)
        self.user = get_user_model().objects.create_user("amina", "amina@example.rw", "S3cure-pass-123", first_name="Amina")
        self.staff = get_user_model().objects.create_superuser("boss", "boss@example.rw", "S3cure-pass-123")
        self.b = ServiceBooking.objects.create(user=self.user, name="Amina", email="amina@example.rw", phone="+250788000000",
                                               preferred_date=date.today() + timedelta(days=3))
        self.b.services.set(Service.objects.all()[:2])
        mail.outbox.clear()

    def test_each_status_change_alerts_the_client_on_the_site_and_by_email(self):
        for status, word in (("confirmed", "confirmed"), ("done", "completed"), ("cancelled", "cancelled")):
            before = self.user.notifications.count()
            self.b.status = status
            self.b.save()
            self.assertEqual(self.user.notifications.count(), before + 1, status)
            n = self.user.notifications.first()
            self.assertEqual(n.kind, "booking")
            self.assertIn(word, n.message)
            self.assertIn(self.b.reference, n.message)
            self.assertEqual(n.url, reverse("my_bookings"))
        to_client = [m for m in mail.outbox if m.to == ["amina@example.rw"]]
        self.assertEqual(len(to_client), 3)
        self.assertTrue(all(self.b.reference in m.subject for m in to_client))

    def test_no_alert_when_status_did_not_change_or_on_creation(self):
        self.b.notes = "edited"
        self.b.save()
        self.b.save()
        self.assertEqual(self.user.notifications.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_admin_actions_notify_the_client(self):
        self.client.force_login(self.staff)
        url = reverse("admin:services_servicebooking_changelist")
        for action, status in (("confirm_bookings", "confirmed"), ("complete_bookings", "done"), ("cancel_bookings", "cancelled")):
            self.client.post(url, {"action": action, "_selected_action": [self.b.pk]})
            self.b.refresh_from_db()
            self.assertEqual(self.b.status, status)
        self.assertEqual(self.user.notifications.filter(kind="booking").count(), 3)

    def test_editing_status_in_the_admin_form_notifies(self):
        self.client.force_login(self.staff)
        url = reverse("admin:services_servicebooking_change", args=[self.b.pk])
        r = self.client.post(url, {"name": self.b.name, "email": self.b.email, "phone": self.b.phone, "company": "",
                                   "services": [s.pk for s in self.b.services.all()], "preferred_date": self.b.preferred_date.isoformat(),
                                   "preferred_slot": "morning", "meeting_type": "call", "notes": "", "status": "confirmed", "staff_notes": ""})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(self.user.notifications.filter(kind="booking", message__contains="confirmed").exists())

    def test_old_booking_without_account_gets_an_email(self):
        self.b.user = None
        self.b.save()
        mail.outbox.clear()
        self.b.status = "confirmed"
        self.b.save()
        to_client = [m for m in mail.outbox if m.to == ["amina@example.rw"]]
        self.assertEqual(len(to_client), 1)

    def test_client_sees_the_status_on_the_website(self):
        self.client.force_login(self.user)
        self.b.status = "confirmed"
        self.b.save()
        page = self.client.get(reverse("my_bookings"))
        self.assertContains(page, self.b.reference)
        self.assertContains(page, "Confirmed")
        self.assertContains(self.client.get(reverse("dashboard")), self.b.reference)
        self.assertContains(self.client.get(reverse("notifications")), "confirmed")
        self.b.status = "cancelled"
        self.b.save()
        self.assertContains(self.client.get(reverse("my_bookings")), "cancelled")

    def test_my_bookings_is_private(self):
        self.assertEqual(self.client.get(reverse("my_bookings")).status_code, 302)
        other = get_user_model().objects.create_user("other", "other@example.rw", "S3cure-pass-123")
        self.client.force_login(other)
        self.assertNotContains(self.client.get(reverse("my_bookings")), self.b.reference)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", SITE_URL="http://testserver")
class BookingPipelineTests(TestCase):
    """booking -> lead -> draft proposal -> (client accepts) contract -> (client signs) project"""

    def setUp(self):
        cache.clear()
        call_command("seed_services", verbosity=0)
        self.user = get_user_model().objects.create_user("amina", "amina@example.rw", "S3cure-pass-123", first_name="Amina")
        self.staff = get_user_model().objects.create_superuser("boss", "boss@example.rw", "S3cure-pass-123")
        self.web = Service.objects.get(slug="website-development")
        self.logo = Service.objects.get(slug="logo-design")
        self.client.force_login(self.user)
        self.client.post(reverse("cart_add", args=[self.web.slug]))
        self.client.post(reverse("cart_add", args=[self.logo.slug]))
        self.client.post(reverse("book_service"), {
            "name": "Amina Uwase", "email": "amina@example.rw", "phone": "+250788000000", "company": "Amina Ltd",
            "preferred_date": (date.today() + timedelta(days=3)).isoformat(), "preferred_slot": "morning",
            "meeting_type": "call", "notes": "Need a site and a logo."})
        self.b = ServiceBooking.objects.get()

    def test_booking_creates_a_lead_in_the_sales_pipeline(self):
        from quotes.models import QuoteRequest
        lead = QuoteRequest.objects.get()
        self.assertEqual(self.b.lead, lead)
        self.assertEqual((lead.user, lead.status), (self.user, "new"))
        self.assertEqual(set(lead.services.all()), {self.web, self.logo})
        self.assertIn(self.b.reference, lead.details)
        self.assertIn("Need a site and a logo.", lead.details)

    def test_confirming_starts_a_draft_proposal_and_alerts_staff(self):
        from proposals.models import Proposal
        self.b.status = "confirmed"
        self.b.save()
        self.b.lead.refresh_from_db()
        self.assertEqual(self.b.lead.status, "contacted")
        p = Proposal.objects.get()
        self.assertEqual((p.client, p.status, p.request), (self.user, "draft", self.b.lead))
        self.assertEqual(p.phases.count(), 2)
        self.assertTrue(self.staff.notifications.filter(message__contains=p.number).exists())
        self.assertIsNone(self.b.proposal)                        # drafts stay hidden from the client
        self.assertNotContains(self.client.get(reverse("my_bookings")), p.number)

    def test_completing_does_not_create_a_second_proposal_and_alerts_staff(self):
        from proposals.models import Proposal
        self.b.status = "confirmed"
        self.b.save()
        self.b.status = "done"
        self.b.save()
        self.assertEqual(Proposal.objects.count(), 1)
        self.assertTrue(self.staff.notifications.filter(message__startswith="Consultation completed").exists())

    def test_completing_directly_also_starts_the_proposal(self):
        from proposals.models import Proposal
        self.b.status = "done"
        self.b.save()
        self.assertEqual(Proposal.objects.count(), 1)

    def test_full_journey_to_project(self):
        from contracts.services import send_contract
        from proposals import services as ps
        from projects.models import Project
        self.b.status = "confirmed"
        self.b.save()
        p = self.b.lead.proposals.get()
        for ph in p.phases.all():
            ph.amount = 100000
            ph.save()
        ps.send_proposal(p)
        page = self.client.get(reverse("my_bookings"))
        self.assertContains(page, p.number)                       # client now sees the proposal from the booking
        self.b.lead.refresh_from_db()
        self.assertEqual(self.b.lead.status, "quoted")
        contract = ps.accept(p)
        send_contract(contract)
        from contracts.services import sign_contract
        project = sign_contract(contract, "Amina Uwase", "127.0.0.1")
        self.assertEqual(Project.objects.get(), project)
        self.assertEqual(self.b.project, project)
        self.assertContains(self.client.get(reverse("my_bookings")), project.title)

    def test_cancelling_closes_the_lead_unless_a_proposal_was_sent(self):
        self.b.status = "cancelled"
        self.b.save()
        self.b.lead.refresh_from_db()
        self.assertEqual(self.b.lead.status, "lost")
        self.b.status = "confirmed"                               # reopened by mistake: lead is revived
        self.b.save()
        self.b.lead.refresh_from_db()
        self.assertEqual(self.b.lead.status, "contacted")

    def test_admin_actions_start_the_pipeline_for_bulk_confirm(self):
        from proposals.models import Proposal
        self.client.force_login(self.staff)
        self.client.post(reverse("admin:services_servicebooking_changelist"),
                         {"action": "confirm_bookings", "_selected_action": [self.b.pk]})
        self.assertEqual(Proposal.objects.count(), 1)
        page = self.client.get(reverse("admin:services_servicebooking_change", args=[self.b.pk]))
        self.assertContains(page, "Proposal UT-P-")

    def test_booking_without_account_still_gets_a_lead_and_staff_alert(self):
        old = ServiceBooking.objects.create(name="Old Client", email="old@example.rw", phone="+250788111111",
                                            preferred_date=date.today() + timedelta(days=2))
        old.services.set([self.web])
        old.status = "confirmed"
        old.save()
        self.assertIsNotNone(old.lead)
        self.assertTrue(self.staff.notifications.filter(message__contains="no client account").exists())


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", SITE_URL="http://testserver")
class AfterProposalSentTests(TestCase):
    def setUp(self):
        cache.clear()
        call_command("seed_services", verbosity=0)
        self.user = get_user_model().objects.create_user("amina", "amina@example.rw", "S3cure-pass-123", first_name="Amina")
        self.staff = get_user_model().objects.create_superuser("boss", "boss@example.rw", "S3cure-pass-123")
        b = ServiceBooking.objects.create(user=self.user, name="Amina", email="amina@example.rw", phone="+250788000000",
                                          preferred_date=date.today() + timedelta(days=3))
        b.services.set(Service.objects.filter(slug__in=["website-development", "logo-design"]))
        b.status = "confirmed"
        b.save()
        self.b, self.lead = b, b.lead
        self.p = self.lead.proposals.get()
        for ph in self.p.phases.all():
            ph.amount = 100000
            ph.save()
        from proposals import services as ps
        self.ps = ps

    def test_sending_schedules_a_follow_up_and_marks_the_lead_quoted(self):
        self.ps.send_proposal(self.p)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.status, "quoted")
        self.assertEqual(self.lead.follow_up_date, date.today() + timedelta(days=3))
        self.assertTrue(self.user.notifications.filter(kind="proposal", message__contains=self.p.title).exists())

    def test_accepting_stops_follow_up_and_signing_wins_the_lead(self):
        from contracts.services import send_contract, sign_contract
        self.ps.send_proposal(self.p)
        contract = self.ps.accept(self.p)
        self.lead.refresh_from_db()
        self.assertIsNone(self.lead.follow_up_date)
        self.assertEqual(self.lead.status, "quoted")
        send_contract(contract)
        sign_contract(contract, "Amina Uwase", "127.0.0.1")
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.status, "won")

    def test_declining_closes_the_lead(self):
        self.ps.send_proposal(self.p)
        self.ps.decline(self.p, "too expensive")
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.status, "lost")

    def test_unanswered_proposal_nudges_client_and_staff_once(self):
        from proposals.models import Proposal
        self.ps.send_proposal(self.p)
        Proposal.objects.filter(pk=self.p.pk).update(sent_at=timezone.now() - timedelta(days=5))
        call_command("send_reminders", verbosity=0)
        call_command("send_reminders", verbosity=0)                 # second run must not repeat the alerts
        self.assertEqual(self.user.notifications.filter(message__contains="waiting for your answer").count(), 1)
        self.assertEqual(self.staff.notifications.filter(message__startswith="Follow up:").count(), 1)

    def test_recently_sent_proposal_is_left_alone(self):
        self.ps.send_proposal(self.p)
        call_command("send_reminders", verbosity=0)
        self.assertFalse(self.user.notifications.filter(message__contains="waiting for your answer").exists())

    def test_expired_proposal_alerts_staff_once_and_tells_the_client(self):
        from proposals.models import Proposal
        self.ps.send_proposal(self.p)
        Proposal.objects.filter(pk=self.p.pk).update(valid_until=date.today() - timedelta(days=1))
        call_command("send_reminders", verbosity=0)
        call_command("send_reminders", verbosity=0)
        self.assertEqual(self.staff.notifications.filter(message__contains="has expired").count(), 1)
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse("proposal", args=[self.p.pk])), "This proposal has expired")
