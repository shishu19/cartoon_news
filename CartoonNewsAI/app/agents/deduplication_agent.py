def remove_duplicates(articles):
    """Remove repeated article URLs without discarding cross-publisher reports."""
    unique = []
    seen_urls = set()
    for article in articles:
        url = article["normalized_url"]
        if url in seen_urls:
            continue
        seen_urls.add(url)
        unique.append(article)
    return unique
