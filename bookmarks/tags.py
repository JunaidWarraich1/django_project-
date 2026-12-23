from django.utils.text import slugify

MAX_TAGS_PER_BOOKMARK = 10  # most tags one bookmark can have
MAX_TAGS_PER_IMPORT = 2000  # most tags one import file can attach in total
MAX_TAG_LENGTH = 50  # the database column size of Tag.name and Tag.slug


def make_tag_slug(name):
    """Slug for a tag name. "C", "C++" and "C#" stay different, and Urdu (or any Unicode) is kept."""
    spelled_out = name.replace("+", "-plus").replace("#", "-sharp")
    return slugify(spelled_out, allow_unicode=True)[:MAX_TAG_LENGTH]


def clean_tag_names(names, limit=MAX_TAGS_PER_BOOKMARK):
    """Return at most `limit` distinct tags as (slug, name) pairs.

    Names are trimmed and compared by their slug, so "Python", "python" and
    " PYTHON " count as one tag. Blank names and names with no letters or digits
    are dropped. The loop stops as soon as `limit` tags are collected, so a huge
    list of names never causes more than `limit` database lookups later.
    """
    cleaned = {}
    if limit <= 0:
        return []
    for raw_name in names:
        # Shorten first, then make the slug, so two equal names never get two slugs.
        name = raw_name.strip().lstrip("#").strip()[:MAX_TAG_LENGTH]
        slug = make_tag_slug(name)
        if not slug or slug in cleaned:
            continue
        cleaned[slug] = name
        if len(cleaned) >= limit:
            break
    return list(cleaned.items())
