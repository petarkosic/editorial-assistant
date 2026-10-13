import openai
from pydantic import ValidationError


def friendly_error(exc: BaseException) -> str:
    """A message that is safe to show in the UI; the full exception is logged."""
    if isinstance(exc, openai.RateLimitError):
        return "The AI provider is rate limiting requests. Wait a minute, then retry."
    if isinstance(exc, (openai.AuthenticationError, openai.PermissionDeniedError)):
        return "The AI provider rejected the API key. Check the key and try again."
    if isinstance(exc, openai.APIConnectionError):
        return "Couldn't reach the AI provider. Check the connection and try again."
    if isinstance(exc, openai.APIStatusError):
        return (
            f"The AI provider returned an error (HTTP {exc.status_code}). "
            "Try again shortly."
        )
    if isinstance(exc, ValidationError):
        return "The AI returned a response in an unexpected format. Try again."
    if isinstance(exc, (ValueError, RuntimeError)):
        return str(exc)

    return "Something went wrong. Check the server logs for details."
