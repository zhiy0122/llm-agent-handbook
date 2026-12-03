from __future__ import annotations

from models import Evaluation, Note, NoteStats, ReportDraft


def _grounding(notes: list[Note], draft: ReportDraft) -> tuple[int, list[str]]:
    note_map = {note.id: note for note in notes}
    invalid: list[str] = []
    for conclusion in draft.conclusions:
        note = note_map.get(conclusion.note_id)
        if note is None:
            invalid.append(f"{conclusion.note_id}（笔记不在本周范围）")
            continue
        if not conclusion.evidence:
            invalid.append(f"{conclusion.note_id}（缺少原文依据）")
            continue
        if not all(item and item in note.content for item in conclusion.evidence):
            invalid.append(f"{conclusion.note_id}（原文中找不到依据）")
    if invalid:
        return 0, ["无原文依据的结论：" + "、".join(invalid)]
    return 10, []


def _citation(draft: ReportDraft) -> tuple[int, list[str]]:
    bad = [
        conclusion.note_id
        for conclusion in draft.conclusions
        if f"[{conclusion.note_id}]" not in conclusion.text
    ]
    if bad:
        return 0, ["结论缺少来源引用：" + "、".join(bad)]
    return 10, []


def _coverage(notes: list[Note], draft: ReportDraft) -> tuple[int, list[str]]:
    expected = {note.id for note in notes}
    summary_ids = {summary.note_id for summary in draft.summaries}
    conclusion_ids = {conclusion.note_id for conclusion in draft.conclusions}
    missing_summary = expected - summary_ids
    missing_conclusion = expected - conclusion_ids
    if missing_summary:
        return 0, ["缺少摘要：" + "、".join(sorted(missing_summary))]
    if missing_conclusion:
        return 5, ["以下笔记没有结论：" + "、".join(sorted(missing_conclusion))]
    return 10, []


def _stats_coverage(notes: list[Note], stats: list[NoteStats]) -> tuple[int, list[str]]:
    stat_map = {item.id: item for item in stats}
    missing = [note.id for note in notes if note.id not in stat_map]
    if missing:
        return 0, ["统计脚本没有覆盖：" + "、".join(missing)]
    mismatched = [
        note.id
        for note in notes
        if stat_map[note.id].title != note.title or stat_map[note.id].tags != note.tags
    ]
    if mismatched:
        return 5, ["统计结果与笔记元数据不一致：" + "、".join(mismatched)]
    return 10, []


def _length(draft: ReportDraft) -> tuple[int, list[str]]:
    if not (1 <= len(draft.summaries) <= 50 and 1 <= len(draft.conclusions) <= 100):
        return 5, ["摘要或结论数量超出合理范围"]
    return 10, []


def evaluate_draft(
    notes: list[Note], stats: list[NoteStats], draft: ReportDraft
) -> Evaluation:
    grounding, grounding_feedback = _grounding(notes, draft)
    citation, citation_feedback = _citation(draft)
    coverage, coverage_feedback = _coverage(notes, draft)
    stats_score, stats_feedback = _stats_coverage(notes, stats)
    length, length_feedback = _length(draft)

    scores = {
        "grounding": grounding,
        "citation": citation,
        "coverage": coverage,
        "stats": stats_score,
        "length": length,
    }
    total = round(sum(scores.values()) / len(scores), 1)
    passed = grounding == 10 and citation == 10 and total >= 8
    feedback = grounding_feedback + citation_feedback + coverage_feedback + stats_feedback + length_feedback
    return Evaluation(scores=scores, total=total, passed=passed, feedback=feedback)
