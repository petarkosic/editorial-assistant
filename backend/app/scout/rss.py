from urllib.parse import quote_plus

_GNEWS = "https://news.google.com/rss"
_GNEWS_LOCALE = "hl=en-US&gl=US&ceid=US:en"


def build_rss_url(source_kind: str, source_query: str | None) -> str:
    """Build a Google News RSS URL from a run's source."""
    if source_kind == "top_stories":
        return f"{_GNEWS}?{_GNEWS_LOCALE}"

    if source_kind == "category":
        if not source_query:
            raise ValueError("a 'category' run requires source_query")

        topic = quote_plus(source_query.strip().upper())

        return f"{_GNEWS}/headlines/section/topic/{topic}?{_GNEWS_LOCALE}"

    if source_kind == "search":
        if not source_query:
            raise ValueError("a 'search' run requires source_query")

        return f"{_GNEWS}/search?q={quote_plus(source_query.strip())}&{_GNEWS_LOCALE}"

    raise ValueError(f"unknown source_kind: {source_kind!r}")
