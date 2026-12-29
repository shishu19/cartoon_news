from sqlalchemy.orm import selectinload


SCRIPT_APPROVAL_STATUSES = {"DRAFT", "APPROVED", "REJECTED"}


def build_grounded_hindi_draft(article):
    """Build a review-only Hindi wrapper without inventing facts or claiming translation/verification."""
    title = (article.title or "शीर्षक उपलब्ध नहीं है").strip()
    summary = (article.summary or "रिपोर्ट का सारांश उपलब्ध नहीं है").strip()

    published = ""
    if article.published_at is not None:
        published = f"\nप्रकाशन तिथि: {article.published_at.isoformat()}"

    source_name = article.source.name if article.source is not None else "अज्ञात स्रोत"
    draft = (
        "नमस्कार दर्शकों!\n\n"
        "आज की खबर का मूल शीर्षक है: " + title + "\n\n"
        "रिपोर्ट में उपलब्ध जानकारी:\n" + summary + "\n"
        + published
        + "\n\n"
        "मूल स्रोत: " + source_name + "\n"
        "स्रोत लिंक: " + article.url + "\n\n"
        "यह जानकारी किन लोगों को प्रभावित करेगी: रिपोर्ट के उपलब्ध विवरण में स्पष्ट नहीं है।\n"
        "अभी तक स्पष्ट नहीं है: क्या इसमें दी गई हर जानकारी स्वतंत्र रूप से सत्यापित हो चुकी है।\n"
        "इसका अर्थ इस जानकारी को अंतिम सत्य न मानकर स्रोतों को ध्यान से जांचना है।\n\n"
        "मानवीय संपादन आवश्यक: शीर्षक और सारांश का सटीक सरल-हिंदी अनुवाद करें, बिना कोई नया तथ्य, अनुमान, आँकड़ा या उद्धरण जोड़ें।"
    )
    return draft


def validate_script_approval(status, reviewer_notes=None):
    if not isinstance(status, str) or status.upper() not in {"APPROVED", "REJECTED"}:
        raise ValueError("approval_status must be APPROVED or REJECTED")
    if reviewer_notes is not None:
        if not isinstance(reviewer_notes, str):
            raise ValueError("reviewer_notes must be a string")
        if len(reviewer_notes) > 5000:
            raise ValueError("reviewer_notes must be 5000 characters or fewer")
    return status.upper(), reviewer_notes.strip() if isinstance(reviewer_notes, str) and reviewer_notes.strip() else None
