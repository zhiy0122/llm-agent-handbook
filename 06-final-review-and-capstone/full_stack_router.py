from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Need:
    name: str
    reusable: bool = False
    external: bool = False
    steps: int = 1
    autonomous: bool = False
    risk: str = "low"
    notes: list[str] = field(default_factory=list)


def choose_layers(need: Need) -> list[str]:
    layers = ["Prompt"]
    if need.reusable:
        layers.append("Skill")
    if need.external:
        layers.append("MCP")
    if need.steps > 1:
        layers.append("Workflow")
    if need.autonomous:
        layers.append("Agent")
    if need.risk == "high":
        layers.append("HITL + Guardrail")
    layers.append("Trace + Eval")
    return layers


def explain(need: Need) -> str:
    layers = choose_layers(need)
    return f"{need.name}: " + " -> ".join(layers)


CASES = [
    Need("整理下载文件夹", reusable=True, external=True, steps=4, risk="high"),
    Need("把零散笔记汇总成周报", reusable=True, external=True, steps=5, risk="high"),
    Need("根据错题本出题并追问", reusable=True, external=True, steps=6, autonomous=False, risk="medium"),
    Need("给一段文案改语气", steps=1, risk="low"),
    Need("回答一个通用知识问题", steps=1, risk="low"),
]

if __name__ == "__main__":
    for case in CASES:
        print(explain(case))
