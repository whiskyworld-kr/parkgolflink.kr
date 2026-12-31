#!/usr/bin/env python3
"""파크골프링크 (ParkGolfLink) — H4 로컬 Playwright QA (PG-H4-VERIFIED50-20261231).

dist/ 를 127.0.0.1 임의 포트로 서빙한 뒤(외부 노출 없음), 세 뷰포트
(360x780, 390x844, 1280x800)에서 sitemap.xml 의 모든 페이지를 동적으로 검사한다.

검사 항목
  - horizontal overflow (px) == 0
  - computed body font-size >= 17px
  - 인터랙티브 터치 대상 min-height >= 44px (인라인 본문 링크·skip link 제외)
  - 스플래시 요소 0, 전체 화면 고정 오버레이 0, h1 즉시 표시
  - console error 0, pageerror 0, HTTP >= 400 0, requestfailed 0
  - meta robots == index,follow (공개 색인)
  - 금지어(1음절, U+C2FC) 0건
  - 구장·가이드 상세 페이지의 공식 출처 외부 링크(target=_blank rel=noopener noreferrer) 1개 이상
  - notice_banner 안내띠 렌더링 페이지 수(5곳 = 15건) 일치
  - 뒤로가기 스택·부모 폴백·스크롤 복원 동작
  - 스크린샷 저장 (/workspace/downloads/parkgolf_h4_20261231/): h4-m360-home.png,
    h4-m360-region-seoul.png, h4-m360-new-course.png (+ h4-m360-contact.png)
  - 보이는 글자에 UNKNOWN / UNVERIFIED / NEED_REVIEW / VERIFIED_CANDIDATE / null 0건
  - 푸터 필수 링크 4개 + 문의 이메일(mailto:gentlemcw@gmail.com) 유지
  - 안내띠 기대 페이지 수는 data/courses.json 의 notice_banner 보유 구장에서 자동 계산

실행:  python3 scripts/qa_h4.py            (전체 뷰포트 + 내비 + 스크린샷)
       python3 scripts/qa_h4.py m360       (해당 뷰포트만, 부분 리포트)

실행:  python3 scripts/qa_playwright.py
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
from pathlib import Path
from urllib.parse import urlparse

# 이 환경의 chromium-headless-shell 은 시스템에 없는 공유 라이브러리(libnspr4 등)를
# /workspace/.libs 아래에서 찾는다. 브라우저 실행 전에 LD_LIBRARY_PATH 를 맞춘다.
_LIBS = "/workspace/.libs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
QA_DIR = ROOT / "qa"
SHOTS_DIR = Path("/workspace/downloads/parkgolf_h4_20261231")
def _expected_notice_slugs() -> list[str]:
    courses = json.loads((ROOT / "data" / "courses.json").read_text(encoding="utf-8"))["courses"]
    return [
        f"/course/{c['region']}/{c['slug']}/"
        for c in courses
        if c.get("status") == "VERIFIED" and c.get("notice_banner")
    ]


EXPECTED_NOTICE_SLUGS = _expected_notice_slugs()
NEW_COURSE_SHOT_PATH = "/course/gangwon/gangwon-sancheoneo-parkgolf/"

VIEWPORTS = [
    {"name": "m360", "width": 360, "height": 780},
    {"name": "m390", "width": 390, "height": 844},
    {"name": "pc1280", "width": 1280, "height": 800},
]

METRICS_JS = r"""
() => {
  const docEl = document.documentElement;
  const body = document.body;
  const vw = window.innerWidth;
  const scrollW = Math.max(docEl.scrollWidth, body ? body.scrollWidth : 0);
  const overflowPx = Math.max(0, scrollW - vw);
  const bodyFont = body ? parseFloat(getComputedStyle(body).fontSize) : 0;

  const interactiveSel = 'a[href], button, [role="button"], input, select, textarea, summary';
  const all = Array.from(document.querySelectorAll(interactiveSel));
  const visible = all.filter((el) => {
    if (el.classList.contains('inline-link') || el.classList.contains('skip-link')) return false;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  });
  let minH = null, minW = null, minHInfo = null, minWInfo = null;
  const describe = (el) => {
    const cls = (el.className && typeof el.className === 'string') ? '.' + el.className.trim().split(/\s+/).join('.') : '';
    const label = (el.getAttribute('aria-label') || el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 28);
    return el.tagName.toLowerCase() + cls + ' "' + label + '"';
  };
  for (const el of visible) {
    const r = el.getBoundingClientRect();
    if (minH === null || r.height < minH) { minH = r.height; minHInfo = describe(el); }
    if (minW === null || r.width < minW) { minW = r.width; minWInfo = describe(el); }
  }

  const splashEls = document.querySelectorAll('[class*="splash" i], [id*="splash" i]').length;
  const overlays = Array.from(document.querySelectorAll('body *')).filter((el) => {
    const cs = getComputedStyle(el);
    if (cs.position !== 'fixed' && cs.position !== 'absolute') return false;
    if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) < 0.5) return false;
    const r = el.getBoundingClientRect();
    return r.width >= vw * 0.9 && r.height >= window.innerHeight * 0.9;
  }).length;

  const h1 = document.querySelector('h1');
  const h1Rect = h1 ? h1.getBoundingClientRect() : null;
  const h1Visible = !!(h1 && h1Rect && h1Rect.width > 0 && h1Rect.height > 0 && getComputedStyle(h1).visibility !== 'hidden');

  const robots = document.querySelector('meta[name="robots"]');
  const text = (docEl.outerHTML || '') + '\n' + (body ? body.innerText : '');
  const forbiddenCount = (text.match(/\uC2FC/g) || []).length;
  const visibleText = body ? body.innerText : '';
  const techTokens = {};
  for (const tok of ['UNKNOWN', 'UNVERIFIED', 'NEED_REVIEW', 'VERIFIED_CANDIDATE', 'null']) {
    techTokens[tok] = (visibleText.match(new RegExp(tok, 'g')) || []).length;
  }
  const unknownKoreanCount = (visibleText.match(/미확인/g) || []).length;
  const footerLinks = document.querySelectorAll('.site-footer .footer-links a').length;
  const footerMail = document.querySelectorAll('.site-footer a.footer-mail[href="mailto:gentlemcw@gmail.com"]').length;

  const overflowers = [];
  if (overflowPx > 0) {
    for (const el of Array.from(document.querySelectorAll('body *'))) {
      const r = el.getBoundingClientRect();
      if (r.right > vw + 1 || r.left < -1) {
        overflowers.push(describe(el) + ' left=' + Math.round(r.left) + ' right=' + Math.round(r.right));
        if (overflowers.length >= 8) break;
      }
    }
  }

  return {
    vw: vw,
    scrollW: scrollW,
    overflowPx: overflowPx,
    overflowers: overflowers,
    bodyFont: bodyFont,
    touchTargets: visible.length,
    minTouchHeight: minH === null ? null : Math.round(minH * 100) / 100,
    minTouchWidth: minW === null ? null : Math.round(minW * 100) / 100,
    minHInfo: minHInfo,
    minWInfo: minWInfo,
    splashEls: splashEls,
    overlays: overlays,
    h1Visible: h1Visible,
    h1Text: h1 ? h1.textContent.trim().slice(0, 60) : null,
    robotsContent: robots ? robots.getAttribute('content') : null,
    forbiddenCount: forbiddenCount,
    backButtons: document.querySelectorAll('button[data-back]').length,
    scrollRestoration: history.scrollRestoration,
    noticeBanners: document.querySelectorAll('.notice-banner').length,
    cardNotices: document.querySelectorAll('.course-card__notice').length,
    extSourceLinks: document.querySelectorAll('a.source-link[target="_blank"][rel="noopener noreferrer"]').length,
    techTokens: techTokens,
    unknownKoreanCount: unknownKoreanCount,
    footerLinks: footerLinks,
    footerMail: footerMail,
  };
}
"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):  # noqa: A002 - silence server log
        pass


def start_server() -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(DIST))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def sitemap_paths() -> list[str]:
    text = (DIST / "sitemap.xml").read_text(encoding="utf-8")
    paths = []
    for loc in re.findall(r"<loc>(.*?)</loc>", text):
        paths.append(urlparse(loc).path)
    return paths


def main() -> int:
    if not (DIST / "index.html").exists():
        print("dist/ 가 없습니다. 먼저 python3 scripts/build.py 를 실행하세요.", file=sys.stderr)
        return 1

    httpd, port = start_server()
    base = f"http://127.0.0.1:{port}"
    paths = sitemap_paths()
    selected = sys.argv[1] if len(sys.argv) > 1 else "all"
    if selected == "all":
        run_vps = VIEWPORTS
    else:
        run_vps = [v for v in VIEWPORTS if v["name"] == selected]
        if not run_vps:
            print(f"알 수 없는 뷰포트: {selected} (m360 | m390 | pc1280 | all)", file=sys.stderr)
            return 2
    full_run = selected == "all"
    failures: list[str] = []
    results: dict = {
        "base_url": base,
        "viewports": VIEWPORTS,
        "pages_tested": len(paths),
        "paths": paths,
        "per_viewport": {},
        "per_page_failures": {},
        "nav_tests": {},
        "screenshots": [],
    }

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)

            # ── 1) 전 페이지 × 3 뷰포트 측정 ──
            for vp in run_vps:
                ctx = browser.new_context(
                    viewport={"width": vp["width"], "height": vp["height"]},
                    device_scale_factor=1,
                )
                agg = {
                    "pages": 0,
                    "max_overflow_px": 0,
                    "max_overflow_page": None,
                    "min_body_font_px": None,
                    "min_touch_height_px": None,
                    "min_touch_height_page": None,
                    "min_touch_height_info": None,
                    "min_touch_width_px": None,
                    "total_touch_targets": 0,
                    "console_errors": 0,
                    "page_errors": 0,
                    "http_ge_400": 0,
                    "request_failed": 0,
                    "splash_elements": 0,
                    "fullscreen_overlays": 0,
                    "h1_not_visible": 0,
                    "forbidden_word_hits": 0,
                    "robots_violations": 0,
                    "back_button_violations": 0,
                    "scroll_restoration_not_manual": 0,
                    "tech_token_hits": 0,
                    "tech_token_pages": [],
                    "unknown_korean_total": 0,
                    "unknown_korean_page_count": 0,
                    "footer_link_violations": 0,
                    "footer_mail_violations": 0,
                    "per_page": {},
                }

                for path in paths:
                    page = ctx.new_page()
                    console_errors: list[str] = []
                    page_errors: list[str] = []
                    http_errors: list[str] = []
                    req_failed: list[str] = []

                    page.on("console", lambda msg, bucket=console_errors: bucket.append(msg.text) if msg.type == "error" else None)
                    page.on("pageerror", lambda err, bucket=page_errors: bucket.append(str(err)))
                    page.on("response", lambda resp, bucket=http_errors: bucket.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None)
                    page.on("requestfailed", lambda req, bucket=req_failed: bucket.append(f"{req.url} {req.failure}"))

                    resp = page.goto(base + path, wait_until="load", timeout=20000)
                    status = resp.status if resp else None
                    if status is None or status >= 400:
                        http_errors.append(f"document {status} {path}")
                    page.wait_for_timeout(40)

                    m = page.evaluate(METRICS_JS)
                    m["http_status"] = status
                    m["console_errors"] = len(console_errors)
                    m["page_errors"] = len(page_errors)
                    m["http_errors"] = len(http_errors)
                    m["request_failed"] = len(req_failed)

                    agg["pages"] += 1
                    agg["total_touch_targets"] += m["touchTargets"]
                    if m["overflowPx"] > agg["max_overflow_px"]:
                        agg["max_overflow_px"] = m["overflowPx"]
                        agg["max_overflow_page"] = path
                    if agg["min_body_font_px"] is None or m["bodyFont"] < agg["min_body_font_px"]:
                        agg["min_body_font_px"] = m["bodyFont"]
                    if m["minTouchHeight"] is not None:
                        if agg["min_touch_height_px"] is None or m["minTouchHeight"] < agg["min_touch_height_px"]:
                            agg["min_touch_height_px"] = m["minTouchHeight"]
                            agg["min_touch_height_page"] = path
                            agg["min_touch_height_info"] = m["minHInfo"]
                    if m["minTouchWidth"] is not None:
                        if agg["min_touch_width_px"] is None or m["minTouchWidth"] < agg["min_touch_width_px"]:
                            agg["min_touch_width_px"] = m["minTouchWidth"]
                    agg["console_errors"] += len(console_errors)
                    agg["page_errors"] += len(page_errors)
                    agg["http_ge_400"] += len(http_errors)
                    agg["request_failed"] += len(req_failed)
                    agg["splash_elements"] += m["splashEls"]
                    agg["fullscreen_overlays"] += m["overlays"]
                    if not m["h1Visible"]:
                        agg["h1_not_visible"] += 1
                    agg["forbidden_word_hits"] += m["forbiddenCount"]
                    if m["robotsContent"] != "index,follow":
                        agg["robots_violations"] += 1
                    expected_back = 0 if path == "/" else 1
                    if m["backButtons"] != expected_back:
                        agg["back_button_violations"] += 1
                    if m["scrollRestoration"] != "manual":
                        agg["scroll_restoration_not_manual"] += 1
                    if m["noticeBanners"]:
                        agg["notice_banner_pages"] = agg.get("notice_banner_pages", 0) + 1
                    agg["ext_source_links_total"] = agg.get("ext_source_links_total", 0) + m["extSourceLinks"]
                    tech_total = sum(m["techTokens"].values())
                    agg["tech_token_hits"] += tech_total
                    if tech_total:
                        agg["tech_token_pages"].append({path: m["techTokens"]})
                    agg["unknown_korean_total"] += m["unknownKoreanCount"]
                    if m["unknownKoreanCount"]:
                        agg["unknown_korean_page_count"] += 1
                    if m["footerLinks"] != 4:
                        agg["footer_link_violations"] += 1
                    if m["footerMail"] != 1:
                        agg["footer_mail_violations"] += 1
                    is_guide_detail = path.startswith("/guide/") and path != "/guide/"
                    is_course_detail = path.startswith("/course/")
                    page_fail_src = None
                    if (is_guide_detail or is_course_detail) and m["extSourceLinks"] < 1:
                        page_fail_src = f"official source link missing (extSourceLinks={m['extSourceLinks']})"

                    page_fail = []
                    if m["overflowPx"] > 0:
                        page_fail.append(f"overflow {m['overflowPx']}px: {m['overflowers']}")
                    if m["bodyFont"] < 17:
                        page_fail.append(f"body font {m['bodyFont']}px < 17px")
                    if m["minTouchHeight"] is not None and m["minTouchHeight"] < 44:
                        page_fail.append(f"touch height {m['minTouchHeight']}px < 44px ({m['minHInfo']})")
                    if m["minTouchWidth"] is not None and m["minTouchWidth"] < 44:
                        page_fail.append(f"touch width {m['minTouchWidth']}px < 44px ({m['minWInfo']})")
                    if m["splashEls"] or m["overlays"]:
                        page_fail.append(f"splash/overlay detected (splash={m['splashEls']}, overlays={m['overlays']})")
                    if not m["h1Visible"]:
                        page_fail.append("h1 not visible at load")
                    if console_errors:
                        page_fail.append(f"console errors: {console_errors[:3]}")
                    if page_errors:
                        page_fail.append(f"page errors: {page_errors[:3]}")
                    if http_errors:
                        page_fail.append(f"http >=400: {http_errors[:3]}")
                    if req_failed:
                        page_fail.append(f"request failed: {req_failed[:3]}")
                    if m["robotsContent"] != "index,follow":
                        page_fail.append(f"robots meta = {m['robotsContent']!r} (expected index,follow)")
                    if m["forbiddenCount"]:
                        page_fail.append(f"forbidden word hits: {m['forbiddenCount']}")
                    if m["backButtons"] != expected_back:
                        page_fail.append(f"back button count {m['backButtons']} != {expected_back}")
                    if page_fail_src:
                        page_fail.append(page_fail_src)
                    if tech_total:
                        page_fail.append(f"visible tech token: {m['techTokens']}")
                    if m["footerLinks"] != 4:
                        page_fail.append(f"footer links {m['footerLinks']} != 4")
                    if m["footerMail"] != 1:
                        page_fail.append(f"footer mailto link {m['footerMail']} != 1")

                    if page_fail:
                        failures.append(f"[{vp['name']}] {path}: " + "; ".join(page_fail))
                        results["per_page_failures"].setdefault(f"{vp['name']} {path}", []).extend(page_fail)

                    agg["per_page"][path] = {
                        "overflowPx": m["overflowPx"],
                        "bodyFont": m["bodyFont"],
                        "minTouchHeight": m["minTouchHeight"],
                        "minTouchWidth": m["minTouchWidth"],
                        "touchTargets": m["touchTargets"],
                        "httpStatus": status,
                        "techTokens": m["techTokens"],
                        "unknownKorean": m["unknownKoreanCount"],
                    }
                    page.close()

                results["per_viewport"][vp["name"]] = agg
                ctx.close()

            # ── 2) 뒤로가기 스택 / 부모 폴백 / 스크롤 복원 ──
            ctx = browser.new_context(viewport={"width": 360, "height": 780})
            page = ctx.new_page()
            page.goto(base + "/region/", wait_until="load")
            page.click('a.region-tile[href="/region/gyeonggi/"]')
            page.wait_for_url(base + "/region/gyeonggi/")
            page.wait_for_load_state("load")
            page.click("a.course-card")
            page.wait_for_url(base + "/course/gyeonggi/yangpyeong/")
            page.wait_for_load_state("load")
            chain = [page.url]
            page.click("button[data-back]")
            page.wait_for_url(base + "/region/gyeonggi/")
            page.wait_for_load_state("load")
            chain.append(page.url)
            page.click("button[data-back]")
            page.wait_for_url(base + "/region/")
            page.wait_for_load_state("load")
            chain.append(page.url)
            page.click("button[data-back]")
            page.wait_for_url(base + "/")
            page.wait_for_load_state("load")
            chain.append(page.url)
            results["nav_tests"]["back_stack_chain"] = [u.replace(base, "") for u in chain]
            ok_chain = [u.replace(base, "") for u in chain] == [
                "/course/gyeonggi/yangpyeong/",
                "/region/gyeonggi/",
                "/region/",
                "/",
            ]
            if not ok_chain:
                failures.append(f"back stack chain unexpected: {chain}")
            page.close()

            # 부모 폴백: 스택이 빈 상태에서 바로 들어온 페이지
            ctx2 = browser.new_context(viewport={"width": 360, "height": 780})
            page2 = ctx2.new_page()
            page2.goto(base + "/region/seoul/", wait_until="load")
            page2.click("button[data-back]")
            page2.wait_for_url(base + "/region/")
            page2.wait_for_load_state("load")
            fb = page2.url.replace(base, "")
            results["nav_tests"]["fallback_parent"] = fb
            if fb != "/region/":
                failures.append(f"fallback parent unexpected: {fb}")
            page2.close()

            # 스크롤 복원
            ctx3 = browser.new_context(viewport={"width": 360, "height": 780})
            page3 = ctx3.new_page()
            page3.goto(base + "/guide/", wait_until="load")
            page3.evaluate("window.scrollTo(0, 400)")
            page3.wait_for_timeout(400)
            page3.evaluate("document.querySelector('a.guide-row').click()")
            page3.wait_for_url("**/guide/what-is-parkgolf/")
            page3.wait_for_load_state("load")
            page3.wait_for_timeout(120)
            page3.click("button[data-back]")
            page3.wait_for_url(base + "/guide/")
            page3.wait_for_load_state("load")
            page3.wait_for_timeout(200)
            restored_y = page3.evaluate("window.scrollY")
            results["nav_tests"]["scroll_restore_guide_list"] = {
                "expected_y": 400,
                "restored_y": restored_y,
                "ok": abs(restored_y - 400) <= 4,
            }
            if abs(restored_y - 400) > 4:
                failures.append(f"scroll restore failed: restored {restored_y} != 400")
            page3.close()
            ctx.close()
            ctx2.close()
            ctx3.close()

            # ── 3) 스크린샷 (360x780, 2x) ──
            SHOTS_DIR.mkdir(parents=True, exist_ok=True)
            shot_ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2)
            sp = shot_ctx.new_page()

            sp.goto(base + "/", wait_until="load")
            sp.wait_for_timeout(150)
            p1 = SHOTS_DIR / "h4-m360-home.png"
            sp.screenshot(path=str(p1))
            results["screenshots"].append(str(p1))

            sp.goto(base + "/region/seoul/", wait_until="load")
            sp.wait_for_timeout(150)
            p2 = SHOTS_DIR / "h4-m360-region-seoul.png"
            sp.screenshot(path=str(p2))
            results["screenshots"].append(str(p2))

            # 신규 구장 상세 (PG-H4 추가: 강원 화천 산천어 파크골프장 — 확인 못 한 칸의 한글 표시 포함)
            sp.goto(base + NEW_COURSE_SHOT_PATH, wait_until="load")
            sp.wait_for_timeout(150)
            p3 = SHOTS_DIR / "h4-m360-new-course.png"
            sp.screenshot(path=str(p3))
            results["screenshots"].append(str(p3))

            # 문의 페이지 (보강된 문의 이메일·문의 유형·처리 기준 시간)
            sp.goto(base + "/contact.html", wait_until="load")
            sp.wait_for_timeout(150)
            p4 = SHOTS_DIR / "h4-m360-contact.png"
            sp.screenshot(path=str(p4))
            results["screenshots"].append(str(p4))

            sp.close()
            shot_ctx.close()
            browser.close()

            # ── 4) 요약 ──
            summary = {
                "max_overflow_px": {name: v["max_overflow_px"] for name, v in results["per_viewport"].items()},
                "max_overflow_page": {name: v["max_overflow_page"] for name, v in results["per_viewport"].items()},
                "min_body_font_px": {name: v["min_body_font_px"] for name, v in results["per_viewport"].items()},
                "min_touch_height_px": {name: v["min_touch_height_px"] for name, v in results["per_viewport"].items()},
                "min_touch_height_page": {name: v["min_touch_height_page"] for name, v in results["per_viewport"].items()},
                "min_touch_height_info": {name: v["min_touch_height_info"] for name, v in results["per_viewport"].items()},
                "min_touch_width_px": {name: v["min_touch_width_px"] for name, v in results["per_viewport"].items()},
                "console_errors": sum(v["console_errors"] for v in results["per_viewport"].values()),
                "page_errors": sum(v["page_errors"] for v in results["per_viewport"].values()),
                "http_ge_400": sum(v["http_ge_400"] for v in results["per_viewport"].values()),
                "request_failed": sum(v["request_failed"] for v in results["per_viewport"].values()),
                "splash_elements": sum(v["splash_elements"] for v in results["per_viewport"].values()),
                "fullscreen_overlays": sum(v["fullscreen_overlays"] for v in results["per_viewport"].values()),
                "h1_not_visible": sum(v["h1_not_visible"] for v in results["per_viewport"].values()),
                "forbidden_word_hits": sum(v["forbidden_word_hits"] for v in results["per_viewport"].values()),
                "robots_violations": sum(v["robots_violations"] for v in results["per_viewport"].values()),
                "robots_expected": "index,follow",
                "back_button_violations": sum(v["back_button_violations"] for v in results["per_viewport"].values()),
                "scroll_restoration_not_manual": sum(v["scroll_restoration_not_manual"] for v in results["per_viewport"].values()),
                "notice_banner_pages": sum(v.get("notice_banner_pages", 0) for v in results["per_viewport"].values()),
                "ext_source_links_total": sum(v.get("ext_source_links_total", 0) for v in results["per_viewport"].values()),
                "tech_token_hits": sum(v["tech_token_hits"] for v in results["per_viewport"].values()),
                "unknown_korean_total": sum(v["unknown_korean_total"] for v in results["per_viewport"].values()),
                "unknown_korean_page_count": sum(v["unknown_korean_page_count"] for v in results["per_viewport"].values()),
                "footer_link_violations": sum(v["footer_link_violations"] for v in results["per_viewport"].values()),
                "footer_mail_violations": sum(v["footer_mail_violations"] for v in results["per_viewport"].values()),
                "pages_tested": len(paths),
                "total_checks": len(paths) * len(run_vps),
                "failures": len(failures),
            }
            results["summary"] = summary
            results["failures"] = failures
            expected_notice = len(EXPECTED_NOTICE_SLUGS) * len(run_vps)
            results["notice_banner_check"] = {
                "expected": expected_notice,
                "observed": summary["notice_banner_pages"],
                "ok": summary["notice_banner_pages"] == expected_notice,
            }
            if summary["notice_banner_pages"] != expected_notice:
                failures.append(
                    f"notice banner page count {summary['notice_banner_pages']} != {expected_notice}"
                )
            results["failures"] = failures
            QA_DIR.mkdir(parents=True, exist_ok=True)
            report_name = "qa_report_h4.json" if full_run else f"qa_h4_{selected}.json"
            results["viewport_filter"] = selected
            (QA_DIR / report_name).write_text(
                json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )

            print("=== parkgolflink (파크골프링크) H4 Playwright QA (PG-H4-VERIFIED50-20261231) ===")
            print(f"pages x viewports: {len(paths)} x {len(run_vps)} = {summary['total_checks']} checks (filter={selected})")
            for name, v in results["per_viewport"].items():
                print(
                    f"[{name}] overflow max={v['max_overflow_px']}px"
                    f" | body font min={v['min_body_font_px']}px"
                    f" | touch height min={v['min_touch_height_px']}px"
                    f" | touch width min={v['min_touch_width_px']}px"
                    f" | console err={v['console_errors']} pageerr={v['page_errors']} http>=400={v['http_ge_400']}"
                    f" | splash={v['splash_elements']} overlays={v['fullscreen_overlays']}"
                    f" | forbidden={v['forbidden_word_hits']} robots_bad={v['robots_violations']}"
                    f" | tech_tokens={v['tech_token_hits']} footer_bad={v['footer_link_violations']}/{v['footer_mail_violations']}"
                    f" | 미확인={v['unknown_korean_total']} ({v['unknown_korean_page_count']}p)"
                )
            print("nav tests:", json.dumps(results["nav_tests"], ensure_ascii=False))
            print("screenshots:", results["screenshots"])
            print(f"FAILURES: {len(failures)}")
            for f in failures[:40]:
                print("  -", f)
            print("notice banner check:", json.dumps(results["notice_banner_check"], ensure_ascii=False))
            print(f"ext source links total: {summary['ext_source_links_total']}")
            print(f"visible tech token hits: {summary['tech_token_hits']} | 미확인 total: {summary['unknown_korean_total']} on {summary['unknown_korean_page_count']} page-checks")
            print(f"report: {QA_DIR / report_name}")
            return 1 if failures else 0

    finally:
        httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    sys.exit(main())
