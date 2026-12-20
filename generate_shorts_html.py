#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_shorts_html.py — AI 쇼츠 소재 추천 페이지 생성기

data/shorts-*.json 파일을 읽어 다음 페이지를 만든다:
  shorts.html                      오늘의 추천 TOP 3 + 전체 소재 목록(점수순/날짜순) + 검색/분류 필터
  shorts/archive/index.html        월별 아카이브 목록
  shorts/archive/YYYY-MM.html      월 페이지 (날짜별 묶음, TOP3 대본·프롬프트 포함)

이 스크립트는 최초 1회 작성된 것이며 다시 고쳐 쓰지 않는다.
사용법:  python3 generate_shorts_html.py
"""
import json
import html
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
SHORTS_DIR = ROOT / "shorts"
ARCHIVE_DIR = SHORTS_DIR / "archive"

CAT_CLASS = {
    "실험·시연": "experiment",
    "일상 활용": "daily",
    "사회 이슈": "social",
    "연구·발견": "research",
    "제품·기능": "product",
}
CATEGORIES = ["실험·시연", "일상 활용", "사회 이슈", "연구·발견", "제품·기능"]
SCORE_KEYS = ["화제성", "의외성", "대중성", "시각화 가능성", "일상생활 연관성", "정보 신뢰성"]
CONFIDENCE_LABEL = {"verified": "검증됨", "unverified_but_fun": "미검증·재미사례"}

CSS = """
:root {
  --bg: #f6f5f4; --panel: #ffffff; --text: rgba(0,0,0,.95); --muted: #615d59;
  --faint: #a39e98;
  --accent: #0075de;
  --line: rgba(0,0,0,.1);
  --card-shadow: rgba(0,0,0,.04) 0 4px 18px, rgba(0,0,0,.027) 0 2px 7.8px,
    rgba(0,0,0,.02) 0 .8px 2.9px, rgba(0,0,0,.01) 0 .2px 1px;
  --card-shadow-hover: rgba(0,0,0,.06) 0 8px 26px, rgba(0,0,0,.03) 0 3px 10px,
    rgba(0,0,0,.02) 0 1px 3px;
}
* { box-sizing: border-box; }
body { margin: 0; font-family: "Pretendard", "Inter", -apple-system, "Apple SD Gothic Neo",
  "Noto Sans KR", "Malgun Gothic", sans-serif; background: var(--bg); color: var(--text);
  -webkit-font-smoothing: antialiased; }
header { padding: 44px 24px 10px; max-width: 980px; margin: 0 auto; }
header h1 { margin: 0 0 6px; font-size: 1.72rem; font-weight: 700; letter-spacing: -0.5px; }
header h1 a { color: var(--text); text-decoration: none; }
.updated { color: var(--muted); font-size: .85rem; }
nav.sitemenu { margin-top: 16px; display: flex; gap: 20px; font-size: .95rem;
  font-weight: 600; padding-bottom: 12px; border-bottom: 1px solid var(--line); }
nav.sitemenu a { color: var(--muted); text-decoration: none; }
nav.sitemenu a:hover { color: var(--text); text-decoration: underline; }
nav.sitemenu a.here { color: var(--text); }
nav.topnav { margin-top: 12px; font-size: .9rem; }
nav.topnav a { color: var(--accent); margin-right: 16px; text-decoration: none; font-weight: 500; }
nav.topnav a:hover { text-decoration: underline; }
main { max-width: 980px; margin: 0 auto; padding: 14px 24px 56px; }
.controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 16px 0 24px;
  position: sticky; top: 0; z-index: 50; padding: 12px 0 10px;
  background: linear-gradient(var(--bg) 85%, rgba(246,245,244,0)); }
.controls-label { width: 100%; color: var(--muted); font-size: .78rem; font-weight: 600;
  letter-spacing: .3px; margin-bottom: 2px; }
.controls input[type=search] { flex: 1 1 260px; padding: 10px 14px; border-radius: 8px;
  border: 1px solid #dddddd; background: var(--panel); color: var(--text); font-size: .95rem; }
.controls input[type=search]:focus { outline: 2px solid #097fe8; outline-offset: 1px; border-color: transparent; }
.controls input[type=search]::placeholder { color: var(--faint); }
.btn-row { display: flex; gap: 8px; flex-wrap: wrap; }
.filter-btn { padding: 8px 15px; border-radius: 999px; border: 1px solid var(--line);
  background: var(--panel); color: var(--muted); cursor: pointer; font-size: .86rem;
  font-weight: 500; transition: all .15s ease; }
.filter-btn:hover { color: var(--text); border-color: rgba(0,0,0,.25); }
.filter-btn.active { background: #f2f9ff; border-color: transparent; color: #097fe8; font-weight: 600; }
.day-head { display: flex; align-items: baseline; gap: 10px; margin: 18px 0 12px; }
.day-head h2 { margin: 0; font-size: 1.05rem; font-weight: 700; letter-spacing: -0.3px; }
.day-head .day-sub { color: var(--faint); font-size: .78rem; }
details.card { background: var(--panel); border: 1px solid var(--line);
  border-radius: 10px; margin-bottom: 8px; box-shadow: var(--card-shadow); }
details.card:hover { box-shadow: var(--card-shadow-hover); }
details.card summary { list-style: none; cursor: pointer; display: flex; align-items: center;
  gap: 10px; padding: 12px 16px; outline-offset: -2px; }
details.card summary::-webkit-details-marker { display: none; }
details.card summary::after { content: "▸"; color: var(--faint); font-size: .8rem;
  margin-left: auto; transition: transform .15s ease; flex: 0 0 auto; }
details.card[open] summary::after { transform: rotate(90deg); }
details.card summary .row-date { color: var(--faint); font-size: .76rem; flex: 0 0 auto; }
details.card summary .row-title { font-weight: 600; font-size: .95rem; line-height: 1.4;
  letter-spacing: -0.2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
details.card .body { padding: 2px 18px 14px 18px; border-top: 1px solid var(--line); }
.score-pill { padding: 3px 10px; border-radius: 999px; background: #f0efee; color: var(--text);
  font-weight: 700; font-size: .74rem; flex: 0 0 auto; }
.rank { color: var(--muted); font-size: .76rem; font-weight: 700; flex: 0 0 auto; }
.cat-badge { padding: 3px 10px; border-radius: 999px; font-weight: 600; font-size: .7rem;
  letter-spacing: .1px; flex: 0 0 auto; }
.cat-badge.experiment { background: #f2f9ff; color: #097fe8; }
.cat-badge.daily { background: #eefaf1; color: #157a2c; }
.cat-badge.social { background: #fff4ec; color: #b64b00; }
.cat-badge.research { background: #f3efff; color: #6b4bd6; }
.cat-badge.product { background: #eaf6f8; color: #0e7490; }
.hook { font-weight: 700; font-size: .95rem; margin: 12px 0 8px; padding: 10px 12px;
  background: #fbfbfa; border-radius: 8px; border: 1px dashed rgba(0,0,0,.16); line-height: 1.55; }
.card .summary { margin: 0 0 9px; line-height: 1.65; font-size: .93rem; color: var(--text); }
.card .why { margin: 0 0 12px; color: #8a5a00; font-size: .87rem; line-height: 1.55;
  background: #fdf7ea; border-radius: 8px; padding: 8px 11px; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0 4px; align-items: center; }
.chip { font-size: .74rem; color: var(--muted); border: 1px solid var(--line);
  border-radius: 999px; padding: 2px 9px; background: #fafaf9; }
.conf { font-size: .73rem; color: var(--muted); border: 1px solid var(--line);
  padding: 2px 9px; border-radius: 999px; background: #fafaf9; }
.metrics-line { color: var(--muted); font-size: .8rem; margin: 6px 0; }
.link-row { display: flex; flex-wrap: wrap; gap: 12px; margin: 10px 0 4px; }
.link-row a { color: var(--accent); font-size: .84rem; text-decoration: none; word-break: break-all; }
.link-row a:hover { text-decoration: underline; }
details.plan { border-top: 1px solid var(--line); margin-top: 10px; }
details.plan > summary { cursor: pointer; padding: 10px 0 6px; font-weight: 600; font-size: .9rem;
  color: var(--text); list-style: none; display: flex; align-items: center; gap: 8px; }
details.plan > summary::-webkit-details-marker { display: none; }
details.plan > summary::after { content: "▸"; margin-left: auto; color: var(--faint); font-size: .8rem; }
details.plan[open] > summary::after { transform: rotate(90deg); }
.script-text { white-space: pre-wrap; font-size: .9rem; line-height: 1.7;
  background: #fbfbfa; border-radius: 8px; padding: 12px 14px; margin: 8px 0; }
.scene { border: 1px solid var(--line); border-radius: 8px; padding: 10px 12px;
  margin: 8px 0; background: #fff; }
.scene-head { display: flex; gap: 8px; align-items: baseline; margin-bottom: 6px;
  font-weight: 700; font-size: .86rem; }
.scene-time { color: var(--faint); font-weight: 400; font-size: .78rem; }
.scene p { margin: 4px 0; font-size: .86rem; line-height: 1.55; }
.scene .lbl { color: var(--muted); font-weight: 600; margin-right: 6px; }
.scene .en { color: #2b4b7a; }
.copy-btn { border: 1px solid var(--line); background: #fff; border-radius: 8px;
  padding: 5px 11px; font-size: .78rem; cursor: pointer; color: var(--text); margin: 4px 0 6px; }
.copy-btn:hover { border-color: rgba(0,0,0,.3); }
.cautions { font-size: .82rem; color: #8a5a00; background: #fdf7ea; border-radius: 8px;
  padding: 8px 11px; margin: 10px 0 4px; line-height: 1.55; }
.month-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 12px; }
.month-list a { display: block; padding: 20px 16px; background: var(--panel);
  border: 1px solid var(--line); border-radius: 12px; color: var(--text);
  text-decoration: none; font-size: 1.05rem; font-weight: 600; letter-spacing: -0.2px;
  box-shadow: var(--card-shadow); transition: box-shadow .15s ease; }
.month-list a:hover { box-shadow: var(--card-shadow-hover); }
.month-list .count { display: block; color: var(--muted); font-size: .8rem;
  font-weight: 400; margin-top: 5px; }
.empty { color: var(--muted); padding: 40px 0; text-align: center; }
footer.page { max-width: 980px; margin: 0 auto; padding: 0 24px 36px;
  color: var(--faint); font-size: .78rem; }
@media (max-width: 600px) {
  header { padding: 28px 16px 8px; }
  header h1 { font-size: 1.4rem; }
  nav.sitemenu { gap: 14px; font-size: .88rem; }
  main { padding: 10px 16px 40px; }
  details.card summary { padding: 10px 12px; gap: 8px; }
  details.card summary .row-title { font-size: .9rem; }
  details.card .body { padding: 2px 14px 12px 14px; }
  .controls { gap: 8px; }
  .filter-btn { padding: 7px 12px; font-size: .82rem; }
  .script-text { font-size: .86rem; }
}
"""

PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>@@TITLE@@</title>
<style>@@CSS@@</style>
</head>
<body>
<header>
  <h1><a href="@@HREF_SHORTS@@">AI 쇼츠 소재 추천</a></h1>
  <div class="updated">마지막 업데이트: @@LAST_UPDATED@@</div>
  <nav class="sitemenu">
    <a href="@@HREF_INDEX@@">AI 뉴스 큐레이션</a>
    <a class="here" href="@@HREF_SHORTS@@">AI 쇼츠 소재 추천</a>
  </nav>
  <nav class="topnav">
    <a href="@@HREF_SHORTS@@">오늘의 추천</a>
    <a href="@@HREF_ARCHIVE@@">날짜별 아카이브</a>
  </nav>
</header>
<main>
@@CONTROLS@@
@@CONTENT@@
</main>
<footer class="page">생성형 AI 활용 강의용 쇼츠 소재 · 생성일 @@GEN_DATE@@</footer>
<script>
(function () {
  var q = document.getElementById('q');
  var catBtns = document.querySelectorAll('.cat-btn');
  var sortBtns = document.querySelectorAll('.sort-btn');
  var cat = 'all';
  function apply() {
    var needle = (q && q.value ? q.value : '').toLowerCase();
    document.querySelectorAll('.card').forEach(function (c) {
      var okCat = cat === 'all' || c.getAttribute('data-category') === cat;
      var hay = (c.getAttribute('data-search') || '').toLowerCase();
      var okText = !needle || hay.indexOf(needle) !== -1;
      var show = okCat && okText;
      c.style.display = show ? '' : 'none';
      if (needle && show && c.tagName === 'DETAILS') c.open = true;
    });
  }
  function sortList(mode) {
    var list = document.getElementById('all-list');
    if (!list) return;
    var kids = Array.prototype.slice.call(list.querySelectorAll(':scope > .card'));
    kids.sort(function (a, b) {
      if (mode === 'score') {
        var d = (+b.getAttribute('data-total')) - (+a.getAttribute('data-total'));
        if (d) return d;
      }
      var da = (b.getAttribute('data-date') || '').localeCompare(a.getAttribute('data-date') || '');
      if (da) return da;
      return (b.getAttribute('data-id') || '').localeCompare(a.getAttribute('data-id') || '');
    });
    kids.forEach(function (k) { list.appendChild(k); });
  }
  if (q) q.addEventListener('input', apply);
  catBtns.forEach(function (b) {
    b.addEventListener('click', function () {
      cat = b.getAttribute('data-f');
      catBtns.forEach(function (x) { x.classList.toggle('active', x === b); });
      apply();
    });
  });
  sortBtns.forEach(function (b) {
    b.addEventListener('click', function () {
      sortBtns.forEach(function (x) { x.classList.toggle('active', x === b); });
      sortList(b.getAttribute('data-sort'));
    });
  });
  function fallbackCopy(text, done) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); done(); } catch (e) {}
    document.body.removeChild(ta);
  }
  document.querySelectorAll('.copy-btn').forEach(function (b) {
    b.addEventListener('click', function (ev) {
      ev.preventDefault();
      ev.stopPropagation();
      var text = b.getAttribute('data-copy') || '';
      var label = b.textContent;
      var done = function () {
        b.textContent = '복사됨';
        setTimeout(function () { b.textContent = label; }, 1200);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () { fallbackCopy(text, done); });
      } else {
        fallbackCopy(text, done);
      }
    });
  });
})();
</script>
</body>
</html>
"""

CONTROLS_HTML = """<div class="controls">
  <span class="controls-label">🔍 검색 · 분류 필터 · 정렬</span>
  <input type="search" id="q" placeholder="제목·내용·후킹 문구 검색…">
  <div class="btn-row">
    <button type="button" class="filter-btn sort-btn active" data-sort="score">점수순</button>
    <button type="button" class="filter-btn sort-btn" data-sort="date">날짜순</button>
  </div>
  <div class="btn-row">
    <button type="button" class="filter-btn cat-btn active" data-f="all">전체</button>
    <button type="button" class="filter-btn cat-btn" data-f="실험·시연">실험·시연</button>
    <button type="button" class="filter-btn cat-btn" data-f="일상 활용">일상 활용</button>
    <button type="button" class="filter-btn cat-btn" data-f="사회 이슈">사회 이슈</button>
    <button type="button" class="filter-btn cat-btn" data-f="연구·발견">연구·발견</button>
    <button type="button" class="filter-btn cat-btn" data-f="제품·기능">제품·기능</button>
  </div>
</div>"""


def load_items():
    items = []
    if DATA_DIR.is_dir():
        for f in sorted(DATA_DIR.glob("shorts-*.json")):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                data = []
            if isinstance(data, list):
                for e in data:
                    if isinstance(e, dict) and e.get("title"):
                        items.append(e)
    items.sort(key=lambda e: (str(e.get("date", "")), str(e.get("id", ""))), reverse=True)
    return items


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def month_of(e):
    d = str(e.get("date", ""))
    return d[:7] if len(d) >= 7 else "unknown"


def hay_of(e):
    parts = [str(e.get(k, "")) for k in ("title", "summary", "why", "hook", "category", "cautions")]
    return " ".join(parts)


def cat_badge(e):
    cat = str(e.get("category", ""))
    cls = CAT_CLASS.get(cat, "product")
    return '<span class="cat-badge %s">%s</span>' % (cls, esc(cat))


def conf_badge(e):
    conf = str(e.get("verification", ""))
    return '<span class="conf">%s</span>' % esc(CONFIDENCE_LABEL.get(conf, conf))


def hook_html(e):
    return '<p class="hook">첫 3초 후킹: %s</p>' % esc(e.get("hook", ""))


def summary_html(e):
    return '<p class="summary">%s</p>' % esc(e.get("summary", ""))


def why_html(e):
    return '<p class="why">💡 %s</p>' % esc(e.get("why", ""))


def chips_html(e):
    sc = e.get("scores") or {}
    chips = []
    for k in SCORE_KEYS:
        if k in sc:
            chips.append('<span class="chip">%s %s</span>' % (esc(k), esc(sc[k])))
    return '<div class="chips">%s%s</div>' % ("".join(chips), conf_badge(e))


def metrics_html(e):
    m = e.get("metrics") or {}
    status = str(m.get("status", "미확인"))
    if status == "확인":
        parts = []
        if m.get("views") is not None:
            parts.append("조회 %s" % format(int(m["views"]), ","))
        if m.get("likes") is not None:
            parts.append("좋아요 %s" % format(int(m["likes"]), ","))
        txt = "실제 반응: " + (" · ".join(parts) if parts else "확인")
    else:
        txt = "실제 반응: 미확인"
    note = str(m.get("note") or "").strip()
    if note:
        txt += " — " + note
    return '<p class="metrics-line">%s</p>' % esc(txt)


def links_html(e):
    links = []
    if e.get("article_url"):
        links.append('<a href="%s" target="_blank" rel="noopener noreferrer">🔗 관련 기사</a>' % esc(e["article_url"]))
    if e.get("video_url"):
        links.append('<a href="%s" target="_blank" rel="noopener noreferrer">🎬 원본 영상</a>' % esc(e["video_url"]))
    if e.get("official_url"):
        links.append('<a href="%s" target="_blank" rel="noopener noreferrer">📄 공식 출처</a>' % esc(e["official_url"]))
    return '<div class="link-row">%s</div>' % "".join(links) if links else ""


def scenes_html(e):
    out = []
    for s in (e.get("scenes") or []):
        if not isinstance(s, dict):
            continue
        out.append(
            '<div class="scene"><div class="scene-head"><span>장면 %s</span>'
            '<span class="scene-time">%s</span></div>'
            '<p><span class="lbl">내레이션</span>%s</p>'
            '<p><span class="lbl">자막</span>%s</p>'
            '<p><span class="lbl">화면 구성</span>%s</p>'
            '<p><span class="lbl">이미지 프롬프트</span><span class="en">%s</span></p>'
            '</div>'
            % (esc(s.get("n", "")), esc(s.get("time", "")), esc(s.get("narration", "")),
               esc(s.get("caption", "")), esc(s.get("visual", "")), esc(s.get("image_prompt", "")))
        )
    return "".join(out)


def prompts_text(e):
    parts = []
    for s in (e.get("scenes") or []):
        if isinstance(s, dict):
            parts.append("Scene %s (%s): %s" % (s.get("n", ""), s.get("time", ""), s.get("image_prompt", "")))
    return "\n\n".join(parts)


def plan_html(e):
    out = []
    script = str(e.get("script") or "").strip()
    if script:
        out.append(
            '<details class="plan"><summary>30초 대본 펼치기</summary>'
            '<div class="script-text">%s</div>'
            '<button type="button" class="copy-btn" data-copy="%s">대본 복사</button></details>'
            % (esc(script), esc(script))
        )
    if e.get("scenes"):
        out.append(
            '<details class="plan"><summary>장면별 구성 · 이미지 프롬프트 펼치기</summary>'
            '%s<button type="button" class="copy-btn" data-copy="%s">프롬프트 전체 복사</button></details>'
            % (scenes_html(e), esc(prompts_text(e)))
        )
    cautions = str(e.get("cautions") or "").strip()
    if cautions:
        out.append('<p class="cautions">제작 시 주의사항: %s</p>' % esc(cautions))
    return "".join(out)


def cautions_only(e):
    cautions = str(e.get("cautions") or "").strip()
    return '<p class="cautions">제작 시 주의사항: %s</p>' % esc(cautions) if cautions else ""


def summary_row(e, prefix_html=""):
    return (
        '<summary>%s<span class="score-pill">%d점</span>%s'
        '<time class="row-date">%s</time><span class="row-title">%s</span></summary>'
        % (prefix_html, int(e.get("total", 0)), cat_badge(e), esc(e.get("date", "")), esc(e.get("title", "")))
    )


def top3_card_html(e, rank):
    body = "\n".join([hook_html(e), summary_html(e), why_html(e), chips_html(e),
                      metrics_html(e), links_html(e), plan_html(e)])
    return (
        '<details class="card short-card top3" data-category="%s" data-total="%d" data-date="%s" '
        'data-id="%s" data-search="%s">\n  %s\n  <div class="body">\n  %s\n  </div>\n</details>'
        % (esc(e.get("category", "")), int(e.get("total", 0)), esc(e.get("date", "")),
           esc(e.get("id", "")), esc(hay_of(e)),
           summary_row(e, '<span class="rank">%d위</span>' % rank), body)
    )


def list_card_html(e):
    body = "\n".join([hook_html(e), summary_html(e), why_html(e), chips_html(e),
                      metrics_html(e), links_html(e), cautions_only(e)])
    return (
        '<details class="card short-card" data-category="%s" data-total="%d" data-date="%s" '
        'data-id="%s" data-search="%s">\n  %s\n  <div class="body">\n  %s\n  </div>\n</details>'
        % (esc(e.get("category", "")), int(e.get("total", 0)), esc(e.get("date", "")),
           esc(e.get("id", "")), esc(hay_of(e)), summary_row(e), body)
    )


def archive_card_html(e):
    has_plan = bool(str(e.get("script") or "").strip() or e.get("scenes"))
    body = "\n".join([hook_html(e), summary_html(e), why_html(e), chips_html(e),
                      metrics_html(e), links_html(e),
                      plan_html(e) if has_plan else cautions_only(e)])
    return (
        '<details class="card short-card" data-category="%s" data-total="%d" data-date="%s" '
        'data-id="%s" data-search="%s">\n  %s\n  <div class="body">\n  %s\n  </div>\n</details>'
        % (esc(e.get("category", "")), int(e.get("total", 0)), esc(e.get("date", "")),
           esc(e.get("id", "")), esc(hay_of(e)), summary_row(e), body)
    )


def render_page(title, content, last_updated, gen_date, href_index, href_shorts, href_archive, controls=""):
    out = PAGE_TEMPLATE
    for key, val in (("@@TITLE@@", esc(title)), ("@@CSS@@", CSS), ("@@CONTENT@@", content),
                     ("@@LAST_UPDATED@@", esc(last_updated)), ("@@GEN_DATE@@", gen_date),
                     ("@@HREF_INDEX@@", href_index), ("@@HREF_SHORTS@@", href_shorts),
                     ("@@HREF_ARCHIVE@@", href_archive), ("@@CONTROLS@@", controls)):
        out = out.replace(key, val)
    return out


def empty_box():
    return ('<div class="empty">아직 등록된 쇼츠 소재가 없습니다. '
            "data/shorts-YYYY-MM.json 에 소재를 추가한 뒤 generate_shorts_html.py 를 다시 실행하세요.</div>")


def main():
    items = load_items()
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

    today = date.today()
    gen_date = today.isoformat()
    dates = [str(e.get("date", "")) for e in items if str(e.get("date", ""))[:1].isdigit()]
    last_updated = max(dates) if dates else gen_date
    months = sorted({month_of(e) for e in items}, reverse=True)

    # 1) 월별 아카이브 페이지: shorts/archive/YYYY-MM.html (날짜별 묶음)
    counts = {}
    for m in months:
        m_items = [e for e in items if month_of(e) == m]
        counts[m] = len(m_items)
        dates_in = sorted({str(e.get("date", "")) for e in m_items}, reverse=True)
        parts = []
        for d in dates_in:
            d_items = [e for e in m_items if str(e.get("date", "")) == d]
            parts.append('<div class="day-head"><h2>%s</h2><span class="day-sub">%d개 소재</span></div>'
                         % (esc(d), len(d_items)))
            parts.append("\n".join(archive_card_html(e) for e in d_items))
        content = "\n".join(parts) or empty_box()
        page = render_page(f"{m} 아카이브 — AI 쇼츠 소재 추천", content, last_updated, gen_date,
                           "../../index.html", "../../shorts.html", "index.html")
        (ARCHIVE_DIR / f"{m}.html").write_text(page, encoding="utf-8")

    # 2) 아카이브 인덱스: shorts/archive/index.html
    if months:
        links = "\n".join(
            '<a href="%s.html">%s<span class="count">%d개 소재</span></a>' % (m, m, counts[m])
            for m in months)
        content = '<div class="month-list">%s</div>' % links
    else:
        content = empty_box()
    page = render_page("날짜별 아카이브 — AI 쇼츠 소재 추천", content, last_updated, gen_date,
                       "../../index.html", "../../shorts.html", "index.html")
    (ARCHIVE_DIR / "index.html").write_text(page, encoding="utf-8")

    # 3) 메인: 오늘의 추천 TOP 3 + 전체 목록
    parts = []
    today_items = [e for e in items if str(e.get("date", "")) == last_updated]
    top3 = sorted([e for e in today_items if e.get("top3")],
                  key=lambda e: (-int(e.get("total", 0)), str(e.get("id", ""))))[:3]
    if not top3 and today_items:
        top3 = sorted(today_items, key=lambda e: (-int(e.get("total", 0)), str(e.get("id", ""))))[:3]
    if top3:
        parts.append('<div class="day-head"><h2>오늘의 추천 TOP 3 · %s</h2>'
                     '<span class="day-sub">%d개 소재</span></div>' % (esc(last_updated), len(top3)))
        parts.append('<div class="top-list">\n%s\n</div>'
                     % "\n".join(top3_card_html(e, i + 1) for i, e in enumerate(top3)))

    all_sorted = sorted(items, key=lambda e: (str(e.get("date", "")), str(e.get("id", ""))), reverse=True)
    all_sorted = sorted(all_sorted, key=lambda e: int(e.get("total", 0)), reverse=True)
    parts.append('<div class="day-head"><h2>전체 추천 소재</h2>'
                 '<span class="day-sub">%d개 · 점수순 기본 정렬</span></div>' % len(all_sorted))
    parts.append('<div id="all-list">\n%s\n</div>'
                 % ("\n".join(list_card_html(e) for e in all_sorted) or empty_box()))
    parts.append('<p style="margin-top:22px"><a style="color:var(--accent)" '
                 'href="shorts/archive/index.html">← 날짜별 아카이브 보기</a></p>')
    content = "\n".join(parts) or empty_box()
    page = render_page("AI 쇼츠 소재 추천", content, last_updated, gen_date,
                       "index.html", "shorts.html", "shorts/archive/index.html",
                       controls=CONTROLS_HTML)
    (ROOT / "shorts.html").write_text(page, encoding="utf-8")

    print(f"쇼츠 페이지 생성 완료: shorts.html (TOP3 {len(top3)}개 / 전체 {len(items)}개), "
          f"shorts/archive/index.html, 월별 {len(months)}개 ({', '.join(months) if months else '없음'})")


if __name__ == "__main__":
    main()
