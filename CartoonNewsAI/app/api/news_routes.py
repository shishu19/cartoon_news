from datetime import datetime, timedelta, timezone
from flask import Blueprint, jsonify, request
from sqlalchemy import select, desc
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload, selectinload
from app.database.db import SessionLocal
from app.database.models import ClaimEvidence, ClaimReview, NewsArticle, ScriptDraft, StoryboardScene
from app.services.claim_review_service import (
    apply_claim_assessment,
    validate_claim_text,
    validate_evidence,
)
from app.services.editorial_review_service import select_article_for_script
from app.services.script_draft_service import build_grounded_hindi_draft, validate_script_approval
from app.services.story_grouping_service import group_related_articles
from app.services.storyboard_service import build_default_storyboard, validate_scene_update
from app.workflows.news_pipeline import run_news_pipeline

news_bp = Blueprint("news", __name__, url_prefix="/api")


def serialize_claim(claim):
    return {
        "id": claim.id,
        "article_id": claim.article_id,
        "claim_text": claim.claim_text,
        "assessment": claim.assessment,
        "reviewer_notes": claim.reviewer_notes,
        "created_at": claim.created_at.isoformat(),
        "updated_at": claim.updated_at.isoformat(),
        "evidence": [
            {
                "id": item.id,
                "publisher": item.publisher,
                "url": item.url,
                "relationship": item.evidence_relationship,
                "notes": item.notes,
                "added_at": item.added_at.isoformat(),
            }
            for item in claim.evidence
        ],
    }


def serialize_script_draft(draft):
    return {
        "id": draft.id,
        "article_id": draft.article_id,
        "draft_text": draft.draft_text,
        "status": draft.status,
        "reviewer_notes": draft.reviewer_notes,
        "created_at": draft.created_at.isoformat(),
        "updated_at": draft.updated_at.isoformat(),
    }


def serialize_storyboard_scene(scene):
    return {
        "id": scene.id,
        "draft_id": scene.draft_id,
        "scene_number": scene.scene_number,
        "scene_type": scene.scene_type,
        "narration_hindi": scene.narration_hindi,
        "visual_direction": scene.visual_direction,
        "duration_seconds": scene.duration_seconds,
        "status": scene.status,
        "created_at": scene.created_at.isoformat(),
        "updated_at": scene.updated_at.isoformat(),
    }


@news_bp.post("/pipeline/run")
def execute_pipeline():
    result = run_news_pipeline()
    return jsonify(result), 200


@news_bp.get("/news")
def get_news():
    category = request.args.get("category")
    limit = max(1, min(request.args.get("limit", default=20, type=int), 100))
    with SessionLocal() as session:
        query = select(NewsArticle).options(joinedload(NewsArticle.source)).order_by(desc(NewsArticle.importance_score))
        if category:
            query = query.where(NewsArticle.category == category.upper())
        articles = session.scalars(query.limit(limit)).all()
        result = [{
            "id": a.id, "title": a.title, "url": a.url,
            "summary": a.summary, "category": a.category,
            "source_name": a.source.name,
            "importance_score": a.importance_score, "status": a.status,
            "published_at": a.published_at.isoformat() if a.published_at else None,
        } for a in articles]
    return jsonify({"count": len(result), "articles": result})


@news_bp.get("/news/review-queue")
def get_review_queue():
    limit = max(1, min(request.args.get("limit", default=20, type=int), 100))
    with SessionLocal() as session:
        query = (
            select(NewsArticle)
            .options(joinedload(NewsArticle.source))
            .where(NewsArticle.status == "RANKED")
            .order_by(desc(NewsArticle.importance_score))
            .limit(limit)
        )
        articles = session.scalars(query).all()
        result = [{
            "id": a.id,
            "title": a.title,
            "url": a.url,
            "summary": a.summary,
            "category": a.category,
            "source_name": a.source.name,
            "importance_score": a.importance_score,
            "status": a.status,
            "published_at": a.published_at.isoformat() if a.published_at else None,
        } for a in articles]
    return jsonify({"count": len(result), "articles": result})


@news_bp.get("/news/stories")
def get_grouped_stories():
    days = max(1, min(request.args.get("days", default=3, type=int), 7))
    limit = max(1, min(request.args.get("limit", default=20, type=int), 100))
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    with SessionLocal() as session:
        query = (
            select(NewsArticle)
            .options(joinedload(NewsArticle.source))
            .where(NewsArticle.published_at >= cutoff)
            .order_by(desc(NewsArticle.published_at))
            .limit(500)
        )
        articles = session.scalars(query).all()

    groups = group_related_articles(articles)
    groups.sort(
        key=lambda group: max(
            (report["importance_score"] for report in group["reports"]),
            default=0,
        ),
        reverse=True,
    )
    return jsonify({
        "count": min(len(groups), limit),
        "days": days,
        "note": "Publisher coverage is not proof of truth. Check the linked reports and primary evidence.",
        "stories": groups[:limit],
    })


@news_bp.post("/news/<int:article_id>/claims")
def create_claim_review(article_id):
    payload = request.get_json(silent=True)
    try:
        claim_text = validate_claim_text(payload.get("claim_text") if isinstance(payload, dict) else None)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    with SessionLocal() as session:
        article = session.get(NewsArticle, article_id)
        if article is None:
            return jsonify({"error": "Article not found"}), 404
        claim = ClaimReview(article_id=article_id, claim_text=claim_text)
        session.add(claim)
        session.commit()
        session.refresh(claim)
        result = serialize_claim(claim)
    return jsonify(result), 201


@news_bp.get("/news/<int:article_id>/claims")
def get_article_claim_reviews(article_id):
    with SessionLocal() as session:
        if session.get(NewsArticle, article_id) is None:
            return jsonify({"error": "Article not found"}), 404
        claims = session.scalars(
            select(ClaimReview)
            .options(selectinload(ClaimReview.evidence))
            .where(ClaimReview.article_id == article_id)
            .order_by(ClaimReview.id)
        ).all()
        result = [serialize_claim(claim) for claim in claims]
    return jsonify({"count": len(result), "claims": result})


@news_bp.post("/claims/<int:claim_id>/evidence")
def add_claim_evidence(claim_id):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON request body is required"}), 400
    try:
        evidence_data = validate_evidence(
            publisher=payload.get("publisher"),
            url=payload.get("url"),
            relationship=payload.get("relationship"),
            notes=payload.get("notes"),
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    with SessionLocal() as session:
        claim = session.scalar(
            select(ClaimReview)
            .options(selectinload(ClaimReview.evidence))
            .where(ClaimReview.id == claim_id)
        )
        if claim is None:
            return jsonify({"error": "Claim review not found"}), 404
        evidence = ClaimEvidence(claim_id=claim_id, **{
            "publisher": evidence_data["publisher"],
            "url": evidence_data["url"],
            "evidence_relationship": evidence_data["relationship"],
            "notes": evidence_data["notes"],
        })
        session.add(evidence)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            return jsonify({"error": "This evidence URL is already attached to the claim"}), 409
        session.refresh(claim)
        result = serialize_claim(claim)
    return jsonify(result), 201


@news_bp.patch("/claims/<int:claim_id>/assessment")
def assess_claim_review(claim_id):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON request body is required"}), 400

    with SessionLocal() as session:
        claim = session.scalar(
            select(ClaimReview)
            .options(selectinload(ClaimReview.evidence))
            .where(ClaimReview.id == claim_id)
        )
        if claim is None:
            return jsonify({"error": "Claim review not found"}), 404
        try:
            apply_claim_assessment(
                claim,
                payload.get("assessment"),
                payload.get("reviewer_notes"),
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except RuntimeError as exc:
            return jsonify({"error": str(exc)}), 409
        session.commit()
        session.refresh(claim)
        result = serialize_claim(claim)
    return jsonify(result), 200


@news_bp.post("/news/<int:article_id>/selection")
def update_article_selection(article_id):
    payload = request.get_json(silent=True)
    action = payload.get("action") if isinstance(payload, dict) else None
    if not isinstance(action, str) or action.upper() not in {"SELECT", "SKIP"}:
        return jsonify({"error": "action must be SELECT or SKIP"}), 400

    with SessionLocal() as session:
        article = session.get(NewsArticle, article_id)
        if article is None:
            return jsonify({"error": "Article not found"}), 404
        try:
            status = select_article_for_script(article, action)
        except RuntimeError as exc:
            return jsonify({"error": str(exc)}), 409
        session.commit()

    return jsonify({"id": article_id, "status": status}), 200


@news_bp.post("/news/<int:article_id>/script-draft")
def create_script_draft(article_id):
    with SessionLocal() as session:
        article = session.scalar(
            select(NewsArticle)
            .options(joinedload(NewsArticle.source))
            .where(NewsArticle.id == article_id)
        )
        if article is None:
            return jsonify({"error": "Article not found"}), 404
        if article.status != "SELECTED_FOR_SCRIPT":
            return jsonify({"error": "Article must be SELECTED_FOR_SCRIPT before a draft is created"}), 409

        existing = session.scalar(
            select(ScriptDraft).where(ScriptDraft.article_id == article_id)
        )
        if existing is not None:
            return jsonify(serialize_script_draft(existing)), 200

        draft = ScriptDraft(
            article_id=article_id,
            draft_text=build_grounded_hindi_draft(article),
            status="DRAFT",
        )
        session.add(draft)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            existing = session.scalar(
                select(ScriptDraft).where(ScriptDraft.article_id == article_id)
            )
            if existing is not None:
                return jsonify(serialize_script_draft(existing)), 200
            raise
        session.refresh(draft)
        result = serialize_script_draft(draft)
    return jsonify(result), 201


@news_bp.get("/news/<int:article_id>/script-draft")
def get_script_draft(article_id):
    with SessionLocal() as session:
        draft = session.scalar(
            select(ScriptDraft).where(ScriptDraft.article_id == article_id)
        )
        if draft is None:
            return jsonify({"error": "Script draft not found"}), 404
        result = serialize_script_draft(draft)
    return jsonify(result), 200


@news_bp.patch("/script-drafts/<int:draft_id>/approval")
def approve_script_draft(draft_id):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON request body is required"}), 400
    try:
        approval_status, reviewer_notes = validate_script_approval(
            payload.get("approval_status"),
            payload.get("reviewer_notes"),
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    with SessionLocal() as session:
        draft = session.get(ScriptDraft, draft_id)
        if draft is None:
            return jsonify({"error": "Script draft not found"}), 404
        draft.status = approval_status
        draft.reviewer_notes = reviewer_notes
        session.commit()
        session.refresh(draft)
        result = serialize_script_draft(draft)
    return jsonify(result), 200


@news_bp.post("/script-drafts/<int:draft_id>/storyboard")
def create_storyboard(draft_id):
    with SessionLocal() as session:
        draft = session.get(ScriptDraft, draft_id)
        if draft is None:
            return jsonify({"error": "Script draft not found"}), 404
        if draft.status != "APPROVED":
            return jsonify({"error": "Script draft must be APPROVED before a storyboard is created"}), 409

        existing = session.scalars(
            select(StoryboardScene)
            .where(StoryboardScene.draft_id == draft_id)
            .order_by(StoryboardScene.scene_number)
        ).all()
        if existing:
            return jsonify({"count": len(existing), "scenes": [serialize_storyboard_scene(scene) for scene in existing]}), 200

        scenes = []
        for scene_data in build_default_storyboard(draft):
            scene = StoryboardScene(draft_id=draft_id, **scene_data)
            session.add(scene)
            scenes.append(scene)
        session.commit()
        for scene in scenes:
            session.refresh(scene)
        result = [serialize_storyboard_scene(scene) for scene in scenes]
    return jsonify({"count": len(result), "scenes": result}), 201


@news_bp.get("/script-drafts/<int:draft_id>/storyboard")
def get_storyboard(draft_id):
    with SessionLocal() as session:
        if session.get(ScriptDraft, draft_id) is None:
            return jsonify({"error": "Script draft not found"}), 404
        scenes = session.scalars(
            select(StoryboardScene)
            .where(StoryboardScene.draft_id == draft_id)
            .order_by(StoryboardScene.scene_number)
        ).all()
        result = [serialize_storyboard_scene(scene) for scene in scenes]
    return jsonify({"count": len(result), "scenes": result}), 200


@news_bp.patch("/storyboard-scenes/<int:scene_id>")
def update_storyboard_scene(scene_id):
    payload = request.get_json(silent=True)
    try:
        changes = validate_scene_update(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    with SessionLocal() as session:
        scene = session.get(StoryboardScene, scene_id)
        if scene is None:
            return jsonify({"error": "Storyboard scene not found"}), 404

        for field, value in changes.items():
            if value is not None:
                setattr(scene, field, value)
        session.commit()
        session.refresh(scene)
        result = serialize_storyboard_scene(scene)
    return jsonify(result), 200
