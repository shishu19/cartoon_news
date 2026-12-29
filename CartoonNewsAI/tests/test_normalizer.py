from app.agents.news_normalizer import normalize_title, normalize_url

def test_normalize_title():
    assert normalize_title("RBI Announces New Policy!") == "rbi announces new policy"

def test_normalize_url_removes_tracking():
    assert normalize_url("https://example.com/news?utm_source=rss") == "https://example.com/news"
