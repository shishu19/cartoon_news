from datetime import datetime, timezone
from app.agents.ranking_agent import rank_articles

def test_rank_articles_returns_score():
    items = [{
        "title": "RBI announces interest rate update",
        "summary": "Policy announcement",
        "category": "ECONOMY",
        "country": "India",
        "source_name": "The Hindu Business",
        "published_at": datetime.now(timezone.utc),
    }]
    result = rank_articles(items)
    assert 0 <= result[0]["importance_score"] <= 100
    assert result[0]["status"] == "RANKED"
