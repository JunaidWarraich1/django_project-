from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

PASSWORD = "T7#vq9!Lm2xR"


class LoginRateLimitTests(TestCase):
    def setUp(self):
        User.objects.create_user("alice", password=PASSWORD)
        User.objects.create_user("bob", password=PASSWORD)

    def login(self, username, password):
        return self.client.post(reverse("login"), {"username": username, "password": password})

    def fail(self, times):
        for _ in range(times):
            self.login("alice", "wrong-password")

    def test_right_password_is_refused_after_five_failures(self):
        self.fail(5)
        response = self.login("alice", PASSWORD)
        self.assertEqual(response.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_four_failures_do_not_lock_and_success_resets_the_count(self):
        for _ in range(2):
            self.fail(4)
            self.assertEqual(self.login("alice", PASSWORD).status_code, 302)
            self.client.logout()

    def test_other_users_are_not_locked(self):
        self.fail(5)
        self.assertEqual(self.login("bob", PASSWORD).status_code, 302)
