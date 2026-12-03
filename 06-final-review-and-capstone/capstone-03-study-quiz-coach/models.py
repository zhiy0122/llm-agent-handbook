from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Quality = Literal["poor", "fair", "good", "excellent"]
Difficulty = Literal["easy", "medium", "hard"]
RecordStatus = Literal["new", "learning", "mastered"]


class Card(BaseModel):
    id: str = Field(pattern=r"^card-\d{3}$")
    topic: str
    question: str
    answer_keywords: list[str] = Field(min_length=1)
    difficulty: Difficulty
    tags: list[str] = Field(default_factory=list)


class Record(BaseModel):
    card_id: str = Field(pattern=r"^card-\d{3}$")
    mastery: int = Field(ge=0, le=100)
    streak: int = Field(ge=0)
    last_review: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    next_review: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    attempts: int = Field(ge=0)
    status: RecordStatus


class RecordUpdate(BaseModel):
    card_id: str = Field(pattern=r"^card-\d{3}$")
    mastery: int = Field(ge=0, le=100)
    streak: int = Field(ge=0)
    quality: Quality
    last_review: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    next_review: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    attempts: int = Field(ge=1)
    status: RecordStatus


class ExplanationEvaluation(BaseModel):
    scores: dict[str, int]
    total: float
    passed: bool
    feedback: list[str] = Field(default_factory=list)


class RoundResult(BaseModel):
    card_id: str
    round_no: int
    kind: Literal["question", "followup"]
    explanation: str
    evaluation: ExplanationEvaluation


class CardSession(BaseModel):
    card_id: str
    topic: str
    question: str
    rounds: list[RoundResult]
    quality: Quality
    mastery: int
    streak: int
    next_review: str
    status: RecordStatus


class SessionResult(BaseModel):
    today: str
    cards: list[CardSession]
    status: Literal["planned", "pending_confirmation", "applied", "needs_review"]
    applied: list[str]
    trace_path: str
