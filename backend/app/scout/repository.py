from app.db.models import Run, Story


def scout_report_dict(run: Run, stories: list[Story]) -> dict | None:
    """The scout report in the shape the API serves, rebuilt from the run and its
    stories. None until scouting has finished."""
    if run.scouted_at is None:
        return None

    return {
        "generated_at": run.scouted_at.isoformat(),
        "analyzed_articles": run.analyzed_articles or 0,
        "important_findings": [s.finding for s in stories],
        "excluded_articles": list(run.excluded_articles),
    }
