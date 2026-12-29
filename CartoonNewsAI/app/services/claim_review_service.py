from urllib.parse import urlsplit


EVIDENCE_RELATIONSHIPS = {"SUPPORTS", "CONTRADICTS", "CONTEXT"}
CLAIM_ASSESSMENTS = {
    "NEEDS_REVIEW",
    "NEEDS_MORE_EVIDENCE",
    "SUPPORTING_EVIDENCE_FOUND",
    "CONFLICTING_EVIDENCE_FOUND",
    "NO_SUPPORTING_EVIDENCE_FOUND",
}


def validate_claim_text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("claim_text is required")
    value = value.strip()
    if len(value) > 4000:
        raise ValueError("claim_text must be 4000 characters or fewer")
    return value


def validate_evidence(publisher, url, relationship, notes=None):
    if not isinstance(publisher, str) or not publisher.strip():
        raise ValueError("publisher is required")
    publisher = publisher.strip()
    if len(publisher) > 200:
        raise ValueError("publisher must be 200 characters or fewer")

    if not isinstance(url, str) or len(url) > 2000:
        raise ValueError("a valid http or https evidence URL is required")
    parts = urlsplit(url.strip())
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise ValueError("a valid http or https evidence URL is required")

    if not isinstance(relationship, str) or relationship.upper() not in EVIDENCE_RELATIONSHIPS:
        raise ValueError("relationship must be SUPPORTS, CONTRADICTS, or CONTEXT")
    if notes is not None and not isinstance(notes, str):
        raise ValueError("notes must be a string")
    if isinstance(notes, str) and len(notes) > 5000:
        raise ValueError("notes must be 5000 characters or fewer")

    return {
        "publisher": publisher,
        "url": parts.geturl(),
        "relationship": relationship.upper(),
        "notes": notes.strip() if isinstance(notes, str) and notes.strip() else None,
    }


def apply_claim_assessment(claim, assessment, reviewer_notes=None):
    if not isinstance(assessment, str) or assessment.upper() not in CLAIM_ASSESSMENTS:
        raise ValueError(f"assessment must be one of: {', '.join(sorted(CLAIM_ASSESSMENTS))}")
    if reviewer_notes is not None and not isinstance(reviewer_notes, str):
        raise ValueError("reviewer_notes must be a string")
    if isinstance(reviewer_notes, str) and len(reviewer_notes) > 5000:
        raise ValueError("reviewer_notes must be 5000 characters or fewer")

    assessment = assessment.upper()
    relationships = {item.evidence_relationship for item in claim.evidence}
    if assessment == "SUPPORTING_EVIDENCE_FOUND" and "SUPPORTS" not in relationships:
        raise RuntimeError("Add at least one SUPPORTS evidence link before this assessment")
    if assessment == "CONFLICTING_EVIDENCE_FOUND" and not {"SUPPORTS", "CONTRADICTS"}.issubset(relationships):
        raise RuntimeError("Conflicting evidence requires both SUPPORTS and CONTRADICTS links")
    if assessment == "NO_SUPPORTING_EVIDENCE_FOUND" and not claim.evidence:
        raise RuntimeError("Add at least one evidence link before this assessment")
    if assessment == "NO_SUPPORTING_EVIDENCE_FOUND" and "SUPPORTS" in relationships:
        raise RuntimeError("Remove or reassess SUPPORTS evidence before marking no supporting evidence found")

    claim.assessment = assessment
    claim.reviewer_notes = reviewer_notes.strip() if isinstance(reviewer_notes, str) and reviewer_notes.strip() else None
    return claim.assessment