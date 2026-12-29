# CartoonNewsAI — Phase 1

News collection, normalization, deduplication, heuristic ranking, PostgreSQL persistence and Flask APIs.

## Requirements
- Python 3.11+
- PostgreSQL 14+
- Internet access for RSS collection

## Windows setup
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set your PostgreSQL password.

Create the database:
```sql
CREATE DATABASE cartoon_news;
```

Run the API:
```powershell
python run.py
```

Open Swagger UI at http://127.0.0.1:5000/apidocs/ to explore and call every API endpoint interactively.

Suggested first use in Swagger UI:
1. Run `POST /api/pipeline/run` to collect and rank candidates.
2. Run `GET /api/news/review-queue` to view stories awaiting your selection.
3. Run `GET /api/news/stories` to see recent similar headlines grouped with their source links and publisher domains.
4. Use `POST /api/news/{article_id}/selection` with `SELECT` or `SKIP`.
5. Use `GET /api/news` to browse ranked stories, optionally filtered by category.

For a selected story, use the claim-review ledger in Swagger:
1. `POST /api/news/{article_id}/claims` to record one specific factual claim from the reporting.
2. `POST /api/claims/{claim_id}/evidence` to attach source URLs labeled `SUPPORTS`, `CONTRADICTS`, or `CONTEXT`.
3. `GET /api/news/{article_id}/claims` to review the claim and its evidence links.
4. `PATCH /api/claims/{claim_id}/assessment` to save your assessment and notes.

`SELECT` marks a story `SELECTED_FOR_SCRIPT`; it is a human selection, not fact-checking or publish approval.

The grouped-stories endpoint is a heuristic based on similar headlines and publication times. It counts distinct publisher domains, but does not compare the truth of claims; check original reporting and primary evidence yourself.

Claim reviews and evidence URLs are stored in the `claim_reviews` and `claim_evidence` database tables. Claims are entered by a reviewer; this stage does not extract claims, fetch evidence pages, or issue automated truth verdicts. Assessment labels are human judgments and should be supported by notes and evidence links.

For a story marked `SELECTED_FOR_SCRIPT`, the next review stage is a grounded Hindi draft:
1. `POST /api/news/{article_id}/script-draft` creates one stored draft from the article title, summary, source, and URL.
2. `GET /api/news/{article_id}/script-draft` retrieves it.
3. `PATCH /api/script-drafts/{draft_id}/approval` saves `APPROVED` or `REJECTED` plus reviewer notes.

The draft is a transparent review template, not a complete translation or fact-checked script. It preserves the source-linked summary and explicitly marks missing impact details and human editing needs. It does not create audio, animation, or publishable video.

After a script draft is approved, create a five-scene review storyboard:
1. `POST /api/script-drafts/{draft_id}/storyboard` creates hook, event, impact, unknown-facts, and source-note scenes.
2. `GET /api/script-drafts/{draft_id}/storyboard` retrieves them in scene-number order.
3. `PATCH /api/storyboard-scenes/{scene_id}` edits Hindi narration, visual direction, duration, or scene status.

The storyboard stores planning text and visual directions only. It does not generate images, animation, narration audio, or video.

Run tests:
```powershell
pytest -q
```

## Important
- RSS availability and terms can change. Verify each feed before production use.
- Phase 1 ranks candidates; it does NOT fact-check them or establish that claims are true.
- Scores are deterministic heuristics, not objective measures of truth or impact.
- Keep `.env` private. Do not commit credentials.
- This starter is intended for local development, not public deployment.
