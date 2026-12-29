from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
import requests
import feedparser

from app.config import NEWS_SOURCES, NEWS_FETCH_TIMEOUT, MAX_ARTICLES_PER_FEED

def parse_published_date(entry):
    raw = entry.get("published") or entry.get("updated")
    if not raw:
        return None
    try:
        value = parsedate_to_datetime(raw)
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None

def collect_news():
    articles = []
    for source in NEWS_SOURCES:
        try:
            response = requests.get(
                source["feed_url"],
                timeout=NEWS_FETCH_TIMEOUT,
                headers={"User-Agent": "CartoonNewsAI/0.1 (local research prototype)"},
            )
            response.raise_for_status()
            feed = feedparser.parse(response.content)
            for entry in feed.entries[:MAX_ARTICLES_PER_FEED]:
                title = (entry.get("title") or "").strip()
                url = (entry.get("link") or "").strip()
                if not title or not url:
                    continue
                articles.append({
                    "source_name": source["name"],
                    "feed_url": source["feed_url"],
                    "country": source["country"],
                    "category": source["category"],
                    "title": title,
                    "url": url,
                    "summary": entry.get("summary", ""),
                    "published_at": parse_published_date(entry),
                })
        except requests.RequestException as exc:
            print(f"[WARN] Feed unavailable: {source['name']}: {exc}")
        except Exception as exc:
            print(f"[WARN] Could not parse {source['name']}: {exc}")
    return articles
