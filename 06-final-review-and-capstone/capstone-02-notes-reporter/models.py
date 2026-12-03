from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

NoteId = str


class NoteMeta(BaseModel):
    id: NoteId = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    title: str
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    tags: list[str] = Field(default_factory=list)


class Note(BaseModel):
    id: NoteId = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    title: str
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    tags: list[str] = Field(default_factory=list)
    content: str = Field(min_length=1)


class NoteStats(BaseModel):
    id: NoteId
    title: str
    date: str
    tags: list[str] = Field(default_factory=list)
    words: int = Field(ge=0)
    lines: int = Field(ge=0)


class Summary(BaseModel):
    note_id: NoteId
    title: str
    text: str


class Conclusion(BaseModel):
    note_id: NoteId
    text: str
    evidence: list[str] = Field(default_factory=list)


class ReportDraft(BaseModel):
    start: str
    end: str
    title: str
    summaries: list[Summary]
    conclusions: list[Conclusion]
    tag_counts: dict[str, int]
    round_no: int


class Evaluation(BaseModel):
    scores: dict[str, int]
    total: float
    passed: bool
    feedback: list[str] = Field(default_factory=list)


class RunResult(BaseModel):
    start: str
    end: str
    report: ReportDraft
    content: str
    evaluation: Evaluation
    status: Literal["drafted", "pending_confirmation", "archived", "needs_review"]
    archived_path: str | None = None
    trace_path: str
