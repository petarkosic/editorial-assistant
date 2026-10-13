import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.judge.schemas import EvaluationOut
from app.stories.schemas import StoryOut


class CreateRunRequest(BaseModel):
    source_kind: Literal["top_stories", "category", "search"]
    source_query: str | None = None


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
