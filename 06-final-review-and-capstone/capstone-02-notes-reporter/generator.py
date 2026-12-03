from __future__ import annotations

from models import Conclusion, Note, NoteStats, ReportDraft, Summary

UNSUPPORTED_TEXT = "团队计划在下周发布全新版本并立即全员推广 [note-999]"
UNSUPPORTED_EVIDENCE = ["下周发布全新版本并立即全员推广"]


def _first_bullet(content: str) -> str:
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        if stripped.startswith("- "):
            return stripped[2:].strip()
        if stripped and not stripped.startswith("---"):
            return stripped
    return "（这篇笔记没有可提取的要点）"


def build_draft(
    notes: list[Note],
    stats: list[NoteStats],
    tag_counts: dict[str, int],
    *,
    start: str,
    end: str,
    round_no: int,
    include_unsupported: bool,
) -> ReportDraft:
    summaries: list[Summary] = []
    conclusions: list[Conclusion] = []

    for note in notes:
        bullet = _first_bullet(note.content)
        citation = f"[{note.id}]"
        summaries.append(Summary(note_id=note.id, title=note.title, text=bullet))
        conclusions.append(
            Conclusion(note_id=note.id, text=f"{bullet} {citation}", evidence=[bullet])
        )

    if include_unsupported:
        conclusions.append(
            Conclusion(note_id="note-999", text=UNSUPPORTED_TEXT, evidence=UNSUPPORTED_EVIDENCE)
        )

    return ReportDraft(
        start=start,
        end=end,
        title=f"个人笔记周报（{start} ~ {end}）",
        summaries=summaries,
        conclusions=conclusions,
        tag_counts=dict(sorted(tag_counts.items(), key=lambda item: (-item[1], item[0]))),
        round_no=round_no,
    )


def render_report(draft: ReportDraft) -> str:
    lines = [f"# {draft.title}", ""]
    if draft.tag_counts:
        top_tags = "、".join(f"{tag}（{count}）" for tag, count in draft.tag_counts.items())
        lines.append(f"## 本周关注点\n\n{top_tags}\n")

    lines.append("## 每篇笔记摘要")
    for summary in draft.summaries:
        lines.append(f"\n### {summary.title} [{summary.note_id}]\n")
        lines.append(f"- {summary.text} [{summary.note_id}]")

    lines.append("\n## 本周结论")
    for conclusion in draft.conclusions:
        lines.append(f"- {conclusion.text}")

    lines.append("\n## 下一步\n")
    lines.append("- 保留原始笔记，复盘时按引用回查原文。")
    return "\n".join(lines).strip() + "\n"
