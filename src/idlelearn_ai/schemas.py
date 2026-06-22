from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class DimensionScore(BaseModel):
    score: int = Field(..., ge=0)
    comment: str


class DimensionScores(BaseModel):
    completeness: DimensionScore
    logic: DimensionScore
    accuracy: DimensionScore
    depth: DimensionScore
    expression: DimensionScore
    actionability: DimensionScore


class AIReviewResult(BaseModel):
    total_score: int = Field(..., ge=0)
    max_score: int = Field(..., gt=0)
    dimension_scores: DimensionScores
    summary: str
    strengths: list[str]
    weaknesses: list[str]
    key_issues: list[str]
    next_steps: str

    def is_passing(self, threshold: int = 70) -> bool:
        ratio = self.total_score / self.max_score if self.max_score else 0
        return ratio >= threshold / 100


class AIReviewRecord(BaseModel):
    provider: str
    model: str
    prompt_version: str
    total_score: int
    max_score: int
    dimension_scores: dict[str, Any]
    summary: str
    strengths: list[str]
    weaknesses: list[str]
    key_issues: list[str]
    next_steps: str
    raw_request: dict[str, Any] | None = None
    raw_response: dict[str, Any] | None = None
    processing_time_ms: int | None = None
    status: str = "success"
    error_message: str | None = None
