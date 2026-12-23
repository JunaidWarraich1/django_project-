import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings  # noqa: E402
from django.contrib.auth.models import User  # noqa: E402
from django.utils.text import slugify  # noqa: E402

from bookmarks.models import Bookmark, Tag, UserProfile  # noqa: E402


def seed():
    # The demo accounts have a password that anyone can read in this file.
    if not settings.DEBUG:
        raise SystemExit("seed_demo.py is for local development only. It does nothing unless DEBUG=True.")

    users_data = [
        ("alex", "alex@example.com", "password123"),
        ("sophia", "sophia@example.com", "password123"),
    ]

    for username, email, pwd in users_data:
        user, created = User.objects.get_or_create(username=username, defaults={"email": email})
        if created:
            user.set_password(pwd)
            user.save()

    juni = User.objects.filter(username="juni").first()
    alex = User.objects.get(username="alex")
    sophia = User.objects.get(username="sophia")

    if juni:
        juni_profile, _ = UserProfile.objects.get_or_create(user=juni)
        alex_profile, _ = UserProfile.objects.get_or_create(user=alex)
        sophia_profile, _ = UserProfile.objects.get_or_create(user=sophia)
        juni_profile.follow(alex_profile)
        juni_profile.follow(sophia_profile)
        alex_profile.follow(juni_profile)

    bookmarks_data = [
        {
            "user": alex,
            "url": "https://htmx.org/essays/",
            "title": "HTMX Essays — The Philosophy of Hypermedia",
            "description": "Essential reading for understanding why hypermedia-driven architecture outpaces SPA bloat.",
            "tags": ["htmx", "webdev", "architecture"],
            "is_private": False,
        },
        {
            "user": alex,
            "url": "https://docs.djangoproject.com/en/5.0/topics/db/queries/#complex-lookups-with-q-objects",
            "title": "Django Documentation: Complex Lookups with Q Objects",
            "description": "Official guide on combining SQL queries using bitwise OR and AND operators with Django Q objects.",
            "tags": ["django", "python", "database", "backend"],
            "is_private": False,
        },
        {
            "user": sophia,
            "url": "https://www.crummy.com/software/BeautifulSoup/bs4/doc/",
            "title": "Beautiful Soup 4 Documentation",
            "description": "Master guide for parsing HTML trees, navigating DOM nodes, and searching tags in Python.",
            "tags": ["python", "scraping", "beautifulsoup"],
            "is_private": False,
        },
        {
            "user": sophia,
            "url": "https://tailwindcss.com/docs/utility-first",
            "title": "Tailwind CSS Utility-First Fundamentals",
            "description": "Building modern interfaces without leaving your HTML markup.",
            "tags": ["css", "frontend", "tailwind"],
            "is_private": False,
        },
        {
            "user": juni if juni else alex,
            "url": "https://pinboard.in/",
            "title": "Pinboard — Anti-Social Bookmarking",
            "description": "The minimalist, fast bookmarking service that prioritizes privacy, plain HTML, and speed.",
            "tags": ["minimalism", "pinboard", "bookmarks"],
            "is_private": False,
        },
        {
            "user": juni if juni else alex,
            "url": "https://internal-docs.vault.local/secrets",
            "title": "My Private Infrastructure Keys & Notes",
            "description": "Confidential internal deployment notes. This is marked private and only visible in personal vault.",
            "tags": ["vault", "devops", "private"],
            "is_private": True,
        },
    ]

    for b_data in bookmarks_data:
        bm, created = Bookmark.objects.get_or_create(
            user=b_data["user"],
            url=b_data["url"],
            defaults={
                "title": b_data["title"],
                "description": b_data["description"],
                "is_private": b_data["is_private"],
            },
        )
        if created or not bm.tags.exists():
            for tag_name in b_data["tags"]:
                tag, _ = Tag.objects.get_or_create(slug=slugify(tag_name), defaults={"name": tag_name})
                bm.tags.add(tag)

    print("Database successfully seeded.")


if __name__ == "__main__":
    seed()
