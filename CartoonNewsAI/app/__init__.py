from flask import Flask, jsonify
from flasgger import Swagger
from app.api.news_routes import news_bp
from app.database.db import create_tables

def create_app():
    app = Flask(__name__)
    create_tables()
    app.register_blueprint(news_bp)

    @app.get("/health")
    def health():
        return jsonify({"application": "CartoonNewsAI", "status": "UP"})

    Swagger(app, template={
        "swagger": "2.0",
        "info": {
            "title": "CartoonNewsAI API",
            "description": "Collect and review news candidates before drafting content. Ranking is not fact-checking.",
            "version": "1.0.0",
        },
        "paths": {
            "/health": {
                "get": {
                    "tags": ["System"],
                    "summary": "Check whether the API is running.",
                    "responses": {
                        "200": {
                            "description": "Application is running.",
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "application": {"type": "string", "example": "CartoonNewsAI"},
                                    "status": {"type": "string", "example": "UP"},
                                },
                            },
                        },
                    },
                },
            },
            "/api/pipeline/run": {
                "post": {
                    "tags": ["News pipeline"],
                    "summary": "Collect, normalize, deduplicate, rank, and save RSS news candidates.",
                    "responses": {
                        "200": {
                            "description": "Pipeline finished successfully.",
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "run_id": {"type": "integer"},
                                    "status": {"type": "string", "example": "SUCCESS"},
                                    "raw_count": {"type": "integer"},
                                    "normalized_count": {"type": "integer"},
                                    "unique_count": {"type": "integer"},
                                    "saved_count": {"type": "integer"},
                                },
                            },
                        },
                        "500": {"description": "Collection, processing, or persistence failed."},
                    },
                },
            },
            "/api/news": {
                "get": {
                    "tags": ["News"],
                    "summary": "List ranked news articles.",
                    "parameters": [
                        {
                            "name": "category",
                            "in": "query",
                            "type": "string",
                            "required": False,
                            "description": "Optional category filter, for example ECONOMY.",
                        },
                        {
                            "name": "limit",
                            "in": "query",
                            "type": "integer",
                            "required": False,
                            "default": 20,
                            "minimum": 1,
                            "maximum": 100,
                        },
                    ],
                    "responses": {
                        "200": {
                            "description": "Ranked article list.",
                            "schema": {"$ref": "#/definitions/ArticleList"},
                        },
                    },
                },
            },
            "/api/news/review-queue": {
                "get": {
                    "tags": ["Editorial review"],
                    "summary": "List ranked stories awaiting a human selection decision.",
                    "parameters": [
                        {
                            "name": "limit",
                            "in": "query",
                            "type": "integer",
                            "required": False,
                            "default": 20,
                            "minimum": 1,
                            "maximum": 100,
                        },
                    ],
                    "responses": {
                        "200": {
                            "description": "Articles still in RANKED status.",
                            "schema": {"$ref": "#/definitions/ArticleList"},
                        },
                    },
                },
            },
            "/api/news/stories": {
                "get": {
                    "tags": ["Evidence review"],
                    "summary": "Group recent, likely related reports and show publisher coverage.",
                    "description": "Grouping uses headline similarity and publication times. Multiple publishers are not proof that a claim is true.",
                    "parameters": [
                        {
                            "name": "days",
                            "in": "query",
                            "type": "integer",
                            "required": False,
                            "default": 3,
                            "minimum": 1,
                            "maximum": 7,
                        },
                        {
                            "name": "limit",
                            "in": "query",
                            "type": "integer",
                            "required": False,
                            "default": 20,
                            "minimum": 1,
                            "maximum": 100,
                        },
                    ],
                    "responses": {
                        "200": {
                            "description": "Recent article groups with report links and distinct publisher domains.",
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "count": {"type": "integer"},
                                    "days": {"type": "integer"},
                                    "note": {"type": "string"},
                                    "stories": {
                                        "type": "array",
                                        "items": {"$ref": "#/definitions/StoryGroup"},
                                    },
                                },
                            },
                        },
                    },
                },
            },
            "/api/news/{article_id}/claims": {
                "post": {
                    "tags": ["Claim review"],
                    "summary": "Add a specific claim from an article to the human review ledger.",
                    "description": "This records a claim for review; the app does not extract or verify it automatically.",
                    "consumes": ["application/json"],
                    "parameters": [
                        {
                            "name": "article_id",
                            "in": "path",
                            "type": "integer",
                            "required": True,
                        },
                        {
                            "name": "claim",
                            "in": "body",
                            "required": True,
                            "schema": {"$ref": "#/definitions/ClaimRequest"},
                        },
                    ],
                    "responses": {
                        "201": {"description": "Claim added with NEEDS_REVIEW assessment.", "schema": {"$ref": "#/definitions/ClaimReview"}},
                        "400": {"description": "Claim text is missing or invalid."},
                        "404": {"description": "Article does not exist."},
                    },
                },
                "get": {
                    "tags": ["Claim review"],
                    "summary": "List claims and attached evidence for an article.",
                    "parameters": [
                        {
                            "name": "article_id",
                            "in": "path",
                            "type": "integer",
                            "required": True,
                        },
                    ],
                    "responses": {
                        "200": {
                            "description": "Claim-review records for the article.",
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "count": {"type": "integer"},
                                    "claims": {"type": "array", "items": {"$ref": "#/definitions/ClaimReview"}},
                                },
                            },
                        },
                        "404": {"description": "Article does not exist."},
                    },
                },
            },
            "/api/claims/{claim_id}/evidence": {
                "post": {
                    "tags": ["Claim review"],
                    "summary": "Attach a source URL and label how it relates to a claim.",
                    "description": "Relationship labels are entered by the reviewer; the app does not fetch or assess the page.",
                    "consumes": ["application/json"],
                    "parameters": [
                        {
                            "name": "claim_id",
                            "in": "path",
                            "type": "integer",
                            "required": True,
                        },
                        {
                            "name": "evidence",
                            "in": "body",
                            "required": True,
                            "schema": {"$ref": "#/definitions/ClaimEvidenceRequest"},
                        },
                    ],
                    "responses": {
                        "201": {"description": "Evidence link added.", "schema": {"$ref": "#/definitions/ClaimReview"}},
                        "400": {"description": "Evidence details are invalid."},
                        "404": {"description": "Claim review does not exist."},
                    },
                },
            },
            "/api/claims/{claim_id}/assessment": {
                "patch": {
                    "tags": ["Claim review"],
                    "summary": "Save a human assessment of the collected evidence.",
                    "description": "This is the reviewer's assessment, not an automated verdict or a guarantee of truth.",
                    "consumes": ["application/json"],
                    "parameters": [
                        {
                            "name": "claim_id",
                            "in": "path",
                            "type": "integer",
                            "required": True,
                        },
                        {
                            "name": "assessment",
                            "in": "body",
                            "required": True,
                            "schema": {"$ref": "#/definitions/ClaimAssessmentRequest"},
                        },
                    ],
                    "responses": {
                        "200": {"description": "Human assessment saved.", "schema": {"$ref": "#/definitions/ClaimReview"}},
                        "400": {"description": "Assessment or notes are invalid."},
                        "404": {"description": "Claim review does not exist."},
                        "409": {"description": "The assessment requires evidence links that have not been added."},
                    },
                },
            },
            "/api/news/{article_id}/selection": {
                "post": {
                    "tags": ["Editorial review"],
                    "summary": "Select a story for a future script draft or skip it.",
                    "consumes": ["application/json"],
                    "parameters": [
                        {
                            "name": "article_id",
                            "in": "path",
                            "type": "integer",
                            "required": True,
                            "description": "ID of the ranked article to review.",
                        },
                        {
                            "name": "selection",
                            "in": "body",
                            "required": True,
                            "schema": {"$ref": "#/definitions/SelectionRequest"},
                        },
                    ],
                    "responses": {
                        "200": {
                            "description": "Human selection recorded. This does not verify or publish the story.",
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "id": {"type": "integer"},
                                    "status": {
                                        "type": "string",
                                        "enum": ["SELECTED_FOR_SCRIPT", "SKIPPED"],
                                    },
                                },
                            },
                        },
                        "400": {"description": "Action must be SELECT or SKIP."},
                        "404": {"description": "Article does not exist."},
                        "409": {"description": "Article has already been reviewed."},
                    },
                },
            },
            "/api/news/{article_id}/script-draft": {
                "post": {
                    "tags": ["Script draft"],
                    "summary": "Create a review-only grounded Hindi draft for a selected article.",
                    "description": "The article must be SELECTED_FOR_SCRIPT. The draft wraps source-linked evidence and explicitly requires human Hindi editing; it does not translate or verify facts automatically.",
                    "responses": {
                        "201": {"description": "New script draft created.", "schema": {"$ref": "#/definitions/ScriptDraft"}},
                        "200": {"description": "An existing draft is returned without creating another copy.", "schema": {"$ref": "#/definitions/ScriptDraft"}},
                        "404": {"description": "Article does not exist."},
                        "409": {"description": "Article is not SELECTED_FOR_SCRIPT."},
                    },
                    "parameters": [{"name": "article_id", "in": "path", "type": "integer", "required": True}],
                },
                "get": {
                    "tags": ["Script draft"],
                    "summary": "Retrieve the script draft for an article.",
                    "parameters": [{"name": "article_id", "in": "path", "type": "integer", "required": True}],
                    "responses": {
                        "200": {"description": "Existing script draft.", "schema": {"$ref": "#/definitions/ScriptDraft"}},
                        "404": {"description": "Script draft does not exist."},
                    },
                },
            },
            "/api/script-drafts/{draft_id}/approval": {
                "patch": {
                    "tags": ["Script draft"],
                    "summary": "Approve or reject a script draft for human-controlled next steps.",
                    "consumes": ["application/json"],
                    "parameters": [
                        {"name": "draft_id", "in": "path", "type": "integer", "required": True},
                        {
                            "name": "approval",
                            "in": "body",
                            "required": True,
                            "schema": {"$ref": "#/definitions/ScriptApprovalRequest"},
                        },
                    ],
                    "responses": {
                        "200": {"description": "Approval or rejection saved.", "schema": {"$ref": "#/definitions/ScriptDraft"}},
                        "400": {"description": "Approval status or notes are invalid."},
                        "404": {"description": "Script draft does not exist."},
                    },
                },
            },
            "/api/script-drafts/{draft_id}/storyboard": {
                "post": {
                    "tags": ["Storyboard"],
                    "summary": "Create five editable cartoon scenes from an approved script draft.",
                    "description": "Requires APPROVED script status. It creates placeholders for hook, event, impact, unknown facts, and source note; no animation or AI image generation is performed.",
                    "parameters": [{"name": "draft_id", "in": "path", "type": "integer", "required": True}],
                    "responses": {
                        "201": {"description": "New storyboard scenes created.", "schema": {"$ref": "#/definitions/StoryboardList"}},
                        "200": {"description": "Existing storyboard is returned.", "schema": {"$ref": "#/definitions/StoryboardList"}},
                        "404": {"description": "Script draft does not exist."},
                        "409": {"description": "Script draft is not approved."},
                    },
                },
                "get": {
                    "tags": ["Storyboard"],
                    "summary": "Retrieve storyboard scenes in scene-number order.",
                    "parameters": [{"name": "draft_id", "in": "path", "type": "integer", "required": True}],
                    "responses": {
                        "200": {"description": "Storyboard scenes.", "schema": {"$ref": "#/definitions/StoryboardList"}},
                        "404": {"description": "Script draft does not exist."},
                    },
                },
            },
            "/api/storyboard-scenes/{scene_id}": {
                "patch": {
                    "tags": ["Storyboard"],
                    "summary": "Edit Hindi narration, visual direction, duration, or scene status.",
                    "consumes": ["application/json"],
                    "parameters": [
                        {"name": "scene_id", "in": "path", "type": "integer", "required": True},
                        {"name": "scene", "in": "body", "required": True, "schema": {"$ref": "#/definitions/StoryboardSceneUpdate"}},
                    ],
                    "responses": {
                        "200": {"description": "Storyboard scene updated.", "schema": {"$ref": "#/definitions/StoryboardScene"}},
                        "400": {"description": "Scene fields are invalid."},
                        "404": {"description": "Storyboard scene does not exist."},
                    },
                },
            },
        },
        "definitions": {
            "Article": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "title": {"type": "string"},
                    "url": {"type": "string"},
                    "summary": {"type": "string"},
                    "category": {"type": "string"},
                    "source_name": {"type": "string"},
                    "importance_score": {"type": "integer"},
                    "status": {"type": "string"},
                    "published_at": {"type": "string", "format": "date-time", "x-nullable": True},
                },
            },
            "ArticleList": {
                "type": "object",
                "properties": {
                    "count": {"type": "integer"},
                    "articles": {
                        "type": "array",
                        "items": {"$ref": "#/definitions/Article"},
                    },
                },
            },
            "SelectionRequest": {
                "type": "object",
                "required": ["action"],
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["SELECT", "SKIP"],
                        "description": "SELECT marks the article for script drafting; SKIP removes it from the review queue.",
                    },
                },
            },
            "StoryGroup": {
                "type": "object",
                "properties": {
                    "story_id": {"type": "integer", "description": "Lowest article ID in this computed group; use a report ID for article selection."},
                    "headline": {"type": "string"},
                    "report_count": {"type": "integer"},
                    "publisher_count": {"type": "integer"},
                    "publishers": {"type": "array", "items": {"type": "string"}},
                    "evidence_status": {
                        "type": "string",
                        "enum": ["SINGLE_PUBLISHER_ONLY", "MULTIPLE_PUBLISHERS_FOUND"],
                    },
                    "grouping_basis": {"type": "string"},
                    "reports": {
                        "type": "array",
                        "items": {"type": "object"},
                    },
                },
            },
            "ClaimRequest": {
                "type": "object",
                "required": ["claim_text"],
                "properties": {
                    "claim_text": {"type": "string", "maxLength": 4000, "example": "The city council approved a new water plan."},
                },
            },
            "ClaimEvidenceRequest": {
                "type": "object",
                "required": ["publisher", "url", "relationship"],
                "properties": {
                    "publisher": {"type": "string", "maxLength": 200},
                    "url": {"type": "string", "format": "uri", "maxLength": 2000},
                    "relationship": {"type": "string", "enum": ["SUPPORTS", "CONTRADICTS", "CONTEXT"]},
                    "notes": {"type": "string", "maxLength": 5000},
                },
            },
            "ClaimAssessmentRequest": {
                "type": "object",
                "required": ["assessment"],
                "properties": {
                    "assessment": {
                        "type": "string",
                        "enum": [
                            "NEEDS_REVIEW",
                            "NEEDS_MORE_EVIDENCE",
                            "SUPPORTING_EVIDENCE_FOUND",
                            "CONFLICTING_EVIDENCE_FOUND",
                            "NO_SUPPORTING_EVIDENCE_FOUND",
                        ],
                    },
                    "reviewer_notes": {"type": "string", "maxLength": 5000},
                },
            },
            "ClaimReview": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "article_id": {"type": "integer"},
                    "claim_text": {"type": "string"},
                    "assessment": {"type": "string"},
                    "reviewer_notes": {"type": "string", "x-nullable": True},
                    "created_at": {"type": "string", "format": "date-time"},
                    "updated_at": {"type": "string", "format": "date-time"},
                    "evidence": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "integer"},
                                "publisher": {"type": "string"},
                                "url": {"type": "string", "format": "uri"},
                                "relationship": {"type": "string", "enum": ["SUPPORTS", "CONTRADICTS", "CONTEXT"]},
                                "notes": {"type": "string", "x-nullable": True},
                                "added_at": {"type": "string", "format": "date-time"},
                            },
                        },
                    },
                },
            },
            "ScriptDraft": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "article_id": {"type": "integer"},
                    "draft_text": {"type": "string"},
                    "status": {"type": "string"},
                    "created_at": {"type": "string", "format": "date-time"},
                    "updated_at": {"type": "string", "format": "date-time"},
                    "reviewer_notes": {"type": "string", "x-nullable": True},
                },
            },
            "ScriptApprovalRequest": {
                "type": "object",
                "required": ["approval_status"],
                "properties": {
                    "approval_status": {
                        "type": "string",
                        "enum": ["APPROVED", "REJECTED"],
                        "description": "APPROVED or REJECTED.",
                    },
                    "reviewer_notes": {"type": "string", "maxLength": 5000},
                },
            },
            "StoryboardScene": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "draft_id": {"type": "integer"},
                    "scene_number": {"type": "integer"},
                    "scene_type": {"type": "string"},
                    "narration_hindi": {"type": "string"},
                    "visual_direction": {"type": "string"},
                    "duration_seconds": {"type": "integer", "minimum": 1, "maximum": 60},
                    "status": {"type": "string", "enum": ["DRAFT", "APPROVED", "REJECTED"]},
                    "created_at": {"type": "string", "format": "date-time"},
                    "updated_at": {"type": "string", "format": "date-time"},
                },
            },
            "StoryboardList": {
                "type": "object",
                "properties": {
                    "count": {"type": "integer"},
                    "scenes": {"type": "array", "items": {"$ref": "#/definitions/StoryboardScene"}},
                },
            },
            "StoryboardSceneUpdate": {
                "type": "object",
                "properties": {
                    "narration_hindi": {"type": "string", "maxLength": 5000},
                    "visual_direction": {"type": "string", "maxLength": 5000},
                    "duration_seconds": {"type": "integer", "minimum": 1, "maximum": 60},
                    "status": {"type": "string", "enum": ["DRAFT", "APPROVED", "REJECTED"]},
                },
            },
        },
    })

    return app
