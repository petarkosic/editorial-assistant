import requests

from app.core.settings import settings

_TAVILY_URL = "https://api.tavily.com/search"


def search(query: str) -> list[dict]:
    """Tavily-backed web search for the research agent's `search` tool.

    Never raises: any failure (network, non-200, malformed body) is treated
    as "no results" so the tool-calling loop reacts to it, not crashes on it.
    """
    try:
        response = requests.post(
            _TAVILY_URL,
            json={"api_key": settings.tavily_api_key, "query": query, "max_results": 5},
            timeout=10,
        )
    except requests.RequestException:
        return []

    if response.status_code != 200:
        return []

    try:
        body = response.json()
    except ValueError:
        return []

    raw_results = body.get("results")
    if not isinstance(raw_results, list):
        return []

    results = []
    for item in raw_results:
        try:
            results.append(
                {
                    "title": item["title"],
                    "url": item["url"],
                    "snippet": item.get("content", ""),
                }
            )
        except (KeyError, TypeError):
            continue
    return results
