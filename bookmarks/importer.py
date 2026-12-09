from bs4 import BeautifulSoup
from django.db import transaction
from django.utils.text import slugify

from .models import Bookmark, Tag

MAX_IMPORT_BOOKMARKS = 1000
MAX_URL_LENGTH = Bookmark._meta.get_field("url").max_length  # 2000, the database column size
ROOT_FOLDER_NAMES = ("Bookmarks", "Bookmarks Bar", "Other Bookmarks")


def get_enclosing_folder(link):
    """Return the name of the folder (<dl> list) that really contains this link.

    In a Netscape export a folder is a heading (<h3>) followed by a <dl> list.
    The link's nearest <dl> ancestor is the folder it sits in, so a bookmark
    placed after a child folder is closed still belongs to the parent folder.
    """
    folder_list = link.find_parent("dl")
    if folder_list is None:
        return ""
    heading = folder_list.find_previous_sibling(["h3", "h1"])
    if heading is None:
        return ""
    name = heading.get_text().strip()
    return "" if name in ROOT_FOLDER_NAMES else name


@transaction.atomic  # all bookmarks are imported, or none if anything fails
def parse_and_import_bookmarks(html_content, user, default_private=False):
    html_content = html_content.replace("\x00", "")  # PostgreSQL rejects NUL characters
    soup = BeautifulSoup(html_content, "html.parser")
    links = soup.find_all("a")
    if len(links) > MAX_IMPORT_BOOKMARKS:
        raise ValueError(
            f"Too many bookmarks in one file ({len(links)}); the limit is {MAX_IMPORT_BOOKMARKS}."
        )
    created_count = 0
    skipped_count = 0

    for a in links:
        url = a.get("href", "").strip()
        if not url or len(url) > MAX_URL_LENGTH or not (url.startswith("http://") or url.startswith("https://")):
            skipped_count += 1
            continue

        if Bookmark.objects.filter(user=user, url=url).exists():
            skipped_count += 1
            continue

        title = a.get_text().strip() or url
        if len(title) > 300:
            title = title[:297] + "..."

        description = ""
        parent = a.find_parent("dt")
        if parent:
            next_node = parent.find_next_sibling()
            if next_node and next_node.name == "dd":
                text_node = next_node.find(string=True, recursive=False)
                if text_node:
                    description = str(text_node).strip()
        if not description:
            next_el = a.find_next()
            if next_el and next_el.name == "dd":
                text_node = next_el.find(string=True, recursive=False)
                if text_node:
                    description = str(text_node).strip()

        tags_raw = a.get("tags", "")
        tag_names = [t.strip() for t in tags_raw.split(",") if t.strip()]

        folder_tag = get_enclosing_folder(a).lower()
        if folder_tag and folder_tag not in [t.lower() for t in tag_names]:
            tag_names.append(folder_tag)

        bookmark = Bookmark.objects.create(
            user=user,
            url=url,
            title=title,
            description=description,
            is_private=default_private,
        )

        for name in tag_names:
            tag_slug = slugify(name)[:50]
            if tag_slug:
                tag, _ = Tag.objects.get_or_create(
                    slug=tag_slug,
                    defaults={"name": name[:50]},
                )
                bookmark.tags.add(tag)

        created_count += 1

    return {"created": created_count, "skipped": skipped_count}
