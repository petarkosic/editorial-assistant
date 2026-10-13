from datetime import datetime, timezone


def now() -> datetime:
    return datetime.now(timezone.utc)


def elapsed_seconds(started: datetime | None, finished: datetime | None = None) -> float | None:
    """Seconds between two timestamps, or up to now while `finished` is unset.

    None when the stage hasn't started. Computed on the server so the browser
    never has to compare its own clock with ours.
    """
    if started is None:
        return None

    end = finished or now()

    return max(0.0, (end - started).total_seconds())
