from __future__ import annotations

from pathlib import Path

from models import ArchiveAction, FileInfo, NameAudit, Plan, Skipped


def _unique_target(root: Path, category: str, base: str, used: set[str]) -> str:
    candidate = f"archive/{category}/{base}"
    if not (root / candidate).exists() and candidate not in used:
        used.add(candidate)
        return candidate
    stem = Path(base).stem
    suffix = Path(base).suffix
    index = 1
    while True:
        candidate = f"archive/{category}/{stem}-{index}{suffix}"
        if not (root / candidate).exists() and candidate not in used:
            used.add(candidate)
            return candidate
        index += 1


def build_plan(root: Path, files: list[FileInfo], audits: list[NameAudit]) -> Plan:
    audit_map = {item.path: item for item in audits}
    actions: list[ArchiveAction] = []
    skipped: list[Skipped] = []
    used: set[str] = set()

    for item in files:
        if item.category == "other":
            skipped.append(Skipped(path=item.path, reason="未知扩展名，转人工判断"))
            continue
        audit = audit_map.get(item.path)
        if audit is None:
            skipped.append(Skipped(path=item.path, reason="缺少命名审计结果"))
            continue
        base = audit.suggested if audit.issues else item.name
        target = _unique_target(root, item.category, base, used)
        if audit.issues:
            reason = "命名不合规，按建议名归档：" + "、".join(audit.issues)
        else:
            reason = "命名合规，按扩展名归档"
        actions.append(
            ArchiveAction(
                source=item.path,
                target=target,
                category=item.category,
                reason=reason,
            )
        )

    return Plan(
        root=str(root.resolve()),
        files=files,
        audits=audits,
        actions=actions,
        skipped=skipped,
    )
