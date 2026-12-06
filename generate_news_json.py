#!/usr/bin/env python3
"""data/entries-*.json 을 최근 7일치 모아 news.json 으로 생성.

- 저장소 루트에 news.json 출력 (UTF-8, json.dump로 구조적 검증 내장)
- items는 최신 날짜 먼저, 같은 날짜 안에서는 id 순
- category: news/story/paper 그대로, confidence -> verified/unverified_fun 매핑
- tip은 why_interesting 사용, source_name은 source_url 도메인
- related는 extra_links(title/url/comment -> title/url/note) 매핑
"""
import json
import glob
import os
import re
import sys
from datetime import datetime, timedelta, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "news.json")
DAYS = 7  # 최근 7일치


def domain_of(url: str) -> str:
    m = re.match(r"https?://([^/]+)", url)
    if not m:
        return ""
    host = m.group(1)
    return host[4:] if host.startswith("www.") else host


def main() -> int:
    today = datetime.now(timezone(timedelta(hours=9))).date()
    cutoff = today - timedelta(days=DAYS - 1)

    items = []
    for path in sorted(glob.glob(os.path.join(BASE, "data", "entries-*.json"))):
        with open(path, encoding="utf-8") as f:
            entries = json.load(f)
        for e in entries:
            try:
                d = datetime.strptime(e["date"], "%Y-%m-%d").date()
            except (KeyError, ValueError):
                continue
            if d < cutoff:
                continue
            confidence = e.get("confidence", "verified")
            items.append({
                "id": e["id"],
                "date": e["date"],
                "category": e.get("category", "news"),
                "title": e.get("title", ""),
                "summary": e.get("summary", ""),
                "tip": e.get("why_interesting", ""),
                "source_name": domain_of(e.get("source_url", "")),
                "source_url": e.get("source_url", ""),
                "verified": confidence == "verified",
                "unverified_fun": confidence == "unverified_but_fun",
                "related": [
                    {"title": r.get("title", ""), "url": r.get("url", ""), "note": r.get("comment", "")}
                    for r in e.get("extra_links", [])
                ],
            })

    items.sort(key=lambda x: (x["date"], x["id"]), reverse=True)

    now = datetime.now(timezone(timedelta(hours=9))).replace(microsecond=0)
    doc = {"updated_at": now.isoformat(), "items": items}

    # 저장 전 구조 검증 (문자열 더미 덤프가 아니라 재파싱 검사)
    text = json.dumps(doc, ensure_ascii=False, indent=2)
    json.loads(text)

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text + "\n")

    print(f"news.json 생성 완료: {len(items)}개 항목 (최근 {DAYS}일: {cutoff} ~ {today})")
    return 0


if __name__ == "__main__":
    sys.exit(main())