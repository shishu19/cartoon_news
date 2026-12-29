from types import SimpleNamespace

import pytest

from app.services.storyboard_service import build_default_storyboard, validate_scene_update


def test_default_storyboard_has_five_named_scenes():
    draft = SimpleNamespace(draft_text="आज की खबर का मूल शीर्षक है: Test story\nस्रोत लिंक: https://example.com/story")

    scenes = build_default_storyboard(draft)

    assert len(scenes) == 5
    assert [scene["scene_number"] for scene in scenes] == [1, 2, 3, 4, 5]
    assert [scene["scene_type"] for scene in scenes] == [
        "HOOK", "MAIN_EVENT", "WHY_IT_MATTERS", "WHAT_IS_UNKNOWN", "SOURCE_NOTE"
    ]


def test_scene_update_accepts_valid_hindi_and_duration():
    changes = validate_scene_update({
        "narration_hindi": "नदी पुनर्जीवन पर आज की जानकारी।",
        "visual_direction": "सरल river map animation",
        "duration_seconds": 7,
        "status": "APPROVED",
    })

    assert changes["narration_hindi"] == "नदी पुनर्जीवन पर आज की जानकारी।"
    assert changes["duration_seconds"] == 7
    assert changes["status"] == "APPROVED"


def test_scene_update_rejects_invalid_status():
    with pytest.raises(ValueError, match="status must be"):
        validate_scene_update({"status": "PUBLISHED"})


def test_scene_update_rejects_invalid_duration():
    with pytest.raises(ValueError, match="duration_seconds"):
        validate_scene_update({"duration_seconds": 0})
