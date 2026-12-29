from app.agents.deduplication_agent import remove_duplicates

def test_remove_duplicate_urls():
    items = [
        {"normalized_url": "u1", "normalized_title": "same headline"},
        {"normalized_url": "u1", "normalized_title": "same headline"},
    ]
    assert len(remove_duplicates(items)) == 1


def test_keep_similar_headlines_from_distinct_article_urls():
    items = [
        {"normalized_url": "u1", "normalized_title": "same headline", "source_name": "Publisher A"},
        {"normalized_url": "u2", "normalized_title": "same headline", "source_name": "Publisher B"},
    ]

    assert len(remove_duplicates(items)) == 2
