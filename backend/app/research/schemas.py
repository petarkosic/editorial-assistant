from pydantic import BaseModel, Field, field_validator


class SourceDocument(BaseModel):
    url: str
    fetch_status: str  # "ok" | "blocked" | "error" | "skipped" | "not_allowed"
    char_count: int = 0
    # The page text. Kept for the judge; excluded from model_dump so it never
    # reaches the API payload.
    excerpt: str = Field(default="", exclude=True)


class FinishArgs(BaseModel):
    """The validated arguments of the model's `finish_research` call."""

    background: str = ""
    key_facts: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    fact_check_flags: list[str] = Field(default_factory=list)

    # A model often omits an empty list or sends null for it; both mean "none".
    # Wrong types (a string, numbers) still fail validation.
    @field_validator("key_facts", "open_questions", "fact_check_flags", mode="before")
    @classmethod
    def _none_is_empty(cls, value):
        return [] if value is None else value

    @field_validator("background", mode="before")
    @classmethod
    def _none_background(cls, value):
        return "" if value is None else value


class ResearchBrief(BaseModel):
    background: str
    key_facts: list[str]
    open_questions: list[str]
    fact_check_flags: list[str]
    sources: list[SourceDocument]
