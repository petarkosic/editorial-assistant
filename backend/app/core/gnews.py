import logging
from itertools import batched
from urllib.parse import urlsplit

from googlenewsdecoder import GoogleDecoder, GoogleDecoderAsync

logger = logging.getLogger(__name__)

# Bound the number of redirects in one POST and the number of simultaneous GETs.
_DECODE_BATCH_SIZE = 20
_MAX_PARALLEL_DECODES = 4


def is_google_news_url(url: str) -> bool:
    try:
        return urlsplit(url).hostname == "news.google.com"
    except ValueError:
        return False


def decode_google_news_urls(urls: list[str]) -> dict[str, str]:
    """Resolve Google News URLs in one batch, returning successful mappings."""
    if not urls:
        return {}

    try:
        with GoogleDecoder() as decoder:
            results = decoder.decode_google_news_urls(urls)
    except Exception:
        logger.exception("Failed to decode a batch of Google News links")
        return {}

    return _successful_decodes(urls, results)


async def decode_google_news_urls_async(urls: list[str]) -> dict[str, str]:
    """Resolve Google News URLs with bounded batches and concurrent GETs."""
    if not urls:
        return {}

    decoded: dict[str, str] = {}
    try:
        async with GoogleDecoderAsync() as decoder:
            for batch in batched(urls, _DECODE_BATCH_SIZE):
                links = list(batch)
                results = await decoder.decode_google_news_urls(
                    links, concurrency=_MAX_PARALLEL_DECODES
                )
                decoded.update(_successful_decodes(links, results))
    except Exception:
        logger.exception("Failed to decode a batch of Google News links")

    return decoded


def _successful_decodes(urls: list[str], results: list[dict]) -> dict[str, str]:
    return {
        url: result["decoded_url"]
        for url, result in zip(urls, results)
        if result.get("success") and result.get("decoded_url")
    }
