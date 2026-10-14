import os
from datetime import datetime, timezone

from openai import OpenAI

from app.core.settings import settings


def date_context() -> str:
    """A prompt paragraph giving the model today's date.

    Models only know the world up to their training cutoff, so a real event from
    last week reads as invented ("in the future", "synthetic data"). Appending
    this to a system prompt stops that without changing what the task is.
    """
    today = datetime.now(timezone.utc)

    return (
        f"\n\nCURRENT DATE: today is {today:%A}, {today:%B} {today.day}, {today.year}. "
        "Your training data may end well before today, so events from recent days "
        "or weeks can be unfamiliar to you. An event is NOT fake, fictional, "
        "speculative or synthetic just because you do not recognise it, or because "
        "it is dated after your training cutoff. Treat the material you are given "
        "as real current news, and judge claims only against that material, not "
        "against your own memory of world events."
    )


def get_client() -> OpenAI:
    if os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
        import langfuse.openai  # noqa: F401

    # The SDK's default timeout is 10 minutes, long enough for one hung call to
    # hold a semaphore slot and stall every queued run behind it.
    return OpenAI(
        api_key=settings.openai_api_key,
        base_url=settings.openai_api_base_url,
        timeout=120,
    )
