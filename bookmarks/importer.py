from bs4 import BeautifulSoup
from django.db import transaction

from .models import Bookmark, get_or_create_tag
from .tags import MAX_TAGS_PER_BOOKMARK, MAX_TAGS_PER_IMPORT, clean_tag_names

MAX_IMPORT_BOOKMARKS = 1000
MAX_URL_LENGTH = Bookmark._meta.get_field("url").max_length  # 2000, the database column size
# The browser's own top folders (Chrome, Firefox, Safari), compared in lower case.
ROOT_FOLDER_NAMES = ("bookmarks", "bookmarks bar", "other bookmarks", "bookmarks toolbar", "bookmarks menu", "favorites")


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
    return "" if name.lower() in ROOT_FOLDER_NAMES else name


@transaction.atomic  # all bookmarks are imported, or none if anything fails
def parse_and_import_bookmarks(html_content, user, default_private=True):
    html_content = html_content.replace("\x00", "")  # PostgreSQL rejects NUL characters
    soup = BeautifulSoup(html_content, "html.parser")
    links = soup.find_all("a")
    if not links:
        raise ValueError("No bookmarks were found in that file. Please upload a browser bookmarks export.")
    if len(links) > MAX_IMPORT_BOOKMARKS:
        raise ValueError(
            f"Too many bookmarks in one file ({len(links)}); the limit is {MAX_IMPORT_BOOKMARKS}."
        )
    created_count = 0
    skipped_count = 0
    tag_cache = {}  # slug -> Tag, so each distinct tag is looked up in the database only once
    tags_used = 0  # tags attached so far, checked against MAX_TAGS_PER_IMPORT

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

        # The folder name goes first so the tag limit never cuts it off.
        folder_tag = get_enclosing_folder(a).lower()
        candidate_names = ([folder_tag] if folder_tag else []) + a.get("tags", "").split(",")
        allowed = min(MAX_TAGS_PER_BOOKMARK, MAX_TAGS_PER_IMPORT - tags_used)
        tag_pairs = clean_tag_names(candidate_names, allowed)

        bookmark = Bookmark.objects.create(
            user=user,
            url=url,
            title=title,
            description=description,
            is_private=default_private,
        )

        tags = []
        for tag_slug, name in tag_pairs:
            tag = tag_cache.get(tag_slug)
            if tag is None:
                tag = get_or_create_tag(tag_slug, name)
                tag_cache[tag_slug] = tag
            tags.append(tag)
        bookmark.tags.add(*tags)
        tags_used += len(tags)

        created_count += 1

    return {"created": created_count, "skipped": skipped_count}
