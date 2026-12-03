from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Style = Literal["formal", "concise", "friendly"]
Intent = Literal["proofread", "rewrite", "summarize"]


class Request(BaseModel):
    id: str = Field(min_length=1, max_length=40)
    text: str = Field(min_length=10, max_length=2000)
    style: Style = "formal"
    audience: str = Field(default="通用读者", max_length=60)
    must_keep: list[str] = Field(default_factory=list)
    intent: Intent | None = None


class Draft(BaseModel):
    text: str
    round: int
    generator: str


class Evaluation(BaseModel):
    scores: dict[str, int]
    total: float
    passed: bool
    feedback: list[str] = Field(default_factory=list)


class Result(BaseModel):
    task_id: str
    route: Intent
    rounds: int
    draft: Draft
    evaluation: Evaluation
    status: Literal["pending_approval", "approved", "needs_review"]
    trace_path: str
