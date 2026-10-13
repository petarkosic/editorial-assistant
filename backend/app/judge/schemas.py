from pydantic import BaseModel, Field


class EvaluationScore(BaseModel):
    criterion: str
    score: int = Field(..., ge=1, le=5)
    reasoning: str


class StageEvaluation(BaseModel):
    """What the judge returns for one stage."""

    overall_score: float = Field(..., ge=1, le=5)
    scores: list[EvaluationScore]
    strengths: list[str]
    weaknesses: list[str]
    suggestions: str


class EvaluationScoreOut(BaseModel):
    criterion: str
    score: int
    reasoning: str


class EvaluationOut(BaseModel):
    """A stored evaluation, as the API serves it."""

    stage: str
    overall_score: float
    scores: list[EvaluationScoreOut]
    strengths: list[str]
    weaknesses: list[str]
    suggestions: str
