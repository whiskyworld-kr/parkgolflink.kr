#!/usr/bin/env python3
"""파크골프링크 — 문의·소개·약관 카피 반영 QA (PG-PAGES-CONTACT-ABOUT-TERMS-20261231).

dist/ 를 127.0.0.1 임의 포트로 서빙한 뒤(외부 노출 없음), 세 뷰포트
(360x780, 390x844, 1280x800)에서 /about.html · /contact.html · /terms.html 를 검사한다.

검사 항목
  - horizontal overflow (px) == 0
  - computed body font-size >= 17px
  - 인터랙티브 터치 대상 min-height/min-width >= 44px (인라인 본문 링크·skip link 제외)
  - console error 0, pageerror 0, HTTP >= 400 0, requestfailed 0
  - meta robots == index,follow, h1 즉시 표시
  - 금지어(1음절, U+C2FC) 0건, {{CONTACT_EMAIL}} 0건
  - 보이는 글자에 VERIFIED / NEED_REVIEW / UNVERIFIED / UNKNOWN / index,follow /
    sitemap.xml / robots.txt / null 0건
  - 문의 페이지: gentlemcw@gmail.com 표시 + 44px 이상 mailto 버튼 + 360 뷰포트 첫 화면 안에 버튼 노출
  - 스크린샷: /workspace/downloads/parkgolf_policy_copy_20261231/
      policy-m360-contact.png, policy-m360-about.png (+ policy-m360-terms.png)

실행:  python3 scripts/qa_policy.py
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

# 이 환경의 chromium-headless-shell 은 시스템에 없는 공유 라이브러리(libnspr4 등)를
# /workspace/.libs 아래에서 찾는다. 브라우저 실행 전에 LD_LIBRARY_PATH 를 맞춘다.
_LIBS = "/workspace/.libs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
QA_DIR = ROOT / "qa"
SHOTS_DIR = Path("/workspace/downloads/parkgolf_policy_copy_20261231")
PAGES = ["/about.html", "/contact.html", "/terms.html"]
TECH_TOKENS = ["VERIFIED", "NEED_REVIEW", "UNVERIFIED", "UNKNOWN", "index,follow", "sitemap.xml", "robots.txt", "null"]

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
  const vh = window.innerHeight;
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

  const h1 = document.querySelector('h1');
  const h1Rect = h1 ? h1.getBoundingClientRect() : null;
  const h1Visible = !!(h1 && h1Rect && h1Rect.width > 0 && h1Rect.height > 0 && getComputedStyle(h1).visibility !== 'hidden');

  const robots = document.querySelector('meta[name="robots"]');
  const rawHtml = docEl.outerHTML || '';
  const visibleText = body ? body.innerText : '';
  const forbiddenCount = (rawHtml + '\n' + visibleText).match(/\uC2FC/g)?.length || 0;
  const contactTokenCount = (rawHtml.match(/CONTACT_EMAIL/g) || []).length;
  const techTokens = {};
  for (const tok of ['VERIFIED', 'NEED_REVIEW', 'UNVERIFIED', 'UNKNOWN', 'index,follow', 'sitemap.xml', 'robots.txt', 'null']) {
    techTokens[tok] = (visibleText.match(new RegExp(tok, 'g')) || []).length;
  }

  const mailBtns = Array.from(document.querySelectorAll('a[href^="mailto:gentlemcw@gmail.com"]'));
  const mailInfo = mailBtns.map((a) => {
    const r = a.getBoundingClientRect();
    return {
      href: a.getAttribute('href'),
      text: (a.textContent || '').trim().replace(/\s+/g, ' '),
      className: a.className || '',
      height: Math.round(r.height * 100) / 100,
      width: Math.round(r.width * 100) / 100,
      top: Math.round(r.top * 100) / 100,
      bottom: Math.round(r.bottom * 100) / 100,
      fontSize: parseFloat(getComputedStyle(a).fontSize),
      aboveFold: r.top >= 0 && r.bottom <= vh,
    };
  });
  const emailTextShown = visibleText.includes('gentlemcw@gmail.com');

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
    vw, vh, scrollW, overflowPx, overflowers, bodyFont,
    touchTargets: visible.length,
    minTouchHeight: minH === null ? null : Math.round(minH * 100) / 100,
    minTouchWidth: minW === null ? null : Math.round(minW * 100) / 100,
    minHInfo, minWInfo,
    h1Visible,
    h1Text: h1 ? h1.textContent.trim().slice(0, 60) : null,
    robotsContent: robots ? robots.getAttribute('content') : null,
    forbiddenCount, contactTokenCount, techTokens,
    mailInfo, emailTextShown,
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


def main() -> int:
    if not (DIST / "index.html").exists():
        print("dist/ 가 없습니다. 먼저 python3 scripts/build.py 를 실행하세요.", file=sys.stderr)
        return 1

    httpd, port = start_server()
    base = f"http://127.0.0.1:{port}"
    failures: list[str] = []
    results: dict = {
        "base_url": base,
        "pages": PAGES,
        "viewports": VIEWPORTS,
        "per_viewport": {},
        "screenshots": [],
    }

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)

            for vp in VIEWPORTS:
                ctx = browser.new_context(viewport={"width": vp["width"], "height": vp["height"]}, device_scale_factor=1)
                agg = {
                    "max_overflow_px": 0, "max_overflow_page": None,
                    "min_body_font_px": None,
                    "min_touch_height_px": None, "min_touch_height_page": None, "min_touch_height_info": None,
                    "min_touch_width_px": None, "min_touch_width_page": None, "min_touch_width_info": None,
                    "console_errors": 0, "page_errors": 0, "http_ge_400": 0, "request_failed": 0,
                    "forbidden_word_hits": 0, "contact_token_hits": 0,
                    "tech_token_hits": 0,
                    "per_page": {},
                }
                for path in PAGES:
                    page = ctx.new_page()
                    console_errors: list[str] = []
                    page_errors: list[str] = []
                    http_errors: list[str] = []
                    req_failed: list[str] = []
                    page.on("console", lambda msg, b=console_errors: b.append(msg.text) if msg.type == "error" else None)
                    page.on("pageerror", lambda err, b=page_errors: b.append(str(err)))
                    page.on("response", lambda resp, b=http_errors: b.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None)
                    page.on("requestfailed", lambda req, b=req_failed: b.append(f"{req.url} {req.failure}"))

                    resp = page.goto(base + path, wait_until="load", timeout=20000)
                    status = resp.status if resp else None
                    page.wait_for_timeout(60)
                    m = page.evaluate(METRICS_JS)
                    m["httpStatus"] = status
                    m["consoleErrors"] = console_errors
                    m["pageErrors"] = page_errors
                    m["httpErrors"] = http_errors
                    m["requestFailed"] = req_failed
                    page.close()

                    tech_total = sum(m["techTokens"].values())
                    agg["max_overflow_px"] = max(agg["max_overflow_px"], m["overflowPx"])
                    if m["overflowPx"] > 0:
                        agg["max_overflow_page"] = path
                    if agg["min_body_font_px"] is None or m["bodyFont"] < agg["min_body_font_px"]:
                        agg["min_body_font_px"] = m["bodyFont"]
                    if m["minTouchHeight"] is not None and (agg["min_touch_height_px"] is None or m["minTouchHeight"] < agg["min_touch_height_px"]):
                        agg["min_touch_height_px"] = m["minTouchHeight"]
                        agg["min_touch_height_page"] = path
                        agg["min_touch_height_info"] = m["minHInfo"]
                    if m["minTouchWidth"] is not None and (agg["min_touch_width_px"] is None or m["minTouchWidth"] < agg["min_touch_width_px"]):
                        agg["min_touch_width_px"] = m["minTouchWidth"]
                        agg["min_touch_width_page"] = path
                        agg["min_touch_width_info"] = m["minWInfo"]
                    agg["console_errors"] += len(console_errors)
                    agg["page_errors"] += len(page_errors)
                    agg["http_ge_400"] += len(http_errors)
                    agg["request_failed"] += len(req_failed)
                    agg["forbidden_word_hits"] += m["forbiddenCount"]
                    agg["contact_token_hits"] += m["contactTokenCount"]
                    agg["tech_token_hits"] += tech_total

                    page_fail: list[str] = []
                    if status != 200:
                        page_fail.append(f"HTTP {status}")
                    if m["overflowPx"] > 0:
                        page_fail.append(f"overflow {m['overflowPx']}px: {m['overflowers']}")
                    if m["bodyFont"] < 17:
                        page_fail.append(f"body font {m['bodyFont']}px < 17px")
                    if m["minTouchHeight"] is not None and m["minTouchHeight"] < 44:
                        page_fail.append(f"touch height {m['minTouchHeight']}px < 44px ({m['minHInfo']})")
                    if m["minTouchWidth"] is not None and m["minTouchWidth"] < 44:
                        page_fail.append(f"touch width {m['minTouchWidth']}px < 44px ({m['minWInfo']})")
                    if console_errors:
                        page_fail.append(f"console errors: {console_errors[:3]}")
                    if page_errors:
                        page_fail.append(f"page errors: {page_errors[:3]}")
                    if http_errors:
                        page_fail.append(f"http >=400: {http_errors[:3]}")
                    if req_failed:
                        page_fail.append(f"request failed: {req_failed[:3]}")
                    if m["robotsContent"] != "index,follow":
                        page_fail.append(f"robots meta = {m['robotsContent']!r}")
                    if not m["h1Visible"]:
                        page_fail.append("h1 not visible at load")
                    if m["forbiddenCount"]:
                        page_fail.append(f"forbidden word hits: {m['forbiddenCount']}")
                    if m["contactTokenCount"]:
                        page_fail.append(f"CONTACT_EMAIL token hits: {m['contactTokenCount']}")
                    if tech_total:
                        page_fail.append(f"visible tech token: {m['techTokens']}")

                    if path == "/contact.html":
                        if not m["emailTextShown"]:
                            page_fail.append("contact email text not shown")
                        btn_like = [x for x in m["mailInfo"] if x["height"] >= 44]
                        if not btn_like:
                            page_fail.append(f"no 44px+ mailto link/button: {m['mailInfo']}")
                        if vp["name"] == "m360":
                            above = [x for x in m["mailInfo"] if x["aboveFold"] and x["height"] >= 44]
                            if not above:
                                page_fail.append(f"mailto button not above the fold at 360: {m['mailInfo']}")

                    if page_fail:
                        failures.append(f"[{vp['name']}] {path}: " + "; ".join(page_fail))

                    agg["per_page"][path] = {
                        "overflowPx": m["overflowPx"],
                        "bodyFont": m["bodyFont"],
                        "minTouchHeight": m["minTouchHeight"],
                        "minTouchHeightInfo": m["minHInfo"],
                        "minTouchWidth": m["minTouchWidth"],
                        "minTouchWidthInfo": m["minWInfo"],
                        "touchTargets": m["touchTargets"],
                        "httpStatus": status,
                        "consoleErrors": len(console_errors),
                        "pageErrors": len(page_errors),
                        "techTokens": m["techTokens"],
                        "forbiddenCount": m["forbiddenCount"],
                        "contactTokenCount": m["contactTokenCount"],
                        "h1Text": m["h1Text"],
                        "mailInfo": m["mailInfo"],
                    }
                results["per_viewport"][vp["name"]] = agg
                ctx.close()

            # 스크린샷 (360x780, 2x)
            SHOTS_DIR.mkdir(parents=True, exist_ok=True)
            shot_ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2)
            sp = shot_ctx.new_page()
            for path, shot_name in [
                ("/contact.html", "policy-m360-contact.png"),
                ("/about.html", "policy-m360-about.png"),
                ("/terms.html", "policy-m360-terms.png"),
            ]:
                sp.goto(base + path, wait_until="load")
                sp.wait_for_timeout(150)
                out = SHOTS_DIR / shot_name
                sp.screenshot(path=str(out))
                results["screenshots"].append(str(out))
            shot_ctx.close()
            browser.close()

        summary = {
            "pages_tested": len(PAGES),
            "total_checks": len(PAGES) * len(VIEWPORTS),
            "max_overflow_px": max(v["max_overflow_px"] for v in results["per_viewport"].values()),
            "min_body_font_px": min(v["min_body_font_px"] for v in results["per_viewport"].values()),
            "min_touch_height_px": min(v["min_touch_height_px"] for v in results["per_viewport"].values()),
            "min_touch_width_px": min(v["min_touch_width_px"] for v in results["per_viewport"].values()),
            "console_errors": sum(v["console_errors"] for v in results["per_viewport"].values()),
            "page_errors": sum(v["page_errors"] for v in results["per_viewport"].values()),
            "http_ge_400": sum(v["http_ge_400"] for v in results["per_viewport"].values()),
            "forbidden_word_hits": sum(v["forbidden_word_hits"] for v in results["per_viewport"].values()),
            "contact_token_hits": sum(v["contact_token_hits"] for v in results["per_viewport"].values()),
            "tech_token_hits": sum(v["tech_token_hits"] for v in results["per_viewport"].values()),
            "failures": len(failures),
        }
        results["summary"] = summary
        results["failures"] = failures
        QA_DIR.mkdir(parents=True, exist_ok=True)
        report = QA_DIR / "qa_report_policy_20261231.json"
        report.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        print("=== parkgolflink policy copy Playwright QA (PG-PAGES-CONTACT-ABOUT-TERMS-20261231) ===")
        print(f"pages x viewports: {len(PAGES)} x {len(VIEWPORTS)} = {summary['total_checks']} checks")
        for name, v in results["per_viewport"].items():
            print(
                f"[{name}] overflow max={v['max_overflow_px']}px | body font min={v['min_body_font_px']}px"
                f" | touch h min={v['min_touch_height_px']}px ({v['min_touch_height_info']})"
                f" | touch w min={v['min_touch_width_px']}px"
                f" | console={v['console_errors']} pageerr={v['page_errors']} http>=400={v['http_ge_400']}"
                f" | forbidden={v['forbidden_word_hits']} contact_token={v['contact_token_hits']} tech={v['tech_token_hits']}"
            )
        for name, v in results["per_viewport"].items():
            mi = v["per_page"]["/contact.html"]["mailInfo"]
            print(f"[{name}] contact mailto:", json.dumps(mi, ensure_ascii=False))
        print("screenshots:", results["screenshots"])
        print(f"FAILURES: {len(failures)}")
        for f in failures:
            print("  -", f)
        print(f"report: {report}")
        return 1 if failures else 0
    finally:
        httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    sys.exit(main())
