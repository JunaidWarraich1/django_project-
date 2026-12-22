import os
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase

from .forms import BookmarkForm
from .importer import parse_and_import_bookmarks
from .models import Bookmark, Tag

User = get_user_model()
VALID_ATTRIBUTE_NAME = re.compile(r"[A-Za-z_:@][-A-Za-z0-9_:.@]*")


class TemplateMarkupTests(SimpleTestCase):
    """Catches typos like a doubled quote (hx-post="...""), which browsers silently tolerate."""

    def test_every_template_has_valid_attribute_names(self):
        problems = []
        for path in sorted(Path(settings.BASE_DIR, "templates").rglob("*.html")):
            source = path.read_text(encoding="utf-8")
            # Replace Django tags with a placeholder so only the HTML itself is checked.
            source = re.sub(r"\{%.*?%\}", "X", source, flags=re.S)
            source = re.sub(r"\{\{.*?\}\}", "X", source, flags=re.S)

            class Checker(HTMLParser):
                def handle_starttag(self, tag, attrs):
                    for name, _value in attrs:
                        if not VALID_ATTRIBUTE_NAME.fullmatch(name):
                            problems.append(f"{path.name} line {self.getpos()[0]}: <{tag}> has bad attribute {name!r}")

            Checker().feed(source)
        self.assertEqual(problems, [])


class ImportIsAllOrNothingTests(TestCase):
    def test_failure_halfway_leaves_no_bookmarks_behind(self):
        user = User.objects.create_user("alice", password="T7#vq9!Lm2xR")
        html = (
            '<DL><DT><A HREF="https://example.com/1">One</A>'
            '<DT><A HREF="https://example.com/2" TAGS="boom">Two</A></DL>'
        )
        real_get_or_create = Tag.objects.get_or_create

        def fails_on_second_bookmark(*args, **kwargs):
            if kwargs.get("slug") == "boom":
                raise RuntimeError("database went away")
            return real_get_or_create(*args, **kwargs)

        with mock.patch.object(Tag.objects, "get_or_create", side_effect=fails_on_second_bookmark):
            with self.assertRaises(RuntimeError):
                parse_and_import_bookmarks(html, user)
        self.assertEqual(Bookmark.objects.count(), 0)  # bookmark "One" was rolled back too


class BookmarkFormSaveTests(TestCase):
    def test_tag_failure_does_not_leave_a_half_saved_bookmark(self):
        user = User.objects.create_user("alice", password="T7#vq9!Lm2xR")
        form = BookmarkForm(data={"url": "https://example.com", "title": "Hello", "tags_input": "boom"})
        self.assertTrue(form.is_valid())
        with mock.patch.object(Tag.objects, "get_or_create", side_effect=RuntimeError("database went away")):
            with self.assertRaises(RuntimeError):
                form.save(user=user)
        self.assertEqual(Bookmark.objects.count(), 0)


class DatabaseSettingsTests(SimpleTestCase):
    """Run settings in a fresh Python process, because they are read once at startup."""

    def read_settings(self, **env):
        base = {k: v for k, v in os.environ.items() if k not in ("DATABASE_URL", "DEBUG", "SECRET_KEY")}
        base.update(
            SECRET_KEY="x" * 60,
            ALLOWED_HOSTS="example.com",
            DJANGO_SETTINGS_MODULE="config.settings",
        )
        base.update(env)
        code = "import config.settings as s; print(s.DATABASES['default']['ENGINE'])"
        return subprocess.run(
            [sys.executable, "-c", code],
            cwd=settings.BASE_DIR,
            env=base,
            capture_output=True,
            text=True,
            timeout=60,
        )

    def test_production_refuses_to_start_without_database_url(self):
        result = self.read_settings(DEBUG="False")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DATABASE_URL is not set", result.stderr)

    def test_database_url_selects_postgresql(self):
        result = self.read_settings(DEBUG="False", DATABASE_URL="postgres://u:p@db.example.com:5432/pinmark")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "django.db.backends.postgresql")

    def test_local_development_defaults_to_sqlite(self):
        result = self.read_settings(DEBUG="True")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "django.db.backends.sqlite3")


class StaticFilesSettingsTests(TestCase):
    """The admin needs working static files in production (review round 5)."""

    def test_static_url_is_absolute_so_nested_admin_pages_find_their_files(self):
        # Django quietly adds a leading "/" when it loads settings, so check the value
        # written in config/settings.py itself, not only the one Django hands back.
        import config.settings as settings_file

        self.assertEqual(settings_file.STATIC_URL, "/static/")
        self.assertTrue(settings.STATIC_URL.startswith("/"))

    def test_admin_login_page_links_to_absolute_static_paths(self):
        response = self.client.get("/admin/login/")
        self.assertContains(response, 'href="/static/admin/css/base.css"')

    def test_whitenoise_comes_right_after_the_security_middleware(self):
        middleware = list(settings.MIDDLEWARE)
        self.assertEqual(
            middleware[middleware.index("django.middleware.security.SecurityMiddleware") + 1],
            "whitenoise.middleware.WhiteNoiseMiddleware",
        )

    def test_collectstatic_gathers_the_admin_files_into_static_root(self):
        import tempfile

        from django.core.management import call_command
        from django.test import override_settings

        with tempfile.TemporaryDirectory() as folder:
            with override_settings(STATIC_ROOT=folder):
                call_command("collectstatic", interactive=False, verbosity=0)
            self.assertTrue(Path(folder, "admin", "css", "base.css").is_file())

    def test_static_root_is_configured(self):
        self.assertTrue(settings.STATIC_ROOT)
