#!/usr/bin/env python3
"""파크골프링크 (ParkGolfLink) — PG-AI-COPYFIX-20270101 P0-1~P0-4 라이브 검증.

1) sitemap.xml 93 URL 전수: HTTP 200 · meta robots index,follow · noindex 0
   · 보이는 글자 스캔: '미확인' 0 · '확인 필요'는 '전화 확인 필요'만 · P0-1/P0-2 옛 문구 0
   · 금지어(1음절, U+C2FC) 0 · 기술 토큰 0 · 가이드·구장·지역·테마 페이지의 한 줄 안내 1회
2) 캐시 버스터(?cb=) HTML 확인: 홈 · 가이드 1편 · 구장 상세 1곳
3) Playwright 360×780(2x) 라이브 스크린샷 3장
   /workspace/downloads/parkgolf_copyfix_20270101/p0-m360-home.png
   /workspace/downloads/parkgolf_copyfix_20270101/p0-m360-guide.png
   /workspace/downloads/parkgolf_copyfix_20270101/p0-m360-course.png
결과: qa/live_verify_copyfix_p0_20270101.json

실행: python3 scripts/verify_live_copyfix_p0.py [--main-sha <sha>] [--gh-pages-sha <sha>]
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
SHOTS = Path("/workspace/downloads/parkgolf_copyfix_20270101")
ORIGIN = "https://parkgolflink.kr"
UA = "ParkGolfLink-QA/1.0 (read-only site verification; gentlemcw@gmail.com)"
FORBIDDEN = "\uc2fc"
TOKENS = ["UNKNOWN", "UNVERIFIED", "NEED_REVIEW", "VERIFIED_CANDIDATE", "null"]
P01 = ["협회 규정 PDF 세부 조항", "쿠팡파트너스", "외부 제휴 링크 없음", "문서 안내"]
P02 = ["편집 기준", "공식 출처로 확인된 내용만 반영", "확인되지 않은 수치는", "방문 전 운영기관 안내 우선", "공식 출처에 적힌 내용만 게시"]
P02_LINE = "요금과 예약 방법은 바뀔 수 있습니다. 가기 전에 구장 안내를 확인해 주세요."
P03_NEW = "가기 전에 꼭 알아야 할 예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다."
PHONE_CHECK = "전화 확인 필요"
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

    http_bad, robots_bad = [], []
    tot = {"mihwakin": 0, "check_need": 0, "phone_check": 0, "check_need_excl": 0, "forbidden": 0, "p01": 0, "p02": 0, "tokens": 0, "line_missing": 0}
    tok_detail = {t: 0 for t in TOKENS}
    pages = []
    for loc in locs:
        st, doc = fetch(loc)
        vt = visible_text(doc)
        meta_ok = '<meta name="robots" content="index,follow">' in doc
        noindex = 'name="robots" content="noindex' in doc
        if st != 200:
            http_bad.append({"url": loc, "status": st})
        if not meta_ok or noindex:
            robots_bad.append({"url": loc, "meta_ok": meta_ok, "noindex": noindex})
        path = re.sub(r"^https?://[^/]+", "", loc) or "/"
        is_content_page = (path.startswith("/guide/") and path != "/guide/") or path.startswith("/course/") or (path.startswith("/region/") and path != "/region/") or path.startswith("/theme/")
        rec = {
            "url": loc,
            "status": st,
            "index_follow": meta_ok and not noindex,
            "mihwakin": vt.count("미확인"),
            "check_need": vt.count("확인 필요"),
            "phone_check": vt.count(PHONE_CHECK),
            "check_need_excl_phone": vt.count("확인 필요") - vt.count(PHONE_CHECK),
            "banned": vt.count(FORBIDDEN),
            "p01": sum(vt.count(x) for x in P01),
            "p02_old": sum(vt.count(x) for x in P02),
            "plain_line": vt.count(P02_LINE),
            "tokens": sum(vt.count(t) for t in TOKENS),
        }
        if is_content_page and rec["plain_line"] != 1:
            tot["line_missing"] += 1
            rec["line_missing"] = True
        for k_src, k_dst in (("mihwakin", "mihwakin"), ("check_need", "check_need"), ("phone_check", "phone_check"), ("check_need_excl_phone", "check_need_excl"), ("banned", "forbidden"), ("p01", "p01"), ("p02_old", "p02"), ("tokens", "tokens")):
            tot[k_dst] += rec[k_src]
        for t in TOKENS:
            tok_detail[t] += vt.count(t)
        pages.append(rec)
    out["http_200"] = sum(1 for p in pages if p["status"] == 200)
    out["http_bad"] = http_bad
    out["index_follow"] = sum(1 for p in pages if p["index_follow"])
    out["robots_bad"] = robots_bad
    out["totals"] = tot
    out["tech_tokens"] = tok_detail
    out["phone_check_pages"] = [p["url"] for p in pages if p["phone_check"]]
    out["pages_with_mihwakin"] = [p["url"] for p in pages if p["mihwakin"]]

    # 홈·가이드·구장 상세 — 캐시 버스터로 새 HTML 확인
    cb_targets = {
        "home": "/",
        "guide": "/guide/what-is-parkgolf/",
        "course": "/course/jeju/jeju-aradong-parkgolf/",
    }
    cb_checks = {}
    for name, path in cb_targets.items():
        st, doc = fetch(ORIGIN + path + f"?cb={CB}")
        vt = visible_text(doc)
        cb_checks[name] = {
            "path": path,
            "status": st,
            "mihwakin": vt.count("미확인"),
            "check_need_excl_phone": vt.count("확인 필요") - vt.count(PHONE_CHECK),
            "phone_check": vt.count(PHONE_CHECK),
            "p01": sum(vt.count(x) for x in P01),
            "p02_old": sum(vt.count(x) for x in P02),
            "plain_line": vt.count(P02_LINE),
            "p03_new": P03_NEW in vt if name == "home" else None,
            "source_title_new": ('id="source-title">공식 출처 · 최종 확인일<' in doc) if name != "home" else None,
        }
    out["cache_busted"] = cb_checks

    # 라이브 Playwright 360×780 (2x) 스크린샷 3장
    SHOTS.mkdir(parents=True, exist_ok=True)
    shots = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2)
        for name, path in cb_targets.items():
            page = ctx.new_page()
            cerr, perr, herr = [], [], []
            page.on("console", lambda m, b=cerr: b.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e, b=perr: b.append(str(e)))
            page.on("response", lambda r, b=herr: b.append(f"{r.status} {r.url}") if r.status >= 400 else None)
            url = ORIGIN + path + f"?cb={CB}"
            resp = page.goto(url, wait_until="load", timeout=30000)
            page.wait_for_timeout(300)
            metrics = page.evaluate(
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
                    sourceNotes: document.querySelectorAll('.source-note').length,
                    sumCells: document.querySelectorAll('.summary-card .sum-cell').length,
                  };
                }"""
            )
            shot_path = SHOTS / f"p0-m360-{name}.png"
            page.screenshot(path=str(shot_path), full_page=False)
            shots[name] = {
                "url": url,
                "http_status": resp.status if resp else None,
                "screenshot": str(shot_path),
                "size_bytes": shot_path.stat().st_size,
                "console_errors": len(cerr),
                "page_errors": len(perr),
                "http_errors": len(herr),
                **metrics,
                "check_need_excl_phone": metrics["check_need"] - metrics["phone_check"],
            }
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
    for k in ("mihwakin", "forbidden", "p01", "p02", "tokens", "check_need_excl", "line_missing"):
        if tot[k]:
            fails.append(f"{k}={tot[k]}")
    for name, c in cb_checks.items():
        if c["status"] != 200 or c["mihwakin"] or c["check_need_excl_phone"] or c["p01"] or c["p02_old"]:
            fails.append(f"cache-busted {name}: {c}")
        if name == "home" and not c["p03_new"]:
            fails.append("home P0-3 new sentence not live")
        if name != "home" and (c["plain_line"] != 1 or not c["source_title_new"]):
            fails.append(f"{name} P0-2 line/title not live")
    for name, s in shots.items():
        if s["http_status"] != 200 or s["console_errors"] or s["page_errors"] or s["http_errors"] or s["overflowPx"] or not s["h1Visible"] or s["mihwakin"] or s["check_need_excl_phone"] or s["banned"]:
            fails.append(f"live playwright {name}: {s}")
    out["result"] = "PASS" if not fails else "FAIL"
    out["failures"] = fails

    QA_DIR.mkdir(parents=True, exist_ok=True)
    (QA_DIR / "live_verify_copyfix_p0_20270101.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("=== parkgolflink PG-AI-COPYFIX-20270101 P0-1~P0-4 LIVE VERIFY ===")
    print(f"sitemap={sm_status} urls={len(locs)} http200={out['http_200']}/{len(locs)} index_follow={out['index_follow']}/{len(locs)} robots_bad={len(robots_bad)}")
    print(f"totals={tot} tech_tokens={tok_detail}")
    print(f"phone_check pages={len(out['phone_check_pages'])} | 미확인 pages={len(out['pages_with_mihwakin'])}")
    print("cache-busted:", json.dumps(cb_checks, ensure_ascii=False))
    for name, s in shots.items():
        print(f"[{name}] {s['http_status']} overflow={s['overflowPx']} h1={s['h1Visible']} console={s['console_errors']} pageerr={s['page_errors']} http>=400={s['http_errors']} 미확인={s['mihwakin']} 확인필요(전화외)={s['check_need_excl_phone']} 전화확인필요={s['phone_check']} -> {s['screenshot']} ({s['size_bytes']} bytes)")
    print(f"RESULT: {out['result']} failures={len(fails)}")
    for f in fails[:20]:
        print("  -", f)
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
