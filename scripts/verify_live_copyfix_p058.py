#!/usr/bin/env python3
"""파크골프링크 (ParkGolfLink) — PG-AI-COPYFIX-20270101 P0-5~P0-8 라이브 검증.

1) sitemap.xml 93 URL 전수(?cb= 캐시 버스터): HTTP 200 · index,follow 93/93 · noindex 0
   · 금지어 0 · '미확인' 0 · '확인 필요'는 '전화 확인 필요'만 · '검증 완료' 0 · '2026년 12월 31일까지' 0 · '매너 10가지' 0
2) 핵심 9경로 직접 확인: 홈 / 매너 / 무료 테마 / 월요일 테마 / winter-closure / reservation-methods / join-club
   / 아라동 상세 / 당정근린공원 상세
3) 라이브 Playwright 360×780(2x) 캡처 4장
   /workspace/downloads/parkgolf_copyfix_p05_8_20270101/p058-m360-etiquette.png
   /workspace/downloads/parkgolf_copyfix_p05_8_20270101/p058-m360-theme-free.png
   /workspace/downloads/parkgolf_copyfix_p05_8_20270101/p058-m360-theme-monday.png
   /workspace/downloads/parkgolf_copyfix_p05_8_20270101/p058-m360-aradong-related.png
   + 홈 필터 칩 카운트(전체 50 / 무료 15 / 월요일 운영 7) · 아라동 '관련 이용 가이드' 링크 3개 실측
결과: qa/live_verify_copyfix_p058_20270101.json

실행: python3 scripts/verify_live_copyfix_p058.py [--main-sha <sha>] [--gh-pages-sha <sha>]
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

_LIBS = "/workspace/.libs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
QA_DIR = ROOT / "qa"
SHOTS = Path("/workspace/downloads/parkgolf_copyfix_p05_8_20270101")
ORIGIN = "https://parkgolflink.kr"
UA = "ParkGolfLink-QA/1.0 (read-only site verification; gentlemcw@gmail.com)"
FORBIDDEN = "\uc2fc"
TOKENS = ["UNKNOWN", "UNVERIFIED", "NEED_REVIEW", "VERIFIED_CANDIDATE", "null"]
PHONE_CHECK = "전화 확인 필요"
OLD_PERIOD = "2026년 12월 31일까지"
CB = str(int(time.time()))


def fetch(url: str, tries: int = 3) -> tuple[int, str]:
    last = (0, "")
    for _ in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache", "Pragma": "no-cache"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            last = (e.code, "")
            if e.code == 404:
                return last
        except Exception as e:  # noqa: BLE001
            last = (0, str(e))
        time.sleep(1.5)
    return last


def visible_text(doc: str) -> str:
    t = re.sub(r"(?is)<head.*?</head>", "", doc)
    t = re.sub(r"(?is)<script.*?</script>", "", t)
    t = re.sub(r"(?is)<style.*?</style>", "", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html.unescape(t)
    return re.sub(r"\s+", " ", t)


def zone(vt: str, start: str, end: str | None = None, size: int = 500) -> str:
    i = vt.find(start)
    if i < 0:
        return ""
    j = vt.find(end, i) if end else -1
    return vt[i:j if j > 0 else i + size]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--main-sha", default="")
    ap.add_argument("--gh-pages-sha", default="")
    args = ap.parse_args()

    out: dict = {
        "origin": ORIGIN,
        "verified_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "main_sha": args.main_sha,
        "gh_pages_sha": args.gh_pages_sha,
        "cache_buster": CB,
    }
    sm_status, sm = fetch(ORIGIN + f"/sitemap.xml?cb={CB}")
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    out["sitemap_status"] = sm_status
    out["sitemap_urls"] = len(locs)

    http_bad, robots_bad, pages = [], [], []
    tot = {"mihwakin": 0, "check_need_excl": 0, "phone_check": 0, "forbidden": 0, "verified_done": 0, "old_period": 0, "old_title": 0, "tokens": 0}
    for loc in locs:
        st, doc = fetch(loc + f"?cb={CB}")
        vt = visible_text(doc)
        meta_ok = '<meta name="robots" content="index,follow">' in doc
        noindex = 'name="robots" content="noindex' in doc
        if st != 200:
            http_bad.append({"url": loc, "status": st})
        if not meta_ok or noindex:
            robots_bad.append({"url": loc, "meta_ok": meta_ok, "noindex": noindex})
        rec = {
            "url": loc,
            "status": st,
            "index_follow": meta_ok and not noindex,
            "mihwakin": vt.count("미확인"),
            "check_need_excl_phone": vt.count("확인 필요") - vt.count(PHONE_CHECK),
            "phone_check": vt.count(PHONE_CHECK),
            "forbidden": doc.count(FORBIDDEN),
            "verified_done": vt.count("검증 완료"),
            "old_period": vt.count(OLD_PERIOD),
            "old_title": vt.count("매너 10가지"),
            "tokens": sum(vt.count(t) for t in TOKENS),
        }
        for k in tot:
            tot[k] += rec["check_need_excl_phone" if k == "check_need_excl" else k]
        pages.append(rec)
    out["http_200"] = sum(1 for p in pages if p["status"] == 200)
    out["http_bad"] = http_bad
    out["index_follow"] = sum(1 for p in pages if p["index_follow"])
    out["robots_bad"] = robots_bad
    out["totals"] = tot
    out["phone_check_pages"] = [p["url"] for p in pages if p["phone_check"]]

    # 핵심 경로 직접 확인 (캐시 버스터)
    targets = {
        "home": "/",
        "etiquette": "/guide/etiquette-manner/",
        "theme_free": "/theme/free/",
        "theme_monday": "/theme/open-monday/",
        "winter": "/guide/winter-closure/",
        "reservation": "/guide/reservation-methods/",
        "join": "/guide/join-club/",
        "aradong": "/course/jeju/jeju-aradong-parkgolf/",
        "dangjeong": "/course/gyeonggi/gyeonggi-dangjeong-parkgolf/",
    }
    checks: dict = {}
    for name, path in targets.items():
        st, doc = fetch(ORIGIN + path + f"?cb={CB}")
        vt = visible_text(doc)
        rec = {"path": path, "status": st}
        if name == "home":
            rec["theme_tile_free_15"] = bool(re.search(r"무료 파크골프장.*?15곳", vt, re.S))
            rec["theme_tile_monday_7"] = bool(re.search(r"월요일 여는 파크골프장.*?7곳", vt, re.S))
            rec["data_free_1"] = doc.count('data-free="1"')
            rec["data_monday_1"] = doc.count('data-monday="1"')
            rec["p03_sentence"] = "가기 전에 꼭 알아야 할 예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다." in vt
        elif name == "etiquette":
            table = re.search(r'<div class="table-wrap"><table>.*?</table></div>', doc, re.S)
            rec["title_5"] = "파크골프 매너 5가지" in vt
            rec["table_rows"] = (len(re.findall(r"<tr>", table.group(0))) - 1) if table else 0
            rec["old_title"] = vt.count("매너 10가지")
        elif name == "theme_free":
            rec["badge_15"] = "총 15곳" in vt
            rec["cards"] = len(re.findall(r'<a class="course-card" href="/course/', doc))
            rec["has_dangjeong"] = "gyeonggi-dangjeong-parkgolf" in doc
            rec["new_period"] = "2027년 2월 28일까지 무료 시범 운영" in vt
            rec["old_period"] = vt.count(OLD_PERIOD)
        elif name == "theme_monday":
            rec["badge_7"] = "총 7곳" in vt
            rec["heading_7"] = "월요일 정상 운영으로 확인된 구장 7곳" in vt
            rec["cards"] = len(re.findall(r'<a class="course-card" href="/course/', doc))
            rec["aradong_card"] = bool(re.search(r'<a class="course-card" href="/course/jeju/jeju-aradong-parkgolf/"', doc))
            rec["phone_note"] = ("방문 전 전화 확인" in vt) and ("아라동파크골프장" in vt) and ("064-746-1774" in vt)
            rec["null_note_8"] = "월요일 운영을 확인하지 못한 구장 8곳" in vt
        elif name == "winter":
            rec["source_links"] = doc.count('class="source-link"')
            rec["new_sources"] = ("인천시설공단 — 송도파크골프장 안내" in vt) and ("경주시시설관리공단 — 경주파크골프장 1구장 안내" in vt)
            rec["old_claims"] = sum(vt.count(x) for x in ("전국 다수 공공 파크골프장", "12월~3월 동절기 또는", "일부 5월 초"))
            rec["new_summary"] = "파크골프장마다 동절기나 봄철 잔디 생육기에 휴장하는 기간이 달라" in vt
        elif name == "reservation":
            rec["source_links"] = doc.count('class="source-link"')
            rec["new_source"] = "월드컵공원 제2파크골프장 개장 안내" in vt
            rec["verified_done"] = vt.count("검증 완료")
            rec["old_claims"] = sum(vt.count(x) for x in ("전국 공공 파크골프장 예약은", "접수 시작 직후 마감"))
        elif name == "join":
            rec["source_links"] = doc.count('class="source-link"')
            rec["new_source"] = "시·도협회 안내" in vt
            rec["old_claims"] = sum(vt.count(x) for x in ("1~2회 게스트", "클럽이 많아"))
        elif name == "aradong":
            rec["related_title"] = "관련 이용 가이드" in vt
            rel = re.search(r'<section class="section" aria-labelledby="course-guide-title">.*?</section>', doc, re.S)
            rec["related_link_count"] = len(re.findall(r'<li><a href="/guide/', rel.group(0))) if rel else 0
            rec["closed_note_new"] = "방문 전 전화로 확인해 주세요" in vt
            rec["phone_check_count"] = vt.count(PHONE_CHECK)
        elif name == "dangjeong":
            rec["new_fee"] = "무료 시범 운영 (2027년 2월 28일까지)" in vt
            rec["huic_source"] = "https://www.huic.co.kr/www/contents.do?key=130" in doc
            rec["monday_closed_badge"] = "월요일 휴장" in vt
            rec["old_period"] = vt.count(OLD_PERIOD)
        checks[name] = rec
    out["checks"] = checks

    # 라이브 Playwright 360×780 (2x) — 캡처 4장 + 필터/관련 가이드 실측
    SHOTS.mkdir(parents=True, exist_ok=True)
    shots: dict = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2)

        def open_page(path: str):
            page = ctx.new_page()
            errs = {"console": [], "page": [], "http": []}
            page.on("console", lambda m, b=errs["console"]: b.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e, b=errs["page"]: b.append(str(e)))
            page.on("response", lambda r, b=errs["http"]: b.append(f"{r.status} {r.url}") if r.status >= 400 else None)
            resp = page.goto(ORIGIN + path + f"?cb={CB}", wait_until="load", timeout=30000)
            page.wait_for_timeout(350)
            return page, resp, errs

        def metrics(page) -> dict:
            return page.evaluate(
                """() => {
                  const d = document.documentElement, b = document.body;
                  const h1 = document.querySelector('h1');
                  const r = h1 ? h1.getBoundingClientRect() : null;
                  const vt = b ? b.innerText : '';
                  return {
                    overflowPx: Math.max(0, Math.max(d.scrollWidth, b ? b.scrollWidth : 0) - window.innerWidth),
                    h1Visible: !!(h1 && r && r.width > 0 && r.height > 0),
                    mihwakin: (vt.match(/미확인/g) || []).length,
                    check_need: (vt.match(/확인 필요/g) || []).length,
                    phone_check: (vt.match(/전화 확인 필요/g) || []).length,
                    banned: (vt.match(/\\uC2FC/g) || []).length,
                  };
                }"""
            )

        def snap(page, resp, errs, name: str, path: str, scroll_sel: str | None = None) -> dict:
            if scroll_sel:
                page.evaluate("(sel) => { const el = document.querySelector(sel); if (el) el.scrollIntoView({block: 'start'}); }", scroll_sel)
                page.wait_for_timeout(200)
            mt = metrics(page)
            shot_path = SHOTS / f"p058-m360-{name}.png"
            page.screenshot(path=str(shot_path), full_page=False)
            rec = {
                "path": path,
                "http_status": resp.status if resp else None,
                "screenshot": str(shot_path),
                "size_bytes": shot_path.stat().st_size,
                "console_errors": len(errs["console"]),
                "page_errors": len(errs["page"]),
                "http_errors": len(errs["http"]),
                **mt,
                "check_need_excl_phone": mt["check_need"] - mt["phone_check"],
            }
            return rec

        # (1) 홈 — 필터 칩 카운트 측정
        page, resp, errs = open_page("/")
        counts = {}
        for key in ("all", "free", "monday"):
            page.click(f'[data-filter="{key}"]')
            page.wait_for_timeout(80)
            counts[key] = page.inner_text("[data-finder-count]")
        page.click('[data-filter="all"]')
        page.wait_for_timeout(80)
        shots["home_filter"] = {"path": "/", "counts": counts, "http_status": resp.status if resp else None}
        page.close()

        # (2) 매너 가이드
        page, resp, errs = open_page("/guide/etiquette-manner/")
        shots["etiquette"] = snap(page, resp, errs, "etiquette", "/guide/etiquette-manner/")
        shots["etiquette"]["table_rows"] = page.evaluate("() => document.querySelectorAll('.table-wrap tbody tr').length")
        page.close()

        # (3) 무료 테마
        page, resp, errs = open_page("/theme/free/")
        shots["theme_free"] = snap(page, resp, errs, "theme-free", "/theme/free/")
        shots["theme_free"]["card_count"] = page.evaluate("() => document.querySelectorAll('.course-card').length")
        page.close()

        # (4) 월요일 테마 — 전화 확인 안내 상자가 첫 화면에 들어오도록 note-box로 스크롤
        page, resp, errs = open_page("/theme/open-monday/")
        shots["theme_monday"] = snap(page, resp, errs, "theme-monday", "/theme/open-monday/")
        shots["theme_monday"]["card_count"] = page.evaluate("() => document.querySelectorAll('.course-card').length")
        shots["theme_monday"]["phone_note_visible"] = page.evaluate(
            "() => { const b = Array.from(document.querySelectorAll('.note-box')).find(x => x.innerText.includes('아라동파크골프장')); if (!b) return false; const r = b.getBoundingClientRect(); return r.top >= 0 && r.top < window.innerHeight; }"
        )
        page.close()

        # (5) 아라동 상세 — '관련 이용 가이드' 섹션 (보리 관찰 실측)
        page, resp, errs = open_page("/course/jeju/jeju-aradong-parkgolf/")
        page.evaluate("() => { const h = document.getElementById('course-guide-title'); if (!h) return; const hdr = document.querySelector('header'); const hh = hdr ? hdr.getBoundingClientRect().height : 70; window.scrollTo(0, h.getBoundingClientRect().top + window.scrollY - hh - 16); }")
        page.wait_for_timeout(250)
        shots["aradong_related"] = snap(page, resp, errs, "aradong-related", "/course/jeju/jeju-aradong-parkgolf/")
        shots["aradong_related"].update(page.evaluate(
            """() => {
              const h = document.getElementById('course-guide-title');
              const sec = h ? h.closest('section') : null;
              const links = sec ? Array.from(sec.querySelectorAll('.related-links a')) : [];
              const boxes = links.map(a => { const r = a.getBoundingClientRect(); return {text: a.innerText.trim(), w: Math.round(r.width), h: Math.round(r.height), top: Math.round(r.top), inView: r.top >= 0 && r.bottom <= window.innerHeight}; });
              const hr = h ? h.getBoundingClientRect() : null;
              const secRect = sec ? sec.getBoundingClientRect() : null;
              const hdr = document.querySelector('header');
              const hh = hdr ? hdr.getBoundingClientRect().height : 0;
              return {
                headerHeight: Math.round(hh),
                headingVisible: !!(hr && hr.top >= hh && hr.bottom <= window.innerHeight),
                headingTop: hr ? Math.round(hr.top) : null,
                sectionHeight: secRect ? Math.round(secRect.height) : null,
                link_count: links.length,
                link_boxes: boxes,
                scrollY: Math.round(window.scrollY),
              };
            }"""
        ))
        page.close()
        ctx.close()
        browser.close()
    out["live_playwright_360"] = shots

    fails = []
    if sm_status != 200 or len(locs) != 93:
        fails.append(f"sitemap status={sm_status} urls={len(locs)}")
    if out["http_200"] != len(locs):
        fails.append(f"http 200 {out['http_200']}/{len(locs)}")
    if out["index_follow"] != len(locs) or robots_bad:
        fails.append(f"robots index_follow {out['index_follow']}/{len(locs)} bad={len(robots_bad)}")
    for k in ("mihwakin", "check_need_excl", "forbidden", "verified_done", "old_period", "old_title", "tokens"):
        if tot[k]:
            fails.append(f"{k}={tot[k]}")
    c = checks
    if not (c["home"]["theme_tile_free_15"] and c["home"]["theme_tile_monday_7"] and c["home"]["data_free_1"] == 15 and c["home"]["data_monday_1"] == 7 and c["home"]["p03_sentence"]):
        fails.append(f"home {c['home']}")
    if not (c["etiquette"]["title_5"] and c["etiquette"]["table_rows"] == 5 and c["etiquette"]["old_title"] == 0):
        fails.append(f"etiquette {c['etiquette']}")
    if not (c["theme_free"]["badge_15"] and c["theme_free"]["cards"] == 15 and c["theme_free"]["has_dangjeong"] and c["theme_free"]["new_period"] and c["theme_free"]["old_period"] == 0):
        fails.append(f"theme_free {c['theme_free']}")
    if not (c["theme_monday"]["badge_7"] and c["theme_monday"]["heading_7"] and c["theme_monday"]["cards"] == 7 and not c["theme_monday"]["aradong_card"] and c["theme_monday"]["phone_note"] and c["theme_monday"]["null_note_8"]):
        fails.append(f"theme_monday {c['theme_monday']}")
    if not (c["winter"]["source_links"] >= 6 and c["winter"]["new_sources"] and c["winter"]["old_claims"] == 0 and c["winter"]["new_summary"]):
        fails.append(f"winter {c['winter']}")
    if not (c["reservation"]["source_links"] >= 3 and c["reservation"]["new_source"] and c["reservation"]["verified_done"] == 0 and c["reservation"]["old_claims"] == 0):
        fails.append(f"reservation {c['reservation']}")
    if not (c["join"]["source_links"] >= 2 and c["join"]["new_source"] and c["join"]["old_claims"] == 0):
        fails.append(f"join {c['join']}")
    if not (c["aradong"]["related_title"] and c["aradong"]["related_link_count"] == 3 and c["aradong"]["closed_note_new"] and c["aradong"]["phone_check_count"] == 3):
        fails.append(f"aradong {c['aradong']}")
    if not (c["dangjeong"]["new_fee"] and c["dangjeong"]["huic_source"] and c["dangjeong"]["monday_closed_badge"] and c["dangjeong"]["old_period"] == 0):
        fails.append(f"dangjeong {c['dangjeong']}")
    if shots["home_filter"]["counts"] != {"all": "표시 50곳", "free": "표시 15곳", "monday": "표시 7곳"}:
        fails.append(f"filter counts {shots['home_filter']['counts']}")
    for name in ("etiquette", "theme_free", "theme_monday", "aradong_related"):
        s = shots[name]
        if s["http_status"] != 200 or s["console_errors"] or s["page_errors"] or s["http_errors"] or s["overflowPx"] or not s["h1Visible"] or s["mihwakin"] or s["check_need_excl_phone"] or s["banned"]:
            fails.append(f"live playwright {name}: {s}")
    ar = shots["aradong_related"]
    if ar.get("link_count") != 3 or not ar.get("headingVisible") or not all(b["inView"] and b["h"] >= 44 for b in ar.get("link_boxes", [])):
        fails.append(f"aradong related guides live: {ar}")

    out["result"] = "PASS" if not fails else "FAIL"
    out["failures"] = fails

    QA_DIR.mkdir(parents=True, exist_ok=True)
    (QA_DIR / "live_verify_copyfix_p058_20270101.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("=== parkgolflink PG-AI-COPYFIX-20270101 P0-5~P0-8 LIVE VERIFY ===")
    print(f"sitemap={sm_status} urls={len(locs)} http200={out['http_200']}/{len(locs)} index_follow={out['index_follow']}/{len(locs)} robots_bad={len(robots_bad)}")
    print(f"totals={tot} phone_check_pages={len(out['phone_check_pages'])}")
    for name, rec in checks.items():
        print(f"[{name}] {json.dumps(rec, ensure_ascii=False)}")
    print(f"home filter counts: {shots['home_filter']['counts']}")
    for name in ("etiquette", "theme_free", "theme_monday", "aradong_related"):
        s = shots[name]
        print(f"[shot {name}] {s['http_status']} overflow={s['overflowPx']} h1={s['h1Visible']} console={s['console_errors']} pageerr={s['page_errors']} http>=400={s['http_errors']} 미확인={s['mihwakin']} 확인필요(전화외)={s['check_need_excl_phone']} -> {s['screenshot']} ({s['size_bytes']} bytes)")
    print(f"aradong related live: headingVisible={ar.get('headingVisible')} sectionHeight={ar.get('sectionHeight')} links={ar.get('link_count')} boxes={ar.get('link_boxes')}")
    print(f"RESULT: {out['result']} failures={len(fails)}")
    for f in fails[:20]:
        print("  -", f)
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
