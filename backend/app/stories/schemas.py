import uuid

from pydantic import BaseModel, Field

from app.judge.schemas import EvaluationOut


class StoryOut(BaseModel):
    id: uuid.UUID
    status: str
    selected: bool
    finding: dict


class SelectStoriesRequest(BaseModel):
    story_ids: list[str] = Field(..., min_length=1)


class UpdateDraftRequest(BaseModel):
    """The editable parts of a draft. Server-owned fields are never accepted."""

    headline: str = Field(..., min_length=1)
    lede: str = Field(..., min_length=1)
    body: list[str] = Field(..., min_length=1)
    key_points: list[str] = Field(default_factory=list)
    sources_cited: list[str] = Field(default_factory=list)


class StoryDetail(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID
    status: str
    finding: dict
    selected: bool
    error: str | None
    research_brief: dict | None = None
    research_trace: dict | None = None
    research_evaluation: EvaluationOut | None = None
    article_draft: dict | None = None
    draft_evaluation: EvaluationOut | None = None
    research_seconds: float | None = None
    synthesis_seconds: float | None = None
