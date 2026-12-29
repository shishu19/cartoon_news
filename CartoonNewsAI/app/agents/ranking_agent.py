from datetime import datetime, timezone

KEYWORDS = [
    "inflation", "petrol", "diesel", "rupee", "interest rate", "rbi",
    "tax", "budget", "employment", "unemployment", "health", "education",
    "climate", "earthquake", "policy", "cyber security", "artificial intelligence"
]
CATEGORY_POINTS = {"INDIA": 20, "INTERNATIONAL": 15, "TECHNOLOGY": 16, "ECONOMY": 22}

def freshness_points(published_at):
    if not published_at:
        return 0
    if published_at.tzinfo is None:
        published_at = published_at.replace(tzinfo=timezone.utc)
    age_hours = (datetime.now(timezone.utc) - published_at).total_seconds() / 3600
    if age_hours < 0:
        return 0
    if age_hours <= 6: return 15
    if age_hours <= 24: return 12
    if age_hours <= 48: return 8
    if age_hours <= 72: return 4
    return 0

def rank_articles(articles):
    ranked = []
    for original in articles:
        article = dict(original)
        text = f"{article['title']} {article.get('summary', '')}".lower()
        impact = min(sum(1 for keyword in KEYWORDS if keyword in text) * 10, 30)
        importance = min(CATEGORY_POINTS.get(article["category"], 10), 25)
        india_relevance = 20 if article.get("country") == "India" else 10
        freshness = freshness_points(article.get("published_at"))
        # This is a configured feed-tier score, not independent verification of a publisher.
        source_quality = 10 if article.get("source_name") in {
            "The Hindu National", "The Hindu Business", "BBC World",
            "BBC Technology", "BBC Business"
        } else 0
        article["importance_score"] = min(impact + importance + india_relevance + freshness + source_quality, 100)
        article["status"] = "RANKED"
        ranked.append(article)
    return sorted(ranked, key=lambda item: item["importance_score"], reverse=True)
