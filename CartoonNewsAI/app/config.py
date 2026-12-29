import os
from dotenv import load_dotenv

load_dotenv()

APP_NAME = os.getenv("APP_NAME", "CartoonNewsAI")
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing. Copy .env.example to .env and configure it.")

NEWS_FETCH_TIMEOUT = int(os.getenv("NEWS_FETCH_TIMEOUT", "20"))
MAX_ARTICLES_PER_FEED = int(os.getenv("MAX_ARTICLES_PER_FEED", "30"))
DEDUPLICATION_THRESHOLD = int(os.getenv("DEDUPLICATION_THRESHOLD", "92"))

NEWS_SOURCES = [
    {
        "name": "The Hindu National",
        "feed_url": "https://www.thehindu.com/news/national/feeder/default.rss",
        "country": "India",
        "category": "INDIA",
    },
    {
        "name": "The Hindu Business",
        "feed_url": "https://www.thehindu.com/business/feeder/default.rss",
        "country": "India",
        "category": "ECONOMY",
    },
    {
        "name": "BBC World",
        "feed_url": "https://feeds.bbci.co.uk/news/world/rss.xml",
        "country": "International",
        "category": "INTERNATIONAL",
    },
    {
        "name": "BBC Technology",
        "feed_url": "https://feeds.bbci.co.uk/news/technology/rss.xml",
        "country": "International",
        "category": "TECHNOLOGY",
    },
    {
        "name": "BBC Business",
        "feed_url": "https://feeds.bbci.co.uk/news/business/rss.xml",
        "country": "International",
        "category": "ECONOMY",
    },
]
