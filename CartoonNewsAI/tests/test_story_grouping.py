from datetime import datetime, timezone

from app.services.story_grouping_service import group_related_articles


def make_report(article_id, title, source_name, source_url, published_at):
    return {
        "id": article_id,
        "title": title,
        "normalized_title": title.lower(),
        "url": f"https://{source_url}/story/{article_id}",
        "summary": "Report summary",
        "importance_score": 50,
        "status": "RANKED",
        "published_at": published_at,
        "source": {"name": source_name, "source_url": f"https://{source_url}"},
    }


def test_similar_recent_reports_are_grouped_and_publishers_counted():
    today = datetime(2026, 12, 28, tzinfo=timezone.utc)
    articles = [
        make_report(1, "City council approves new clean water plan", "Publisher A", "one.example", today),
        make_report(2, "City council approves a new clean water plan", "Publisher B", "two.example", today),
    ]

    groups = group_related_articles(articles)

    assert len(groups) == 1
    assert groups[0]["report_count"] == 2
    assert groups[0]["publisher_count"] == 2
    assert groups[0]["evidence_status"] == "MULTIPLE_PUBLISHERS_FOUND"
    assert len(groups[0]["reports"]) == 2


def test_feeds_from_same_publisher_do_not_count_as_independent_publishers():
    today = datetime(2026, 12, 28, tzinfo=timezone.utc)
    articles = [
        make_report(1, "City council approves new clean water plan", "Publisher News", "publisher.example", today),
        make_report(2, "City council approves a new clean water plan", "Publisher Local", "publisher.example", today),
    ]

    groups = group_related_articles(articles)

    assert groups[0]["publisher_count"] == 1
    assert groups[0]["evidence_status"] == "SINGLE_PUBLISHER_ONLY"


def test_distant_publication_dates_are_not_grouped():
    articles = [
        make_report(1, "City council approves new clean water plan", "Publisher A", "one.example", datetime(2026, 12, 28, tzinfo=timezone.utc)),
        make_report(2, "City council approves a new clean water plan", "Publisher B", "two.example", datetime(2026, 12, 20, tzinfo=timezone.utc)),
    ]

    assert len(group_related_articles(articles)) == 2