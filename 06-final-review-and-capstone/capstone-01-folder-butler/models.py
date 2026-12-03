from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["docs", "images", "archives", "code", "data", "other"]


class FileInfo(BaseModel):
    path: str
    name: str
    suffix: str
    category: Category
    size: int


class NameAudit(BaseModel):
    path: str
    issues: list[str] = Field(default_factory=list)
    suggested: str


class ArchiveAction(BaseModel):
    source: str
    target: str
    category: Category
    reason: str
    needs_confirmation: bool = True


class Skipped(BaseModel):
    path: str
    reason: str


class Plan(BaseModel):
    root: str
    files: list[FileInfo]
    audits: list[NameAudit]
    actions: list[ArchiveAction]
    skipped: list[Skipped]


class Evaluation(BaseModel):
    scores: dict[str, int]
    total: float
    passed: bool
    feedback: list[str] = Field(default_factory=list)


class RunResult(BaseModel):
    root: str
    plan: Plan
    evaluation: Evaluation
    status: Literal["planned", "pending_confirmation", "applied", "partial", "blocked", "nothing_to_do"]
    applied: list[str]
    trace_path: str
