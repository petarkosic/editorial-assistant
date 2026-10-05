from enum import StrEnum


class RunStatus(StrEnum):
    SCOUTING = "scouting"
    SELECTING = "selecting"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    FAILED = "failed"


class StoryStatus(StrEnum):
    PENDING = "pending"
    RESEARCHING = "researching"
    RESEARCH_READY = "research_ready"
    SYNTHESIZING = "synthesizing"
    DRAFT_READY = "draft_ready"
    APPROVED = "approved"
    REJECTED = "rejected"
    FAILED = "failed"


def check_in(column: str, statuses: type[StrEnum]) -> str:
    """SQL for a CHECK constraint that only allows the enum's values."""
    values = ", ".join(repr(member.value) for member in statuses)

    return f"{column} IN ({values})"
