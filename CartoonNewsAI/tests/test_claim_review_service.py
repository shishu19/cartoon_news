from types import SimpleNamespace

import pytest

from app.services.claim_review_service import (
    apply_claim_assessment,
    validate_claim_text,
    validate_evidence,
)


def test_validate_claim_text_trims_whitespace():
    assert validate_claim_text("  The council approved the plan.  ") == "The council approved the plan."


def test_validate_claim_text_rejects_empty_input():
    with pytest.raises(ValueError, match="claim_text is required"):
        validate_claim_text("  ")


def test_validate_evidence_requires_http_url_and_known_relationship():
    with pytest.raises(ValueError, match="http or https"):
        validate_evidence("Example News", "javascript:alert(1)", "SUPPORTS")
    with pytest.raises(ValueError, match="relationship must be"):
        validate_evidence("Example News", "https://example.com/report", "TRUE")


def test_supporting_assessment_requires_support_link():
    claim = SimpleNamespace(evidence=[], assessment="NEEDS_REVIEW", reviewer_notes=None)

    with pytest.raises(RuntimeError, match="at least one SUPPORTS"):
        apply_claim_assessment(claim, "SUPPORTING_EVIDENCE_FOUND")


def test_conflicting_assessment_requires_both_evidence_directions():
    claim = SimpleNamespace(
        evidence=[SimpleNamespace(evidence_relationship="SUPPORTS")],
        assessment="NEEDS_REVIEW",
        reviewer_notes=None,
    )

    with pytest.raises(RuntimeError, match="both SUPPORTS and CONTRADICTS"):
        apply_claim_assessment(claim, "CONFLICTING_EVIDENCE_FOUND")


def test_no_support_assessment_rejects_supporting_link():
    claim = SimpleNamespace(
        evidence=[SimpleNamespace(evidence_relationship="SUPPORTS")],
        assessment="NEEDS_REVIEW",
        reviewer_notes=None,
    )

    with pytest.raises(RuntimeError, match="Remove or reassess SUPPORTS"):
        apply_claim_assessment(claim, "NO_SUPPORTING_EVIDENCE_FOUND")


def test_valid_human_assessment_is_saved():
    claim = SimpleNamespace(
        evidence=[SimpleNamespace(evidence_relationship="SUPPORTS")],
        assessment="NEEDS_REVIEW",
        reviewer_notes=None,
    )

    result = apply_claim_assessment(claim, "SUPPORTING_EVIDENCE_FOUND", "Checked against the official notice.")

    assert result == "SUPPORTING_EVIDENCE_FOUND"
    assert claim.reviewer_notes == "Checked against the official notice."