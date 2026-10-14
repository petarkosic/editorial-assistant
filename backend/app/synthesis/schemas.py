from datetime import datetime

from pydantic import BaseModel, Field


class DraftOut(BaseModel):
    headline: str = Field(..., min_length=1)
    lede: str = Field(..., min_length=1)
    body: list[str] = Field(..., min_length=1)
    key_points: list[str] = Field(default_factory=list)
    sources_cited: list[str] = Field(default_factory=list)


class ArticleDraft(BaseModel):
    headline: str
    lede: str
    body: list[str]
    key_points: list[str]
    sources_cited: list[str]
    based_on_title: str
    generated_at: datetime
    # True once an editor has changed the draft, so the judge score (which
    # was computed on the original text) can be labelled as such.
    edited: bool = False
