from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class AccountPageTests(TestCase):
    def test_login_signup_and_reset_use_the_photo_layout(self):
        for name in ("login", "register", "password_reset"):
            self.assertContains(self.client.get(reverse(name)), "au-card", msg_prefix=name)
        self.assertContains(self.client.get(reverse("register")), "au-fields")

    def test_dashboard_and_profile_render_for_a_client(self):
        u = get_user_model().objects.create_user("amina", "amina@example.rw", "S3cret-pass-99", first_name="Amina")
        self.client.force_login(u)
        r = self.client.get(reverse("dashboard"))
        self.assertContains(r, "Hello, Amina")
        self.assertContains(r, "pd-stats")
        self.assertContains(r, "all caught up")
        self.assertContains(self.client.get(reverse("profile")), "pf-side")
        self.assertContains(self.client.get(reverse("password_change")), "au-card")
