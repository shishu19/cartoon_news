from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.services.script_draft_service import (
    build_grounded_hindi_draft,
    validate_script_approval,
)


def test_grounded_hindi_draft_contains_source_and_uncertainty():
    article = SimpleNamespace(
        title="Oil Industry seeks removal of windfall tax",
        summary="FIPI sought removal of the tax in a pre-Budget memorandum.",
        published_at=datetime(2026, 12, 25, tzinfo=timezone.utc),
        url="https://example.com/story",
        source=SimpleNamespace(name="Example News"),
    )

    draft = build_grounded_hindi_draft(article)

    assert "मूल स्रोत: Example News" in draft
    assert "स्रोत लिंक: https://example.com/story" in draft
    assert "अभी तक स्पष्ट नहीं है" in draft
    assert "मानवीय संपादन आवश्यक" in draft


def test_validate_script_approval_accepts_approved_and_notes():
    status, notes = validate_script_approval("APPROVED", "  Facts checked.  ")

    assert status == "APPROVED"
    assert notes == "Facts checked."


def test_validate_script_approval_rejects_unknown_status():
    with pytest.raises(ValueError, match="approval_status must be"):
        validate_script_approval("PENDING")
