from django.utils.text import slugify

MAX_TAGS_PER_BOOKMARK = 10  # most tags one bookmark can have
MAX_TAGS_PER_IMPORT = 2000  # most tags one import file can attach in total
MAX_TAG_LENGTH = 50  # the database column size of Tag.name and Tag.slug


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
        name = raw_name.strip()
        slug = slugify(name)[:MAX_TAG_LENGTH]
        if not slug or slug in cleaned:
            continue
        cleaned[slug] = name[:MAX_TAG_LENGTH]
        if len(cleaned) >= limit:
            break
    return list(cleaned.items())
