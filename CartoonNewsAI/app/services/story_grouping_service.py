from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from rapidfuzz import fuzz


TITLE_SIMILARITY_THRESHOLD = 90
MAX_GROUP_AGE = timedelta(hours=72)


def _value(article, key, default=None):
    if isinstance(article, dict):
        return article.get(key, default)
    return getattr(article, key, default)


def _published_at(article):
    value = _value(article, "published_at")
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if not isinstance(value, datetime):
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _publisher(article):
    source = _value(article, "source")
    if isinstance(source, dict):
        source_url = source.get("source_url", "")
    else:
        source_url = getattr(source, "source_url", "")
    hostname = urlsplit(source_url).hostname or "unknown"
    return hostname.lower().removeprefix("www.")


def group_related_articles(articles):
    """Group likely same-event reports; this is a discovery heuristic, not verification."""
    ordered = sorted(
        articles,
        key=lambda article: _published_at(article) or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )
    groups = []

    for article in ordered:
        title = _value(article, "normalized_title", "") or _value(article, "title", "")
        published_at = _published_at(article)
        matching_group = None

        if title and published_at is not None:
            for group in groups:
                group_dates = [_published_at(item) for item in group]
                known_dates = [value for value in group_dates if value is not None]
                if not known_dates or max(known_dates + [published_at]) - min(known_dates + [published_at]) > MAX_GROUP_AGE:
                    continue
                if any(
                    fuzz.token_set_ratio(
                        title,
                        _value(item, "normalized_title", "") or _value(item, "title", ""),
                    ) >= TITLE_SIMILARITY_THRESHOLD
                    for item in group
                ):
                    matching_group = group
                    break

        if matching_group is None:
            groups.append([article])
        else:
            matching_group.append(article)

    results = []
    for group in groups:
        publishers = sorted({_publisher(article) for article in group})
        reports = sorted(
            group,
            key=lambda article: _value(article, "importance_score", 0),
            reverse=True,
        )
        results.append({
            "story_id": min(_value(article, "id", 0) for article in group),
            "headline": _value(reports[0], "title", ""),
            "report_count": len(group),
            "publisher_count": len(publishers),
            "publishers": publishers,
            "evidence_status": (
                "MULTIPLE_PUBLISHERS_FOUND" if len(publishers) > 1 else "SINGLE_PUBLISHER_ONLY"
            ),
            "grouping_basis": "Similar headlines and publication times; verify links manually.",
            "reports": [
                {
                    "id": _value(article, "id"),
                    "title": _value(article, "title", ""),
                    "url": _value(article, "url", ""),
                    "summary": _value(article, "summary", ""),
                    "source_name": _value(_value(article, "source"), "name", "Unknown source"),
                    "publisher": _publisher(article),
                    "importance_score": _value(article, "importance_score", 0),
                    "status": _value(article, "status", ""),
                    "published_at": (
                        _published_at(article).isoformat()
                        if _published_at(article) is not None else None
                    ),
                }
                for article in reports
            ],
        })

    return results