#!/usr/bin/env python3
"""Calculate the next review date using an Ebbinghaus-style spaced repetition schedule."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, timedelta
from typing import Literal

Quality = Literal["poor", "fair", "good", "excellent"]

BASE_DAYS: dict[str, int] = {
    "poor": 1,
    "fair": 3,
    "good": 7,
    "excellent": 14,
}


def interval_days(quality: str, streak: int = 0) -> int:
    if quality not in BASE_DAYS:
        raise ValueError("quality 必须是 poor/fair/good/excellent")
    if streak < 0:
        raise ValueError("streak 不能为负数")
    days = BASE_DAYS[quality]
    if streak >= 3 and quality in {"good", "excellent"}:
        days += 3
    if quality == "poor":
        days = 1
    return days


def next_date(last_review: str, quality: str, streak: int = 0) -> str:
    try:
        last = date.fromisoformat(last_review)
    except ValueError as exc:
        raise ValueError("last_review 必须是 YYYY-MM-DD") from exc
    return (last + timedelta(days=interval_days(quality, streak))).isoformat()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="艾宾浩斯复习间隔计算")
    parser.add_argument("--last", required=True, help="最近一次复习日期 YYYY-MM-DD")
    parser.add_argument("--quality", required=True, choices=sorted(BASE_DAYS))
    parser.add_argument("--streak", type=int, default=0)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        days = interval_days(args.quality, args.streak)
        upcoming = next_date(args.last, args.quality, args.streak)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    payload = {
        "last_review": args.last,
        "quality": args.quality,
        "streak": args.streak,
        "interval_days": days,
        "next_review": upcoming,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    print(f"质量：{args.quality}；间隔：{days} 天；下次复习：{upcoming}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
