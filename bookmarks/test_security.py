from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .importer import MAX_IMPORT_BOOKMARKS, parse_and_import_bookmarks
from .models import Bookmark

User = get_user_model()


class SearchXssTests(TestCase):
    def test_malicious_title_is_escaped_in_search_results(self):
        user = User.objects.create_user("mallory", password="StrongPass!234")
        Bookmark.objects.create(
            user=user,
            url="https://example.com",
            title='<img src=x onerror=alert(1)> payload',
            is_private=False,
        )
        response = self.client.get(reverse("feed"), {"q": "payload"})
        self.assertNotContains(response, "<img src=x")
        self.assertContains(response, "&lt;img")


class LoginRedirectSecurityTests(TestCase):
    def setUp(self):
        User.objects.create_user("alice", password="StrongPass!234")
        self.url = reverse("login")
        self.credentials = {"username": "alice", "password": "StrongPass!234"}

    def test_external_next_is_ignored(self):
        response = self.client.post(
            self.url + "?next=https://example.invalid/landing", self.credentials
        )
        self.assertRedirects(response, reverse("feed"), fetch_redirect_response=False)

    def test_protocol_relative_next_is_ignored(self):
        response = self.client.post(
            self.url + "?next=//example.invalid/landing", self.credentials
        )
        self.assertRedirects(response, reverse("feed"), fetch_redirect_response=False)

    def test_internal_next_is_followed(self):
        target = reverse("my_bookmarks")
        response = self.client.post(self.url + "?next=" + target, self.credentials)
        self.assertRedirects(response, target, fetch_redirect_response=False)


class RegistrationPasswordTests(TestCase):
    def post_register(self, password):
        return self.client.post(
            reverse("register"),
            {
                "username": "newuser",
                "email": "new@example.com",
                "password": password,
                "password_confirm": password,
            },
        )

    def test_numeric_password_is_rejected(self):
        response = self.post_register("123456")
        self.assertEqual(response.status_code, 200)  # form shown again with errors
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_common_password_is_rejected(self):
        self.post_register("password123")
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_password_too_similar_to_username_is_rejected(self):
        self.post_register("newuser1")
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_strong_password_is_accepted(self):
        response = self.post_register("T7#vq9!Lm2xR")
        self.assertRedirects(response, reverse("feed"), fetch_redirect_response=False)
        self.assertTrue(User.objects.filter(username="newuser").exists())


class LogoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", password="StrongPass!234")
        self.client.force_login(self.user)

    def test_get_logout_is_not_allowed_and_keeps_session(self):
        response = self.client.get(reverse("logout"))
        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)

    def test_post_logout_logs_out(self):
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("feed"), fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_form_in_page_uses_post_with_csrf_token(self):
        response = self.client.get(reverse("feed"))
        self.assertContains(response, 'method="post" action="/logout/"')
        self.assertContains(response, "csrfmiddlewaretoken")


class OwnershipAndPrivacyTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", password="StrongPass!234")
        self.other = User.objects.create_user("other", password="StrongPass!234")
        self.private = Bookmark.objects.create(
            user=self.owner, url="https://example.com/private", title="Secret", is_private=True
        )
        self.public = Bookmark.objects.create(
            user=self.owner, url="https://example.com/public", title="Open", is_private=False
        )

    def test_other_user_cannot_delete_or_toggle(self):
        self.client.force_login(self.other)
        for name in ("bookmark_delete", "bookmark_toggle_privacy"):
            response = self.client.post(reverse(name, args=[self.public.pk]))
            self.assertEqual(response.status_code, 404)
        self.assertTrue(Bookmark.objects.filter(pk=self.public.pk).exists())
        self.public.refresh_from_db()
        self.assertFalse(self.public.is_private)

    def test_private_bookmark_hidden_from_feed_and_profile(self):
        for url in (reverse("feed"), reverse("user_profile", args=["owner"])):
            response = self.client.get(url)
            self.assertNotContains(response, "Secret")

    def test_following_feed_shows_only_public_bookmarks_of_followed_users(self):
        self.other.profile.follow(self.owner.profile)
        self.client.force_login(self.other)
        response = self.client.get(reverse("feed"), {"tab": "following"})
        self.assertContains(response, "Open")
        self.assertNotContains(response, "Secret")


NESTED_HTML = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<DL><p>
  <DT><H3>Parent</H3>
  <DL><p>
    <DT><A HREF="https://example.com/before-child">Before child</A>
    <DT><H3>Child</H3>
    <DL><p>
      <DT><A HREF="https://example.com/in-child">In child</A>
    </DL><p>
    <DT><A HREF="https://example.com/after-child">After child</A>
  </DL><p>
  <DT><A HREF="https://example.com/top-level">Top level</A>
</DL><p>
"""


class NestedFolderImportTests(TestCase):
    def test_bookmarks_get_the_enclosing_folder_tag(self):
        user = User.objects.create_user("alice", password="StrongPass!234")
        parse_and_import_bookmarks(NESTED_HTML, user)

        def tags(url):
            return set(Bookmark.objects.get(url=url).tags.values_list("slug", flat=True))

        self.assertEqual(tags("https://example.com/before-child"), {"parent"})
        self.assertEqual(tags("https://example.com/in-child"), {"child"})
        self.assertEqual(tags("https://example.com/after-child"), {"parent"})
        self.assertEqual(tags("https://example.com/top-level"), set())


class ImportLimitTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", password="StrongPass!234")
        self.client.force_login(self.user)

    def test_too_many_bookmarks_raises(self):
        html = "".join(
            f'<DT><A HREF="https://example.com/{i}">x</A>'
            for i in range(MAX_IMPORT_BOOKMARKS + 1)
        )
        with self.assertRaises(ValueError):
            parse_and_import_bookmarks(html, self.user)
        self.assertEqual(Bookmark.objects.count(), 0)

    def test_oversized_file_is_rejected_by_form(self):
        big = SimpleUploadedFile("big.html", b"a" * (2 * 1024 * 1024 + 1), content_type="text/html")
        response = self.client.post(reverse("import_bookmarks"), {"html_file": big})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "too large")
        self.assertEqual(Bookmark.objects.count(), 0)
