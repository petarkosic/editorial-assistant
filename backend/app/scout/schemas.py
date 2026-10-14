from datetime import datetime

from pydantic import BaseModel, Field


class NewsArticle(BaseModel):
    title: str
    link: str
    pub_date: datetime | None = None
    source: str = "Unknown"
    description: list[str] = Field(default_factory=list)


class ScoutItem(BaseModel):
    id: int
    importance_score: int = Field(..., ge=1, le=10)
    summary: str
    reasoning: str | None = None


class ScoutOut(BaseModel):
    findings: list[ScoutItem]


class AnalysisResult(BaseModel):
    importance_score: int = Field(..., ge=1, le=10)
    summary: str
    original_title: str
    original_link: str
    reasoning: str | None = None
    description: list[str] = Field(default_factory=list)
    source: str = "Unknown"
    pub_date: datetime | None = None


class ScoutReport(BaseModel):
    generated_at: datetime
    analyzed_articles: int
    important_findings: list[AnalysisResult]
    # Headlines the scout read but did not keep, so the judge can check that
    # nothing important was dropped. Empty on reports saved before this existed.
    excluded_articles: list[str] = Field(default_factory=list)
