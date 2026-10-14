from pydantic import BaseModel


class SourceDocument(BaseModel):
    url: str
    fetch_status: str  # "ok" | "blocked" | "error" | "skipped" | "not_allowed"
    char_count: int = 0


class ResearchBrief(BaseModel):
    background: str
    key_facts: list[str]
    open_questions: list[str]
    fact_check_flags: list[str]
    sources: list[SourceDocument]
