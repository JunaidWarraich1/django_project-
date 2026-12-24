"""Each test here fails if one security rule is removed."""
import os
import subprocess
import sys

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, SimpleTestCase, TestCase
from django.urls import reverse

from .forms import RegisterForm
from .importer import parse_and_import_bookmarks
from .models import Bookmark, Tag
from .templatetags.bookmark_filters import highlight

PASSWORD = "T7#vq9!Lm2xR"
ATTACK = "<img src=x onerror=alert(1)>"


class SignedInOnlyAndMethodTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", password=PASSWORD)
        self.bookmark = Bookmark.objects.create(user=self.user, url="https://e.com", title="t")
        User.objects.create_user("bob", password=PASSWORD)

    def test_anonymous_visitors_are_sent_to_login(self):
        pk = [self.bookmark.pk]
        for method, url in (
            ("get", reverse("my_bookmarks")),
            ("post", reverse("bookmark_create")),
            ("post", reverse("bookmark_toggle_privacy", args=pk)),
            ("post", reverse("bookmark_delete", args=pk)),
            ("post", reverse("toggle_follow", args=["bob"])),
            ("get", reverse("import_bookmarks")),
        ):
            response = getattr(self.client, method)(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertTrue(response["Location"].startswith(reverse("login")), url)

    def test_get_can_never_create_delete_or_follow(self):
        self.client.force_login(self.user)
        for url in (
            reverse("bookmark_create"),
            reverse("bookmark_delete", args=[self.bookmark.pk]),
            reverse("toggle_follow", args=["bob"]),
        ):
            self.assertEqual(self.client.get(url).status_code, 405, url)
        self.assertTrue(Bookmark.objects.filter(pk=self.bookmark.pk).exists())
        self.assertFalse(self.user.profile.following.exists())

    def test_post_without_csrf_token_is_refused(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        response = client.post(reverse("bookmark_delete", args=[self.bookmark.pk]))
        self.assertEqual(response.status_code, 403)

    def test_pages_cannot_be_put_in_a_frame(self):
        self.assertEqual(self.client.get(reverse("feed"))["X-Frame-Options"], "DENY")

    def test_nobody_can_follow_themselves(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("toggle_follow", args=["alice"]))
        self.assertEqual(response.status_code, 403)
        self.user.profile.follow(self.user.profile)
        self.assertFalse(self.user.profile.following.exists())

    def test_nul_character_in_follow_url_is_a_404(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post("/u/a%00b/follow/").status_code, 404)


class PrivacyFilterTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password=PASSWORD)
        self.bob = User.objects.create_user("bob", password=PASSWORD)
        self.add(self.alice, "alice-open", False, "alicetag")
        self.add(self.alice, "alice-hidden", True, "alicehidden")
        self.add(self.bob, "bob-hidden", True, "bobsecret")

    def add(self, user, title, private, tag):
        bookmark = Bookmark.objects.create(user=user, url=f"https://e.com/{title}", title=title, is_private=private)
        bookmark.tags.add(Tag.objects.create(name=tag))

    def test_popular_tags_come_only_from_public_bookmarks(self):
        response = self.client.get(reverse("feed"))
        self.assertContains(response, "alicetag")
        self.assertNotContains(response, "alicehidden")
        self.assertNotContains(response, "bobsecret")

    def test_your_tags_are_only_your_own(self):
        self.client.force_login(self.alice)
        self.assertNotContains(self.client.get(reverse("my_bookmarks")), "bobsecret")

    def test_private_and_public_filters(self):
        self.client.force_login(self.alice)
        for choice, shown, hidden in (("private", "alice-hidden", "alice-open"), ("public", "alice-open", "alice-hidden")):
            response = self.client.get(reverse("my_bookmarks"), {"privacy": choice})
            titles = [bookmark.title for bookmark in response.context["page_obj"]]
            self.assertIn(shown, titles)
            self.assertNotIn(hidden, titles)


class EscapingTests(TestCase):
    def test_title_description_tag_and_search_box_are_escaped(self):
        user = User.objects.create_user("alice", password=PASSWORD)
        bookmark = Bookmark.objects.create(
            user=user, url="https://e.com", title=f"T {ATTACK}", description=f"D {ATTACK}"
        )
        bookmark.tags.add(Tag.objects.create(name=ATTACK, slug="attack"))
        self.assertNotContains(self.client.get(reverse("feed")), "<img src=x")
        self.assertNotContains(self.client.get(reverse("feed"), {"q": '"><img src=x>'}), "<img src=x")

    def test_highlight_escapes_the_match_and_treats_the_query_as_plain_text(self):
        self.assertNotIn("<script>", str(highlight("a <script> b", "<script>")))
        self.assertNotIn("<mark", str(highlight("abc", "a.c")))
        self.assertEqual(str(highlight("(x", "(")).count("<mark"), 1)

    def test_bookmark_links_use_noopener(self):
        user = User.objects.create_user("alice", password=PASSWORD)
        Bookmark.objects.create(user=user, url="https://e.com", title="t")
        html = self.client.get(reverse("feed")).content.decode()
        self.assertEqual(html.count('target="_blank"'), html.count('rel="noopener noreferrer"'))


class RegistrationRuleTests(SimpleTestCase):
    databases = {"default"}

    def errors(self, password, confirm=None):
        form = RegisterForm(data={"username": "newuser", "password": password, "password_confirm": confirm or password})
        form.is_valid()
        return form.errors.as_text()

    def test_each_password_rule(self):
        self.assertIn("too short", self.errors("Q7#v!"))
        self.assertIn("entirely numeric", self.errors("8403917265"))
        self.assertIn("do not match", self.errors(PASSWORD, PASSWORD + "x"))


class ImportAndRedirectTests(TestCase):
    def test_long_titles_are_cut_to_the_column_size(self):
        user = User.objects.create_user("alice", password=PASSWORD)
        parse_and_import_bookmarks('<DL><DT><A HREF="https://e.com">' + "x" * 500 + "</A></DL>", user)
        self.assertEqual(len(Bookmark.objects.get().title), 300)

    def test_https_login_does_not_redirect_to_plain_http(self):
        User.objects.create_user("alice", password=PASSWORD)
        response = self.client.post(
            reverse("login") + "?next=http://testserver/my-bookmarks/",
            {"username": "alice", "password": PASSWORD},
            secure=True,
        )
        self.assertEqual(response["Location"], reverse("feed"))

    def test_manual_form_refuses_ftp_links(self):
        self.client.force_login(User.objects.create_user("alice", password=PASSWORD))
        self.client.post(reverse("bookmark_create"), {"url": "ftp://e.com/f", "title": "t"})
        self.assertFalse(Bookmark.objects.exists())

    def test_unexpected_import_errors_are_logged_and_hidden(self):
        from unittest import mock

        self.client.force_login(User.objects.create_user("alice", password=PASSWORD))
        upload = SimpleUploadedFile("b.html", b"<a href='https://e.com'>x</a>")
        with mock.patch("bookmarks.views.parse_and_import_bookmarks", side_effect=RuntimeError("boom-detail")):
            with self.assertLogs("bookmarks.views", level="ERROR"):
                response = self.client.post(reverse("import_bookmarks"), {"html_file": upload})
        self.assertContains(response, "Could not read that file")
        self.assertNotContains(response, "boom-detail")


class SettingsGuardTests(SimpleTestCase):
    """Settings are read once, so each case starts a fresh Python process without a .env file."""

    def read(self, **env):
        keys = ("DEBUG", "SECRET_KEY", "DATABASE_URL", "ALLOWED_HOSTS")
        clean = {k: v for k, v in os.environ.items() if k not in keys}
        clean.update(env)
        code = (
            "import dotenv; dotenv.load_dotenv = lambda *a, **k: None\n"
            "import config.settings as s\n"
            "names = ['DEBUG','SECURE_SSL_REDIRECT','SESSION_COOKIE_SECURE','CSRF_COOKIE_SECURE',"
            "'SECURE_HSTS_SECONDS','SECURE_HSTS_INCLUDE_SUBDOMAINS','SECURE_HSTS_PRELOAD',"
            "'SECURE_CONTENT_TYPE_NOSNIFF','SECURE_PROXY_SSL_HEADER']\n"
            "print([getattr(s, n, None) for n in names])"
        )
        return subprocess.run(
            [sys.executable, "-c", code], cwd=settings.BASE_DIR, env=clean, capture_output=True, text=True, timeout=60
        )

    def test_secret_key_is_required(self):
        result = self.read(DATABASE_URL="postgres://u:p@db.example.com/x")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SECRET_KEY is not set", result.stderr)

    def test_weak_or_placeholder_secret_key_is_refused_in_production(self):
        for weak in ("change-me-to-a-long-random-string", "django-insecure-" + "a" * 60, "k" * 49):
            with self.subTest(secret_key=weak):
                result = self.read(SECRET_KEY=weak, DATABASE_URL="postgres://u:p@db.example.com/x")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("SECRET_KEY is too weak", result.stderr)

    def test_fifty_random_characters_are_enough_in_production(self):
        result = self.read(SECRET_KEY="k" * 50, DATABASE_URL="postgres://u:p@db.example.com/x")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_short_secret_key_is_still_fine_for_local_development(self):
        result = self.read(DEBUG="True", SECRET_KEY="short")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_production_is_the_default_and_is_hardened(self):
        result = self.read(SECRET_KEY="k" * 60, DATABASE_URL="postgres://u:p@db.example.com/x")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = [False, True, True, True, 31536000, True, True, True, ("HTTP_X_FORWARDED_PROTO", "https")]
        self.assertEqual(result.stdout.strip(), str(expected))
