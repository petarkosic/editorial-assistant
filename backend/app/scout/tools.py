import datetime
import logging
import feedparser
import requests
from bs4 import BeautifulSoup
from typing import List
from app.core.errors import UserFacingError
from app.scout.schemas import NewsArticle

logger = logging.getLogger("app.scout.tools")

# How long to wait for the feed before giving up.
_FEED_TIMEOUT_SECONDS = 10

def extract_hrefs_from_description(description: str) -> List[str]:
    if not description:
        return []

    soup = BeautifulSoup(description, 'html.parser')
    hrefs = [a['href'] for a in soup.find_all('a') if a.has_attr('href')]
    
    return hrefs

class NewsFetcherTool:
    """Tool to fetch news from RSS feeds"""

    @staticmethod
    def fetch_news_from_rss(rss_url: str, max_articles: int) -> List[NewsArticle]:
        """Fetch news articles from an RSS feed"""

        try:
            response = requests.get(
                rss_url,
                headers={"User-Agent": "editorial-assistant/0.1"},
                timeout=_FEED_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
        except requests.RequestException:
            logger.exception("could not download feed %s", rss_url)
            raise UserFacingError("Couldn't load the news feed. Try again shortly.")

        feed = feedparser.parse(response.content)

        articles = []

        for entry in feed.entries:
            if len(articles) >= max_articles:
                break

            # An item without a title or link is unusable; skip it rather than
            # failing the whole run.
            if not getattr(entry, "title", None) or not getattr(entry, "link", None):
                logger.warning("skipping feed entry without title or link")
                continue

            article = NewsArticle(
                title=entry.title,
                link=entry.link,
                pub_date=datetime.datetime(*entry.published_parsed[:6]) if hasattr(entry, 'published_parsed') else None,
                source=entry.source.title if hasattr(entry, 'source') else "Unknown",
                description=extract_hrefs_from_description(entry.description if hasattr(entry, 'description') else None)
            )

            articles.append(article)

        return articles