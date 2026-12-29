from sqlalchemy.orm import selectinload


SCENE_TYPES = {"HOOK", "MAIN_EVENT", "WHY_IT_MATTERS", "WHAT_IS_UNKNOWN", "SOURCE_NOTE"}
SCENE_STATUSES = {"DRAFT", "APPROVED", "REJECTED"}


def build_default_storyboard(draft):
    """Create editable scene placeholders from an approved draft without inventing facts."""
    source_line = "स्रोत की जानकारी दिखाएँ।"
    draft_text = (draft.draft_text or "").strip()

    title = "आज की महत्वपूर्ण खबर"
    if "आज की खबर का मूल शीर्षक है:" in draft_text:
        title = draft_text.split("आज की खबर का मूल शीर्षक है:", 1)[1].split("\n", 1)[0].strip()

    source_url = ""
    if "स्रोत लिंक:" in draft_text:
        source_url = draft_text.split("स्रोत लिंक:", 1)[1].split("\n", 1)[0].strip()

    return [
        {
            "scene_number": 1,
            "scene_type": "HOOK",
            "narration_hindi": f"आज की बड़ी खबर: {title}",
            "visual_direction": "सरल कार्टून अक्षर, मुख्य खबर का बड़ा शीर्षक, 9:16 vertical frame",
            "duration_seconds": 6,
        },
        {
            "scene_number": 2,
            "scene_type": "MAIN_EVENT",
            "narration_hindi": "रिपोर्ट में क्या बताया गया है, यह केवल मूल स्रोत की पुष्टि के साथ लिखें।",
            "visual_direction": "घटना को दिखाने के लिए सरल पात्र और स्पष्ट timeline",
            "duration_seconds": 8,
        },
        {
            "scene_number": 3,
            "scene_type": "WHY_IT_MATTERS",
            "narration_hindi": "यह आम लोगों पर क्यों असर डाल सकती है—केवल पुष्टि किए गए प्रभाव ही बताएं।",
            "visual_direction": "प्रभावित लोगों या क्षेत्र का कार्टून चित्र; अज्ञात बदलाव को स्पष्ट करें",
            "duration_seconds": 8,
        },
        {
            "scene_number": 4,
            "scene_type": "WHAT_IS_UNKNOWN",
            "narration_hindi": "अभी कौन-कौन सी बात स्पष्ट नहीं है और आगे कौनसी जानकारी देखनी बाकी है।",
            "visual_direction": "प्रश्न चिन्ह, unknown/तहत-सत्यापन दृश्य",
            "duration_seconds": 6,
        },
        {
            "scene_number": 5,
            "scene_type": "SOURCE_NOTE",
            "narration_hindi": "यह जानकारी मूल रिपोर्ट के आधार पर दी गई है। अतिरिक्त जानकारी और स्रोत लिंक नोट में देखें।",
            "visual_direction": f"छोटा स्रोत कार्ड दिखाएँ; लिंक/स्रोत: {source_url or source_line}",
            "duration_seconds": 5,
        },
    ]


def validate_scene_update(payload):
    if not isinstance(payload, dict):
        raise ValueError("JSON request body is required")

    narration = payload.get("narration_hindi")
    visual = payload.get("visual_direction")
    duration = payload.get("duration_seconds")
    status = payload.get("status")

    if narration is not None:
        if not isinstance(narration, str) or not narration.strip():
            raise ValueError("narration_hindi must be a non-empty string")
        if len(narration.strip()) > 5000:
            raise ValueError("narration_hindi must be 5000 characters or fewer")

    if visual is not None:
        if not isinstance(visual, str) or not visual.strip():
            raise ValueError("visual_direction must be a non-empty string")
        if len(visual.strip()) > 5000:
            raise ValueError("visual_direction must be 5000 characters or fewer")

    if duration is not None:
        if isinstance(duration, bool) or not isinstance(duration, int):
            raise ValueError("duration_seconds must be an integer from 1 to 60")
        if duration < 1 or duration > 60:
            raise ValueError("duration_seconds must be an integer from 1 to 60")

    if status is not None:
        if not isinstance(status, str) or status.upper() not in SCENE_STATUSES:
            raise ValueError("status must be DRAFT, APPROVED, or REJECTED")

    return {
        "narration_hindi": narration.strip() if isinstance(narration, str) else None,
        "visual_direction": visual.strip() if isinstance(visual, str) else None,
        "duration_seconds": duration,
        "status": status.upper() if isinstance(status, str) else None,
    }
