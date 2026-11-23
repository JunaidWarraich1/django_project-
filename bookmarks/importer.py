from bs4 import BeautifulSoup
from django.utils.text import slugify
from .models import Bookmark, Tag


def parse_and_import_bookmarks(html_content, user, default_private=False):
    soup = BeautifulSoup(html_content, "html.parser")
    links = soup.find_all("a")
    created_count = 0
    skipped_count = 0

    for a in links:
        url = a.get("href", "").strip()
        if not url or not (url.startswith("http://") or url.startswith("https://")):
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

        folder = a.find_previous(["h3", "h1"])
        if folder and folder.get_text().strip() not in ("Bookmarks", "Bookmarks Bar", "Other Bookmarks"):
            folder_tag = folder.get_text().strip().lower()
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
