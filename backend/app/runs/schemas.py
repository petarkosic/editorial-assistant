import uuid
from datetime import datetime
from typing import Literal

from typing import Annotated

from pydantic import BaseModel, StringConstraints, model_validator

from app.judge.schemas import EvaluationOut
from app.stories.schemas import StoryOut


class CreateRunRequest(BaseModel):
    source_kind: Literal["top_stories", "category", "search"]
    # Trimmed, at most 100 characters, and no control characters.
    source_query: (
        Annotated[
            str,
            StringConstraints(
                strip_whitespace=True, max_length=100, pattern=r"^[^\x00-\x1f\x7f]*$"
            ),
        ]
        | None
    ) = None

    @model_validator(mode="after")
    def _query_required_for_category_and_search(self):
        if self.source_kind in ("category", "search") and not self.source_query:
            raise ValueError("source_query is required for category and search runs")

        return self


class RunSummary(BaseModel):
    id: uuid.UUID
    status: str
    source_kind: str
    source_query: str | None = None
    error: str | None = None
    created_at: datetime
    story_count: int = 0
    is_busy: bool = False


class RunDetail(BaseModel):
    id: uuid.UUID
    status: str
    source_kind: str
    source_query: str | None = None
    error: str | None = None
    created_at: datetime
    stories: list[StoryOut]
    scout_report: dict | None = None
    scout_evaluation: EvaluationOut | None = None
    scout_seconds: float | None = None
