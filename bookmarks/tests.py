from django.test import TestCase, Client, SimpleTestCase
from django.contrib.auth.models import User
from django.contrib.auth import get_user_model
from django.urls import reverse
from bookmarks.templatetags.bookmark_filters import highlight
from django.db.models import Q
from bookmarks.models import Bookmark, Tag, UserProfile
from bookmarks.templatetags.bookmark_filters import domain, highlight
from bookmarks.importer import parse_and_import_bookmarks


class BookmarkModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password123")

    def test_tag_auto_slug(self):
        tag = Tag.objects.create(name="Django & Python")
        self.assertEqual(tag.slug, "django-python")

    def test_bookmark_creation(self):
        bm = Bookmark.objects.create(
            user=self.user,
            url="https://example.com/test",
            title="Example Site",
            description="A test description",
            is_private=False,
        )
        self.assertEqual(str(bm), "Example Site")
        self.assertFalse(bm.is_private)

    def test_user_profile_signal(self):
        profile = UserProfile.objects.filter(user=self.user).first()
        self.assertIsNotNone(profile)
        self.assertEqual(str(profile), "testuser's profile")


class SocialFollowTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username="alice", password="password123")
        self.bob = User.objects.create_user(username="bob", password="password123")
        self.alice_profile = self.alice.profile
        self.bob_profile = self.bob.profile

    def test_follow_and_unfollow(self):
        self.assertFalse(self.alice_profile.is_following(self.bob_profile))
        self.alice_profile.follow(self.bob_profile)
        self.assertTrue(self.alice_profile.is_following(self.bob_profile))
        self.assertIn(self.alice_profile, self.bob_profile.followers.all())

        self.alice_profile.unfollow(self.bob_profile)
        self.assertFalse(self.alice_profile.is_following(self.bob_profile))
        self.assertNotIn(self.alice_profile, self.bob_profile.followers.all())

    def test_asymmetrical_relationship(self):
        self.alice_profile.follow(self.bob_profile)
        self.assertTrue(self.alice_profile.is_following(self.bob_profile))
        self.assertFalse(self.bob_profile.is_following(self.alice_profile))


class TemplateFilterTests(TestCase):
    def test_domain_filter(self):
        self.assertEqual(domain("https://www.djangoproject.com/download/"), "djangoproject.com")
        self.assertEqual(domain("http://github.com/torvalds"), "github.com")
        self.assertEqual(domain("invalid-url"), "invalid-url")

    def test_highlight_filter(self):
        raw = "Mastering Django Q Objects for Search"
        res = highlight(raw, "Django")
        self.assertIn('<mark class="bg-amber-400/20 text-amber-300 px-0.5 rounded font-medium">Django</mark>', res)

        empty_q = highlight(raw, "")
        self.assertEqual(empty_q, raw)


class HTMLImporterTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="importer_user", password="password123")

    def test_parse_netscape_html(self):
        html_content = """
        <!DOCTYPE NETSCAPE-Bookmark-file-1>
        <META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">
        <TITLE>Bookmarks</TITLE>
        <H1>Bookmarks</H1>
        <DL><p>
            <DT><H3>Dev Tools</H3>
            <DL><p>
                <DT><A HREF="https://htmx.org" ADD_DATE="1700000000" TAGS="web,htmx">HTMX Home</A>
                <DD>High power tools for HTML.
                <DT><A HREF="https://docs.python.org" ADD_DATE="1700000001">Python Docs</A>
            </DL><p>
        </DL><p>
        """
        result = parse_and_import_bookmarks(html_content, self.user, default_private=False)
        self.assertEqual(result["created"], 2)
        self.assertEqual(result["skipped"], 0)

        bm1 = Bookmark.objects.get(url="https://htmx.org", user=self.user)
        self.assertEqual(bm1.title, "HTMX Home")
        self.assertEqual(bm1.description, "High power tools for HTML.")
        self.assertTrue(bm1.tags.filter(name="htmx").exists())
        self.assertTrue(bm1.tags.filter(slug="dev-tools").exists())

        duplicate_result = parse_and_import_bookmarks(html_content, self.user, default_private=False)
        self.assertEqual(duplicate_result["created"], 0)
        self.assertEqual(duplicate_result["skipped"], 2)


class ViewAndHTMXTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="view_user", password="password123")
        self.client.login(username="view_user", password="password123")

        self.tag_python = Tag.objects.create(name="python")
        self.tag_web = Tag.objects.create(name="web")

        self.bm1 = Bookmark.objects.create(
            user=self.user,
            url="https://docs.python.org/3/",
            title="Python 3 Documentation",
            description="The official language reference.",
            is_private=False,
        )
        self.bm1.tags.add(self.tag_python)

        self.bm2 = Bookmark.objects.create(
            user=self.user,
            url="https://private-notes.local/passwords",
            title="Secret Database Vault",
            description="Encrypted keys.",
            is_private=True,
        )

    def test_search_q_objects(self):
        q_expr = Q(title__icontains="Documentation") | Q(description__icontains="Documentation")
        results = Bookmark.objects.filter(q_expr)
        self.assertEqual(results.count(), 1)
        self.assertEqual(results.first(), self.bm1)

        search_response = self.client.get(reverse("feed"), {"q": "Documentation"})
        self.assertEqual(search_response.status_code, 200)
        self.assertIn(self.bm1, search_response.context["page_obj"])

    def test_htmx_partial_response(self):
        response = self.client.get(reverse("feed"), HTTP_HX_REQUEST="true")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "bookmarks/partials/bookmark_list.html")
        self.assertTemplateNotUsed(response, "base.html")

    def test_toggle_privacy_htmx(self):
        self.assertFalse(self.bm1.is_private)
        response = self.client.post(
            reverse("bookmark_toggle_privacy", kwargs={"pk": self.bm1.pk}),
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(response.status_code, 200)
        self.bm1.refresh_from_db()
        self.assertTrue(self.bm1.is_private)
        self.assertContains(response, "Private")

    def test_bookmark_delete_htmx(self):
        response = self.client.post(
            reverse("bookmark_delete", kwargs={"pk": self.bm1.pk}),
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Bookmark.objects.filter(pk=self.bm1.pk).exists())
class HighlughtFilterTests(SimpleTestCase):
    def test_script_in_text_is_escasped(self):
        result=highlight("<img src=x onerror=alert(1)>hello","hello")
        self.assertNotIn("<img",result)
        self.assertIn("&lt;img",result)
        self.assertIn("<mark",result)
    def test_query_is_highighted(self):
        result=highlight("Learn Django","django")
        self.assertIn(">Django</mark>",result)
class LoginRedirectTests(TestCase):
    def setUp(self):
        User = get_user_model()
        User.objects.create_user(username="alice", password="StrongPass!234")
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

    def test_safe_internal_next_is_followed(self):
        # we use the login page's own address as a safe, different target
        safe_target = reverse("login")
        response = self.client.post(
            self.url + "?next=" + safe_target, self.credentials
        )
        self.assertRedirects(response, safe_target, fetch_redirect_response=False)        