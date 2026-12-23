#!/usr/bin/env python3
"""Append validated shorts entries to data/shorts-YYYY-MM.json.

Usage: python3 scripts/append_shorts.py /tmp/shorts_new.json

- Never rewrites existing entries.
- Mechanically validates the fixed entry schema (6 score keys, total == sum,
  top3 needs script + scenes, dedupe on id / article_url / video_url / title).
- Month file is derived from each entry's `date` field.
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

CATEGORIES = {"실험·시연", "일상 활용", "사회 이슈", "연구·발견", "제품·기능"}
SCORE_KEYS = ["화제성", "의외성", "대중성", "시각화 가능성", "일상생활 연관성", "정보 신뢰성"]
REQUIRED = ["id", "date", "published_at", "category", "title", "summary", "why", "hook",
            "scores", "total", "metrics", "article_url", "video_url", "official_url",
            "verification", "top3", "cautions"]


def norm_title(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower()
    return re.sub(r"[^0-9a-z가-힣]", "", s)


def fail(msg: str) -> None:
    print(f"VALIDATION ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def check_url(u, field, eid, allow_none=False):
    if u is None:
        if allow_none:
            return
        fail(f"{eid}: {field} is null (not allowed)")
    if not isinstance(u, str) or not re.match(r"^https?://[^/]+/.+", u):
        fail(f"{eid}: {field} must be an individual page URL, got {u!r}")


def validate(e, existing):
    eid = e.get("id", "<no id>")
    for f in REQUIRED:
        if f not in e:
            fail(f"{eid}: missing field {f}")

    if not re.match(r"^\d{4}-\d{2}-\d{2}-\d{2}$", str(e["id"])):
        fail(f"{eid}: id must be YYYY-MM-DD-NN")
    if e["id"][:10] != e["date"]:
        fail(f"{eid}: id date prefix must match date field")

    if e["category"] not in CATEGORIES:
        fail(f"{eid}: category {e['category']!r} not in {sorted(CATEGORIES)}")

    sc = e["scores"]
    if not isinstance(sc, dict) or set(sc.keys()) != set(SCORE_KEYS):
        fail(f"{eid}: scores keys must be exactly {SCORE_KEYS}, got {list(sc) if isinstance(sc, dict) else sc}")
    for k, v in sc.items():
        if not isinstance(v, int) or not 1 <= v <= 5:
            fail(f"{eid}: score {k}={v!r} must be int 1..5")
    if e["total"] != sum(sc.values()):
        fail(f"{eid}: total {e['total']} != sum of scores {sum(sc.values())}")

    m = e["metrics"]
    if not isinstance(m, dict) or set(m.keys()) != {"views", "likes", "status", "note"}:
        fail(f"{eid}: metrics keys must be views/likes/status/note")
    if m["status"] not in {"확인", "미확인"}:
        fail(f"{eid}: metrics.status must be 확인 or 미확인")
    if m["status"] == "미확인" and (m["views"] is not None or m["likes"] is not None):
        fail(f"{eid}: status 미확인 requires views/likes null")

    if e["verification"] not in {"verified", "unverified_but_fun"}:
        fail(f"{eid}: verification must be verified or unverified_but_fun")

    check_url(e["article_url"], "article_url", eid)
    check_url(e["video_url"], "video_url", eid, allow_none=True)
    check_url(e["official_url"], "official_url", eid, allow_none=True)

    if not isinstance(e["top3"], bool):
        fail(f"{eid}: top3 must be boolean")

    if e["top3"]:
        if not isinstance(e.get("script"), str) or len(e["script"]) < 100:
            fail(f"{eid}: top3 entry needs a full script")
        scenes = e.get("scenes")
        if not isinstance(scenes, list) or len(scenes) != 6:
            fail(f"{eid}: top3 entry needs exactly 6 scenes")
        for i, s in enumerate(scenes, 1):
            for f in ("n", "time", "narration", "caption", "visual", "image_prompt"):
                if f not in s or s[f] in (None, ""):
                    fail(f"{eid}: scene {i} missing {f}")
            if s["n"] != i:
                fail(f"{eid}: scene numbering must be 1..6, got {s['n']} at position {i}")
            if "3d blender" not in s["image_prompt"].lower():
                fail(f"{eid}: scene {i} image_prompt must state 3D Blender style (English)")
            if re.search(r"[\u4e00-\u9fff]", s["narration"] + s["caption"]):
                fail(f"{eid}: scene {i} narration/caption contains Hanja (use Hangul)")
    else:
        for f in ("script", "scenes"):
            if e.get(f) not in (None, ""):
                fail(f"{eid}: non-top3 entries must omit script/scenes (got {f})")

    for f in ("title", "summary", "why", "hook", "cautions"):
        if re.search(r"[\u4e00-\u9fff]", str(e[f])):
            fail(f"{eid}: {f} contains Hanja (use Hangul)")

    # dedupe
    ids = {x["id"] for x in existing}
    urls = {x.get("article_url") for x in existing} | {x.get("video_url") for x in existing}
    titles = {norm_title(x["title"]) for x in existing}
    if e["id"] in ids:
        fail(f"{eid}: duplicate id")
    if e["article_url"] in urls:
        fail(f"{eid}: duplicate article_url {e['article_url']}")
    if e["video_url"] and e["video_url"] in urls:
        fail(f"{eid}: duplicate video_url {e['video_url']}")
    nt = norm_title(e["title"])
    if nt in titles:
        fail(f"{eid}: duplicate normalized title")
    for x in existing:
        other = norm_title(x["title"])
        if other and (nt in other or other in nt):
            fail(f"{eid}: title too close to existing {x['id']} ({x['title'][:40]})")


def main():
    if len(sys.argv) != 2:
        fail("usage: append_shorts.py <new_entries.json>")
    new = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    if not isinstance(new, list) or not new:
        fail("input must be a non-empty JSON array")

    # group by month file
    by_month = {}
    for e in new:
        by_month.setdefault(e["date"][:7], []).append(e)

    total_added = 0
    for month, entries in sorted(by_month.items()):
        path = DATA / f"shorts-{month}.json"
        existing = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        seen_ids = set()
        for e in entries:
            if e["id"] in seen_ids:
                fail(f"{e['id']}: duplicate id inside batch")
            seen_ids.add(e["id"])
            validate(e, existing)
            existing.append(e)
        # per-day constraints: <= 10 entries, <= 3 top3
        days = Counter(x["date"] for x in existing)
        for d, c in days.items():
            if c > 10:
                fail(f"{d}: {c} entries exceeds daily max 10")
        top3 = Counter(x["date"] for x in existing if x.get("top3"))
        for d, c in top3.items():
            if c > 3:
                fail(f"{d}: {c} top3 entries exceeds 3")

        path.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{path.name}: +{len(entries)} -> {len(existing)} entries")
        total_added += len(entries)

    print(f"OK added {total_added}")


if __name__ == "__main__":
    main()
