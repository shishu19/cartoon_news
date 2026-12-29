def select_article_for_script(article, action):
    """Record a human's selection decision; this does not verify the news."""
    action = action.upper()
    if action not in {"SELECT", "SKIP"}:
        raise ValueError("action must be SELECT or SKIP")
    if article.status != "RANKED":
        raise RuntimeError("Only RANKED articles can be reviewed")

    article.status = "SELECTED_FOR_SCRIPT" if action == "SELECT" else "SKIPPED"
    return article.status