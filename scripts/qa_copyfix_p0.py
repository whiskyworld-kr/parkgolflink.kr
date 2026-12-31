#!/usr/bin/env python3
"""파크골프링크 (ParkGolfLink) — PG-AI-COPYFIX-20270101 P0-1~P0-4 로컬 QA.

1) dist/ 텍스트 스캔
   - P0-1: 가이드 15편의 '문서 안내' 문장(협회 규정 PDF … 쿠팡파트너스 …) 0건
   - P0-2: '편집 기준' 박스·문구 0건, 한 줄 안내가 가이드·구장·지역·테마 전 페이지(86p)에 1회씩
   - P0-3: 홈 첫 문장 교체 확인, 홈의 '미확인' 설명 0건
   - P0-4: '미확인' 0건, '확인 필요'는 '전화 확인 필요'만(그 외 0건)
   - 금지어(1음절, U+C2FC) 0건, 보이는 글자 기술 토큰 0건, 내부 영어 토큰 0건
2) Playwright 로컬 서버(127.0.0.1) — 대표 페이지 × 360/390/1280
   - overflow 0px · h1 표시 · console error 0 · 보이는 글자 P0 검사

실행: python3 scripts/qa_copyfix_p0.py
결과: qa/copyfix_p0_local.json
"""
from __future__ import annotations

import functools
import html
import http.server
import json
import os
import re
import socketserver
import threading
from pathlib import Path
from urllib.parse import urlparse

_LIBS = "/workspace/.libs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
QA_DIR = ROOT / "qa"
FORBIDDEN = "\uc2fc"

P01_NEEDLES = [
    "협회 규정 PDF 세부 조항",
    "쿠팡파트너스",
    "외부 제휴 링크 없음",
    "문서 안내",
]
P02_NEEDLES = [
    "편집 기준",
    "공식 출처로 확인된 내용만 반영",
    "확인되지 않은 수치는",
    "지자체·운영기관 공식 페이지로 확인된 구장만",
    "공식 출처에 적힌 내용만 게시",
    "공식 출처로 확인된 구장만 테마별로",
    "방문 전 운영기관 안내 우선",
]
P02_LINE = "요금과 예약 방법은 바뀔 수 있습니다. 가기 전에 구장 안내를 확인해 주세요."
P03_OLD = "예약 방법, 관외 이용, 이용료, 홀 수를 공식 출처로 확인된 구장만 정리합니다"
P03_NEW = "예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다."
P03_HOME_OLD = [
    "확인되지 않은 칸은",
    "확인되지 않은 내용은",
    "확인되지 않은 항목은",
    "공식 출처로 확인된 구장만 게시합니다",
]
TECH_TOKENS = ["UNKNOWN", "UNVERIFIED", "NEED_REVIEW", "VERIFIED_CANDIDATE", "null", "index,follow", "sitemap.xml", "robots.txt"]
UNKNOWN_PHRASE = "전화 확인 필요"

# PG-AI-COPYFIX-20270101 course_detail — 구장 상세 50p 카피 자연화 회귀 검사
COURSE_OLD_PHRASES = [
    "4칸 요약", "예약 가능 여부", "관외 이용 가능", "이용료·무료 여부", "홀 수·규모",
    "휴장일 · 월요일", "최종 확인일:", "공식 출처 확인 구장", "(공식 출처 확인)",
    "방문 전 아래 공식 출처에서 최신 안내를 확인하세요", "일부 항목은 공식 출처에서 확인되지 않아",
    "공식 출처에 이용요금이 명시되지 않음",
]
COURSE_LABELS = ["예약", "타지역 주민", "이용료", "홀 수"]
PHONE_GLUED_RE = re.compile(r"-\d{4}[가-힣]|[가-힣]\d{2,4}-\d{3,4}")

REPRESENTATIVE = [
    "/",
    "/region/",
    "/region/seoul/",
    "/region/jeju/",
    "/region/jeonbuk/",
    "/guide/",
    "/guide/what-is-parkgolf/",
    "/guide/reservation-methods/",
    "/course/jeju/jeju-aradong-parkgolf/",
    "/course/seoul/seoul-worldcup-park-parkgolf/",
    "/course/seoul/seoul-seonam-water-reclamation-parkgolf/",
    "/course/daegu/daegu-bullo-parkgolf/",
    "/course/gangwon/gangwon-sancheoneo-parkgolf/",
    "/theme/free/",
    "/theme/non-resident/",
    "/theme/open-monday/",
    "/terms.html",
    "/about.html",
]
VIEWPORTS = [
    {"name": "m360", "width": 360, "height": 780},
    {"name": "m390", "width": 390, "height": 844},
    {"name": "pc1280", "width": 1280, "height": 800},
]


def visible_text(doc: str) -> str:
    t = re.sub(r"(?is)<head.*?</head>", "", doc)
    t = re.sub(r"(?is)<script.*?</script>", "", t)
    t = re.sub(r"(?is)<style.*?</style>", "", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html.unescape(t)
    return re.sub(r"\s+", " ", t)


def dist_scan() -> dict:
    html_files = sorted(p for p in DIST.rglob("*.html") if p.name != "404.html" and not p.name.startswith("google"))
    docs = {"/" + str(p.relative_to(DIST)).replace("index.html", ""): p.read_text(encoding="utf-8") for p in html_files}
    vis = {k: visible_text(v) for k, v in docs.items()}
    all_vis = "\n".join(vis.values())
    raw_all = "\n".join(docs.values()) + "\n" + (DIST / "sitemap.xml").read_text(encoding="utf-8") + "\n" + (DIST / "robots.txt").read_text(encoding="utf-8")
    page404 = (DIST / "404.html").read_text(encoding="utf-8")

    def pages_with(needle: str) -> list[str]:
        return sorted(k for k, t in vis.items() if needle in t)

    guide_pages = sorted(k for k in docs if k.startswith("/guide/") and k != "/guide/")
    course_pages = sorted(k for k in docs if k.startswith("/course/"))
    region_pages = sorted(k for k in docs if k.startswith("/region/") and k != "/region/")
    theme_pages = sorted(k for k in docs if k.startswith("/theme/"))
    course_vis = "\n".join(vis[k] for k in course_pages)
    fee_unknown_pages = [
        f"/course/{c['region']}/{c['slug']}/"
        for c in json.loads((ROOT / "data" / "courses.json").read_text(encoding="utf-8"))["courses"]
        if c.get("status") == "VERIFIED" and c["summary"]["fee"]["label"] == "미확인"
    ]
    phone_glued = []
    for k in course_pages:
        m = re.search(r"<dt>대표전화</dt><dd>(.*?)</dd></div>", docs[k], re.S)
        if not m:
            continue
        dd_text = html.unescape(re.sub(r"<[^>]+>", "", m.group(1)))
        if PHONE_GLUED_RE.search(dd_text):
            phone_glued.append(k)

    out = {
        "html_files": len(html_files),
        "sitemap_urls": (DIST / "sitemap.xml").read_text(encoding="utf-8").count("<loc>"),
        "guide_pages": len(guide_pages),
        "course_pages": len(course_pages),
        "region_pages": len(region_pages),
        "theme_pages": len(theme_pages),
        "p01_needles": {n: raw_all.count(n) for n in P01_NEEDLES},
        "p01_guide_pages_with_doc_note": [k for k in guide_pages if "문서 안내" in docs[k] or "협회 규정 PDF" in docs[k]],
        "p02_needles_raw": {n: raw_all.count(n) for n in P02_NEEDLES},
        "p02_pages_with_line": len(pages_with(P02_LINE)),
        "p02_pages_expected": len(guide_pages) + len(course_pages) + len(region_pages) + len(theme_pages),
        "p02_guide_pages_without_line": [k for k in guide_pages if P02_LINE not in vis[k]],
        "p02_course_pages_without_line": [k for k in course_pages if P02_LINE not in vis[k]],
        "p02_region_pages_without_line": [k for k in region_pages if P02_LINE not in vis[k]],
        "p02_theme_pages_without_line": [k for k in theme_pages if P02_LINE not in vis[k]],
        "p03_home_has_new_sentence": P03_NEW in vis["/"],
        "p03_old_sentence_count": raw_all.count(P03_OLD),
        "p03_home_old_meta": {n: vis["/"].count(n) for n in P03_HOME_OLD},
        "unknown_mihwakin_total": all_vis.count("미확인"),
        "unknown_mihwakin_pages": pages_with("미확인"),
        "check_need_total": all_vis.count("확인 필요"),
        "phone_check_total": all_vis.count(UNKNOWN_PHRASE),
        "check_need_excluding_phone": all_vis.count("확인 필요") - all_vis.count(UNKNOWN_PHRASE),
        "phone_check_pages": len(pages_with(UNKNOWN_PHRASE)),
        "banned_char_hits": raw_all.count(FORBIDDEN) + page404.count(FORBIDDEN),
        "tech_tokens": {t: all_vis.count(t) for t in TECH_TOKENS},
        "tech_token_hits": sum(all_vis.count(t) for t in TECH_TOKENS),
        "page_404_has_banned_or_unknown": ("미확인" in page404) or ("확인 필요" in page404.replace(UNKNOWN_PHRASE, "")),
        "sitemap_has_404": "/404.html" in (DIST / "sitemap.xml").read_text(encoding="utf-8"),
        "robots_txt": (DIST / "robots.txt").read_text(encoding="utf-8").strip(),
        # PG-AI-COPYFIX-20270101 course_detail — 구장 상세 50p 카피 자연화 회귀
        "course_old_phrase_hits": {x: course_vis.count(x) for x in COURSE_OLD_PHRASES if course_vis.count(x)},
        "course_total_holes_hits": len(re.findall(r"총 \d+홀", course_vis)),
        "course_summary_title_count": course_vis.count("예약·요금 한눈에"),
        "course_summary_labels_bad": [
            k for k in course_pages
            if re.findall(r'<dt class="sum-cell__label">(.*?)</dt>', docs[k]) != COURSE_LABELS
        ],
        "course_chip_bad": [k for k in course_pages if "2026년 12월 31일 확인" not in vis[k]],
        "course_phone_glued": phone_glued,
        "course_fee_unknown_pages": len(fee_unknown_pages),
        "course_fee_hint_missing": [k for k in fee_unknown_pages if "요금은 전화로 확인해 주세요" not in vis[k]],
        "course_phone_check_not_natural": [k for k in fee_unknown_pages if "운영기관에 전화로 문의해 주세요" in vis[k]],
    }
    return out


SNAP_JS = r"""
() => {
  const body = document.body;
  const vw = window.innerWidth;
  const docEl = document.documentElement;
  const scrollW = Math.max(docEl.scrollWidth, body ? body.scrollWidth : 0);
  const h1 = document.querySelector('h1');
  const h1Rect = h1 ? h1.getBoundingClientRect() : null;
  return {
    overflowPx: Math.max(0, scrollW - vw),
    h1Visible: !!(h1 && h1Rect && h1Rect.width > 0 && h1Rect.height > 0),
    bodyFont: body ? parseFloat(getComputedStyle(body).fontSize) : 0,
    visibleText: body ? body.innerText : '',
    sourceNotes: document.querySelectorAll('.source-note').length,
    sumCells: document.querySelectorAll('.summary-card .sum-cell').length,
    miniCells: document.querySelectorAll('.course-card .mini-cell').length,
    legendOpts: Array.from(document.querySelectorAll('.legend-cell__opts')).map(x => x.textContent.trim()),
    metaChips: Array.from(document.querySelectorAll('.meta-chip')).map(x => x.textContent.trim()),
  };
}
"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):  # noqa: A002
        pass


def start_server() -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(DIST))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def playwright_check() -> dict:
    httpd, port = start_server()
    base = f"http://127.0.0.1:{port}"
    results: dict = {"base_url": base, "viewports": {}, "failures": []}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for vp in VIEWPORTS:
                ctx = browser.new_context(viewport={"width": vp["width"], "height": vp["height"]}, device_scale_factor=1)
                agg = {
                    "pages": 0,
                    "max_overflow_px": 0,
                    "console_errors": 0,
                    "page_errors": 0,
                    "http_ge_400": 0,
                    "mihwakin_hits": 0,
                    "check_need_excl_phone": 0,
                    "phone_check_hits": 0,
                    "banned_hits": 0,
                    "p01_hits": 0,
                    "p02_old_hits": 0,
                    "tech_token_hits": 0,
                    "source_note_pages": 0,
                    "per_page": {},
                }
                for path in REPRESENTATIVE:
                    page = ctx.new_page()
                    cerr: list[str] = []
                    perr: list[str] = []
                    herr: list[str] = []
                    page.on("console", lambda m, b=cerr: b.append(m.text) if m.type == "error" else None)
                    page.on("pageerror", lambda e, b=perr: b.append(str(e)))
                    page.on("response", lambda r, b=herr: b.append(f"{r.status} {r.url}") if r.status >= 400 else None)
                    resp = page.goto(base + path, wait_until="load", timeout=20000)
                    page.wait_for_timeout(40)
                    m = page.evaluate(SNAP_JS)
                    vt = m["visibleText"]
                    check_excl = vt.count("확인 필요") - vt.count(UNKNOWN_PHRASE)
                    p01 = sum(vt.count(n) for n in P01_NEEDLES)
                    p02 = sum(vt.count(n) for n in P02_NEEDLES)
                    tokens = sum(vt.count(t) for t in TECH_TOKENS)
                    rec = {
                        "http_status": resp.status if resp else None,
                        "overflowPx": m["overflowPx"],
                        "h1Visible": m["h1Visible"],
                        "bodyFont": m["bodyFont"],
                        "mihwakin": vt.count("미확인"),
                        "check_need_excl_phone": check_excl,
                        "phone_check": vt.count(UNKNOWN_PHRASE),
                        "banned": vt.count(FORBIDDEN),
                        "p01_hits": p01,
                        "p02_old_hits": p02,
                        "tech_tokens": tokens,
                        "source_notes": m["sourceNotes"],
                        "sum_cells": m["sumCells"],
                        "mini_cells": m["miniCells"],
                        "console_errors": len(cerr),
                        "page_errors": len(perr),
                        "http_errors": len(herr),
                    }
                    agg["per_page"][path] = rec
                    agg["pages"] += 1
                    agg["max_overflow_px"] = max(agg["max_overflow_px"], m["overflowPx"])
                    agg["console_errors"] += len(cerr)
                    agg["page_errors"] += len(perr)
                    agg["http_ge_400"] += len(herr) + (1 if not resp or resp.status >= 400 else 0)
                    agg["mihwakin_hits"] += vt.count("미확인")
                    agg["check_need_excl_phone"] += check_excl
                    agg["phone_check_hits"] += vt.count(UNKNOWN_PHRASE)
                    agg["banned_hits"] += vt.count(FORBIDDEN)
                    agg["p01_hits"] += p01
                    agg["p02_old_hits"] += p02
                    agg["tech_token_hits"] += tokens
                    if m["sourceNotes"]:
                        agg["source_note_pages"] += 1
                    fails = []
                    if not resp or resp.status != 200:
                        fails.append(f"http {resp.status if resp else None}")
                    if m["overflowPx"] > 0:
                        fails.append(f"overflow {m['overflowPx']}px")
                    if not m["h1Visible"]:
                        fails.append("h1 not visible")
                    if len(cerr) or len(perr) or herr:
                        fails.append(f"console={cerr[:2]} pageerr={perr[:2]} http={herr[:2]}")
                    if vt.count("미확인"):
                        fails.append(f"미확인 x{vt.count('미확인')}")
                    if check_excl:
                        fails.append(f"확인 필요(전화 외) x{check_excl}")
                    if vt.count(FORBIDDEN):
                        fails.append("forbidden word")
                    if p01 or p02 or tokens:
                        fails.append(f"p01={p01} p02={p02} tokens={tokens}")
                    if path == "/":
                        if P03_NEW not in vt:
                            fails.append("P0-3 home sentence missing")
                        if not all(UNKNOWN_PHRASE in o for o in m["legendOpts"]):
                            fails.append("legend 전화 확인 필요 missing")
                    if (path.startswith("/guide/") and path != "/guide/") or path.startswith("/course/") or (path.startswith("/region/") and path != "/region/") or path.startswith("/theme/"):
                        if m["sourceNotes"] != 1:
                            fails.append(f"source-note count {m['sourceNotes']}")
                    if path.startswith("/course/"):
                        if m["sumCells"] != 4:
                            fails.append(f"sum-cells {m['sumCells']} != 4")
                    if fails:
                        results["failures"].append(f"[{vp['name']}] {path}: " + "; ".join(fails))
                    page.close()
                results["viewports"][vp["name"]] = agg
                ctx.close()
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()
    return results


def main() -> int:
    scan = dist_scan()
    pw = playwright_check()
    failures = list(pw["failures"])
    if any(v for v in scan["p01_needles"].values()) or scan["p01_guide_pages_with_doc_note"]:
        failures.append("P0-1 문서 안내/제휴 문구가 남아 있습니다")
    if any(v for v in scan["p02_needles_raw"].values()):
        failures.append("P0-2 편집 기준 문구가 남아 있습니다")
    if scan["p02_pages_with_line"] != scan["p02_pages_expected"]:
        failures.append(f"P0-2 한 줄 안내 페이지 {scan['p02_pages_with_line']} != {scan['p02_pages_expected']}")
    for k in ("p02_guide_pages_without_line", "p02_course_pages_without_line", "p02_region_pages_without_line", "p02_theme_pages_without_line"):
        if scan[k]:
            failures.append(f"{k}: {scan[k][:5]}")
    if not scan["p03_home_has_new_sentence"] or scan["p03_old_sentence_count"] or any(scan["p03_home_old_meta"].values()):
        failures.append("P0-3 홈 문장 교체 미완")
    if scan["unknown_mihwakin_total"]:
        failures.append(f"미확인 {scan['unknown_mihwakin_total']}건 남음")
    if scan["check_need_excluding_phone"]:
        failures.append(f"전화 확인 필요 외 '확인 필요' {scan['check_need_excluding_phone']}건")
    if scan["banned_char_hits"] or scan["tech_token_hits"]:
        failures.append("금지어/기술 토큰 남음")
    if scan["html_files"] != 93 or scan["sitemap_urls"] != 93 or scan["sitemap_has_404"]:
        failures.append("페이지/사이트맵 수 이상")
    if scan["course_old_phrase_hits"] or scan["course_total_holes_hits"]:
        failures.append(f"course 옛 문구 남음: {scan['course_old_phrase_hits']} / 총N홀 {scan['course_total_holes_hits']}")
    if scan["course_summary_title_count"] != scan["course_pages"]:
        failures.append(f"course 요약 제목 {scan['course_summary_title_count']} != {scan['course_pages']}")
    if scan["course_summary_labels_bad"] or scan["course_chip_bad"]:
        failures.append(f"course 라벨/칩 이상: labels={scan['course_summary_labels_bad'][:5]} chip={scan['course_chip_bad'][:5]}")
    if scan["course_phone_glued"]:
        failures.append(f"course 전화번호 붙음: {scan['course_phone_glued'][:5]}")
    if scan["course_fee_hint_missing"] or scan["course_phone_check_not_natural"]:
        failures.append(
            f"course 요금 전화 안내 누락: missing={scan['course_fee_hint_missing'][:5]} old={scan['course_phone_check_not_natural'][:5]}"
        )

    report = {"result": "PASS" if not failures else "FAIL", "failures": failures, "dist_scan": scan, "playwright": pw}
    QA_DIR.mkdir(parents=True, exist_ok=True)
    (QA_DIR / "copyfix_p0_local.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("=== parkgolflink PG-AI-COPYFIX-20270101 P0-1~P0-4 local QA ===")
    print(f"html={scan['html_files']} sitemap={scan['sitemap_urls']} guide={scan['guide_pages']} course={scan['course_pages']} region={scan['region_pages']} theme={scan['theme_pages']}")
    print(f"P0-1 needles: {scan['p01_needles']} | guide pages with doc note: {len(scan['p01_guide_pages_with_doc_note'])}")
    print(f"P0-2 old needles: {scan['p02_needles_raw']} | pages with plain line: {scan['p02_pages_with_line']}/{scan['p02_pages_expected']}")
    print(f"P0-3 home new sentence: {scan['p03_home_has_new_sentence']} | old sentence: {scan['p03_old_sentence_count']} | home old meta: {scan['p03_home_old_meta']}")
    print(f"P0-4 미확인={scan['unknown_mihwakin_total']} 확인 필요 total={scan['check_need_total']} 전화 확인 필요={scan['phone_check_total']} (그 외 {scan['check_need_excluding_phone']}) on {scan['phone_check_pages']} pages")
    print(f"banned={scan['banned_char_hits']} tech_tokens={scan['tech_token_hits']}")
    print(
        f"course: 옛문구={scan['course_old_phrase_hits']} 총N홀={scan['course_total_holes_hits']} "
        f"제목={scan['course_summary_title_count']}/{scan['course_pages']} 라벨이상={len(scan['course_summary_labels_bad'])} "
        f"칩이상={len(scan['course_chip_bad'])} 전화붙음={len(scan['course_phone_glued'])} "
        f"요금전화안내={scan['course_fee_unknown_pages'] - len(scan['course_fee_hint_missing'])}/{scan['course_fee_unknown_pages']}"
    )
    for name, v in pw["viewports"].items():
        print(f"[{name}] pages={v['pages']} overflow max={v['max_overflow_px']}px console_err={v['console_errors']} page_err={v['page_errors']} http>=400={v['http_ge_400']} | 미확인={v['mihwakin_hits']} 확인필요(전화 외)={v['check_need_excl_phone']} 전화확인필요={v['phone_check_hits']} source_note_pages={v['source_note_pages']}/{v['pages']}")
    print(f"FAILURES: {len(failures)}")
    for f in failures[:30]:
        print("  -", f)
    print(f"report: {QA_DIR / 'copyfix_p0_local.json'}")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
