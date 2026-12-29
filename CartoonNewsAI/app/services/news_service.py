from urllib.parse import urlsplit
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from app.database.db import SessionLocal
from app.database.models import NewsSource, NewsArticle

def save_articles(articles):
    saved_count = 0
    with SessionLocal() as session:
        for article in articles:
            source = session.scalar(select(NewsSource).where(NewsSource.feed_url == article["feed_url"]))
            if source is None:
                parts = urlsplit(article["feed_url"])
                source = NewsSource(
                    name=article["source_name"],
                    source_url=f"{parts.scheme}://{parts.netloc}",
                    feed_url=article["feed_url"],
                    country=article["country"],
                    category=article["category"],
                )
                session.add(source)
                session.flush()

            stmt = insert(NewsArticle).values(
                source_id=source.id,
                title=article["title"],
                normalized_title=article["normalized_title"],
                url=article["url"],
                normalized_url=article["normalized_url"],
                summary=article.get("summary", ""),
                category=article["category"],
                published_at=article.get("published_at"),
                importance_score=article["importance_score"],
                status="RANKED",
            ).on_conflict_do_nothing(
                index_elements=["normalized_url"]
            ).returning(NewsArticle.id)
            inserted_id = session.execute(stmt).scalar_one_or_none()
            if inserted_id is not None:
                saved_count += 1
        session.commit()
    return saved_count
