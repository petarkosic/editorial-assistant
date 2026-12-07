from pydantic import BaseModel, Field


class EvaluationScore(BaseModel):
    criterion: str
    score: int = Field(..., ge=1, le=5)
    reasoning: str


class JudgeOut(BaseModel):
    """What the model returns. No overall score: code computes it from `scores`."""

    scores: list[EvaluationScore]
    strengths: list[str]
    weaknesses: list[str]
    suggestions: str


class StageEvaluation(BaseModel):
    """A judged stage: the model's output plus the overall score computed from it."""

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
