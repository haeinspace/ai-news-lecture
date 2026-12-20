#!/usr/bin/env python3
"""data/shorts-*.json 을 최근 7일치 모아 shorts.json 으로 생성.

- 저장소 루트에 shorts.json 출력 (UTF-8, json.dump 구조적 검증 내장)
- items는 최신 날짜 먼저, 같은 날짜 안에서는 id 순
- 항목 필드는 data/shorts-*.json 스키마 그대로 유지
"""
import json
import glob
import os
import sys
from datetime import datetime, timedelta, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "shorts.json")
DAYS = 7  # 최근 7일치


def main() -> int:
    today = datetime.now(timezone(timedelta(hours=9))).date()
    cutoff = today - timedelta(days=DAYS - 1)

    items = []
    for path in sorted(glob.glob(os.path.join(BASE, "data", "shorts-*.json"))):
        with open(path, encoding="utf-8") as f:
            entries = json.load(f)
        for e in entries:
            try:
                d = datetime.strptime(e["date"], "%Y-%m-%d").date()
            except (KeyError, ValueError):
                continue
            if d < cutoff:
                continue
            items.append(e)

    items.sort(key=lambda x: (x.get("date", ""), x.get("id", "")), reverse=True)

    now = datetime.now(timezone(timedelta(hours=9))).replace(microsecond=0)
    doc = {"updated_at": now.isoformat(), "items": items}

    text = json.dumps(doc, ensure_ascii=False, indent=2)
    json.loads(text)

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text + "\n")

    print(f"shorts.json 생성 완료: {len(items)}개 항목 (최근 {DAYS}일: {cutoff} ~ {today})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
