from datetime import datetime, timezone
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

from app.agents.news_collector import collect_news
from app.agents.news_normalizer import normalize_articles
from app.agents.deduplication_agent import remove_duplicates
from app.agents.ranking_agent import rank_articles
from app.services.news_service import save_articles
from app.database.db import SessionLocal
from app.database.models import PipelineRun

class NewsState(TypedDict, total=False):
    articles: list
    raw_count: int
    normalized_count: int
    unique_count: int
    saved_count: int

def collect_node(state):
    articles = collect_news()
    return {"articles": articles, "raw_count": len(articles)}

def normalize_node(state):
    articles = normalize_articles(state["articles"])
    return {"articles": articles, "normalized_count": len(articles)}

def deduplicate_node(state):
    articles = remove_duplicates(state["articles"])
    return {"articles": articles, "unique_count": len(articles)}

def ranking_node(state):
    return {"articles": rank_articles(state["articles"])}

def persist_node(state):
    return {"saved_count": save_articles(state["articles"])}

def build_news_graph():
    graph = StateGraph(NewsState)
    graph.add_node("collect", collect_node)
    graph.add_node("normalize", normalize_node)
    graph.add_node("deduplicate", deduplicate_node)
    graph.add_node("ranking", ranking_node)
    graph.add_node("persist", persist_node)
    graph.add_edge(START, "collect")
    graph.add_edge("collect", "normalize")
    graph.add_edge("normalize", "deduplicate")
    graph.add_edge("deduplicate", "ranking")
    graph.add_edge("ranking", "persist")
    graph.add_edge("persist", END)
    return graph.compile()

news_graph = build_news_graph()

def run_news_pipeline():
    started = datetime.now(timezone.utc)
    with SessionLocal() as session:
        run = PipelineRun(status="RUNNING", started_at=started)
        session.add(run)
        session.commit()
        run_id = run.id
    try:
        result = news_graph.invoke({"articles": []})
        with SessionLocal() as session:
            run = session.get(PipelineRun, run_id)
            run.status = "SUCCESS"
            run.completed_at = datetime.now(timezone.utc)
            run.collected_count = result.get("raw_count", 0)
            run.saved_count = result.get("saved_count", 0)
            session.commit()
        return {
            "run_id": run_id, "status": "SUCCESS",
            "raw_count": result.get("raw_count", 0),
            "normalized_count": result.get("normalized_count", 0),
            "unique_count": result.get("unique_count", 0),
            "saved_count": result.get("saved_count", 0),
        }
    except Exception as exc:
        with SessionLocal() as session:
            run = session.get(PipelineRun, run_id)
            run.status = "FAILED"
            run.completed_at = datetime.now(timezone.utc)
            run.error_message = str(exc)
            session.commit()
        raise
