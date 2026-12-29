import html
import re
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "fbclid", "gclid"}

def clean_text(value):
    if not value:
        return ""
    value = html.unescape(value)
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()

def normalize_url(url):
    parts = urlsplit(url.strip())
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k.lower() not in TRACKING_PARAMS]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), urlencode(query), ""))

def normalize_title(title):
    title = clean_text(title).lower()
    title = re.sub(r"[^\w\s]", "", title)
    return re.sub(r"\s+", " ", title).strip()

def normalize_articles(articles):
    result = []
    for original in articles:
        article = dict(original)
        article["title"] = clean_text(article.get("title"))
        article["summary"] = clean_text(article.get("summary"))
        article["normalized_title"] = normalize_title(article["title"])
        article["normalized_url"] = normalize_url(article["url"])
        if article["normalized_title"] and article["normalized_url"]:
            result.append(article)
    return result
