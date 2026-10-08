import json
import os
from datetime import datetime, timezone

from openai import OpenAI

import common.config  # noqa: F401  (import side effect: loads .env)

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
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set - add it to .env")

    if os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
        import langfuse.openai  # noqa: F401

    return OpenAI(api_key=api_key, base_url=os.getenv("OPENAI_API_BASE_URL"))


def parse_json_response(text: str):
    """Parse a JSON object/array from an LLM response, tolerating prose wrap."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    for open_ch, close_ch in (("[", "]"), ("{", "}")):
        start = text.find(open_ch)
        end = text.rfind(close_ch) + 1

        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end])
            except json.JSONDecodeError:
                continue
            
    raise ValueError("Could not extract JSON from response")
