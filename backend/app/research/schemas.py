from pydantic import BaseModel, Field


class SourceDocument(BaseModel):
    url: str
    fetch_status: str  # "ok" | "blocked" | "error" | "skipped" | "not_allowed"
    char_count: int = 0
    # The page text. Kept for the judge; excluded from model_dump so it never
    # reaches the API payload.
    excerpt: str = Field(default="", exclude=True)


class ResearchBrief(BaseModel):
    background: str
    key_facts: list[str]
    open_questions: list[str]
    fact_check_flags: list[str]
    sources: list[SourceDocument]
