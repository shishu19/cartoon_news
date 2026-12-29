from types import SimpleNamespace

import pytest

from app.services.editorial_review_service import select_article_for_script


def test_select_article_for_script_marks_selected():
    article = SimpleNamespace(status="RANKED")

    result = select_article_for_script(article, "SELECT")

    assert result == "SELECTED_FOR_SCRIPT"
    assert article.status == "SELECTED_FOR_SCRIPT"


def test_skip_article_marks_skipped():
    article = SimpleNamespace(status="RANKED")

    result = select_article_for_script(article, "SKIP")

    assert result == "SKIPPED"
    assert article.status == "SKIPPED"


def test_only_ranked_articles_can_be_reviewed_again():
    article = SimpleNamespace(status="SELECTED_FOR_SCRIPT")

    with pytest.raises(RuntimeError, match="Only RANKED articles"):
        select_article_for_script(article, "SKIP")


def test_invalid_action_is_rejected():
    article = SimpleNamespace(status="RANKED")

    with pytest.raises(ValueError, match="action must be SELECT or SKIP"):
        select_article_for_script(article, "PUBLISH")