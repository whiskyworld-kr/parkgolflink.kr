#!/usr/bin/env python3
"""파크골프링크 (ParkGolfLink) — PG-H4-ADDON-20261231 로컬 Playwright 전수 점검.

dist/ 를 127.0.0.1 임의 포트로 서빙(외부 노출 없음). 없는 경로는 GitHub Pages 처럼
HTTP 404 + dist/404.html 로 응답한다.

검사
  - sitemap.xml 의 93개 페이지 × 2뷰포트(360×780, 1280×800):
    console error 0 · pageerror 0 · HTTP ≥ 400 0 · requestfailed 0
    broken image 0 · <img> alt 누락 0 · http:// 리소스(혼합 콘텐츠) 0
    og:title / og:description / og:image / og:type / og:url 존재 + og:image = 기본 이미지
    meta robots = index,follow · 금지어(1음절) 0 · 가로 넘침 0
  - 404 페이지 (/no-such-page-check/, /no-such-page-check/deep/path/):
    HTTP 404 · 한글 h1 "페이지를 찾을 수 없습니다" · 버튼 2개(홈으로 가기 → /, 구장 찾기 → /region/,
    높이 ≥ 48px) · noindex,nofollow · 에셋 200 · console error 0
  - /assets/og-default.png: HTTP 200 · image/png · 1200×630
  - 404.html 은 sitemap.xml 에 없음

실행:  python3 scripts/qa_addon.py
결과:  qa/qa_report_addon_20261231.json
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
import time
from pathlib import Path

_LIBS = "/workspace/.libs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
QA_DIR = ROOT / "qa"
OUT = QA_DIR / "qa_report_addon_20261231.json"
OG_URL = "https://parkgolflink.kr/assets/og-default.png"
FORBIDDEN = "\uC2FC"

VIEWPORTS = [
    {"name": "m360", "width": 360, "height": 780},
    {"name": "pc1280", "width": 1280, "height": 800},
]

PAGE_JS = r"""
() => {
  const doc = document;
  const meta = (sel) => { const el = doc.querySelector(sel); return el ? el.getAttribute('content') : null; };
  const getProp = (p) => meta(`meta[property="${p}"]`);
  const canonical = (doc.querySelector('link[rel="canonical"]') || {}).href || null;
  const robots = meta('meta[name="robots"]');
  const imgs = Array.from(doc.images).map((im) => ({
    src: im.getAttribute('src'), alt: im.getAttribute('alt'), hasAlt: im.hasAttribute('alt'),
    complete: im.complete, naturalWidth: im.naturalWidth,
  }));
  const brokenImgs = imgs.filter((i) => !i.complete || i.naturalWidth === 0);
  const missingAlt = imgs.filter((i) => !i.hasAlt || (i.alt || '').trim() === '');
  const httpLinks = Array.from(doc.querySelectorAll('a[href^="http://"]')).map((a) => a.getAttribute('href'));
  const httpResources = Array.from(doc.querySelectorAll('link[href^="http://"], script[src^="http://"], img[src^="http://"], iframe[src^="http://"], source[src^="http://"]')).map((e) => e.getAttribute('href') || e.getAttribute('src'));
  const text = (doc.documentElement.outerHTML || '') + '\n' + (doc.body ? doc.body.innerText : '');
  const forbidden = (text.match(/\uC2FC/g) || []).length;
  const overflowPx = Math.max(0, doc.documentElement.scrollWidth - window.innerWidth);
  const h1 = doc.querySelector('h1');
  const h1Visible = !!(h1 && h1.getBoundingClientRect().width > 0 && getComputedStyle(h1).visibility !== 'hidden');
  return {
    title: doc.title,
    robots,
    canonical,
    og: {
      title: getProp('og:title'), description: getProp('og:description'), image: getProp('og:image'),
      type: getProp('og:type'), url: getProp('og:url'),
    },
    twCard: meta('meta[name="twitter:card"]'),
    imgCount: imgs.length, brokenImgs, missingAlt,
    httpLinks, httpResources,
    forbidden, overflowPx, h1Visible,
    bodyFont: parseFloat(getComputedStyle(doc.body).fontSize),
  };
}
"""

NOT_FOUND_JS = r"""
() => {
  const doc = document;
  const h1 = doc.querySelector('h1');
  const robots = (doc.querySelector('meta[name="robots"]') || {}).getAttribute('content');
  const buttons = Array.from(doc.querySelectorAll('.not-found__actions a')).map((a) => {
    const r = a.getBoundingClientRect();
    return { text: a.textContent.trim(), href: a.getAttribute('href'), height: Math.round(r.height * 100) / 100, width: Math.round(r.width * 100) / 100 };
  });
  const imgs = Array.from(doc.images).map((im) => ({ src: im.getAttribute('src'), hasAlt: im.hasAttribute('alt'), complete: im.complete, naturalWidth: im.naturalWidth }));
  const overflowPx = Math.max(0, doc.documentElement.scrollWidth - window.innerWidth);
  const text = (doc.documentElement.outerHTML || '') + '\n' + (doc.body ? doc.body.innerText : '');
  const cssLoaded = getComputedStyle(doc.querySelector('.btn') || doc.body).display !== '';
  return {
    title: doc.title,
    robots,
    h1: h1 ? h1.textContent.trim() : null,
    h1Visible: !!(h1 && h1.getBoundingClientRect().width > 0),
    buttons,
    headerBrand: !!doc.querySelector('.site-header .brand'),
    footer: !!doc.querySelector('.site-footer .footer-links'),
    ogImage: (doc.querySelector('meta[property="og:image"]') || {}).getAttribute('content'),
    imgCount: imgs.length,
    brokenImgs: imgs.filter((i) => !i.complete || i.naturalWidth === 0),
    missingAlt: imgs.filter((i) => !i.hasAlt),
    overflowPx, bodyFont: parseFloat(getComputedStyle(doc.body).fontSize),
    forbidden: (text.match(/\uC2FC/g) || []).length,
    cssLoaded,
  };
}
"""


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # 조용히
        pass

    def do_GET(self):
        from urllib.parse import urlparse, unquote
        path = unquote(urlparse(self.path).path)
        target = Path(self.translate_path(self.path))
        exists = target.is_file() or (target.is_dir() and (target / "index.html").is_file())
        if not exists:
            body = (DIST / "404.html").read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def do_HEAD(self):
        from urllib.parse import urlparse, unquote
        path = unquote(urlparse(self.path).path)
        target = Path(self.translate_path(self.path))
        exists = target.is_file() or (target.is_dir() and (target / "index.html").is_file())
        if not exists:
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            return
        super().do_HEAD()


def start_server() -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(Handler, directory=str(DIST))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def main() -> int:
    QA_DIR.mkdir(parents=True, exist_ok=True)
    sm = (DIST / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    origin = "https://parkgolflink.kr"
    paths = [loc.replace(origin, "") or "/" for loc in locs]

    httpd, port = start_server()
    base = f"http://127.0.0.1:{port}"
    failures: list[str] = []
    report: dict = {
        "task": "PG-H4-ADDON-20261231",
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sitemap_urls": len(locs),
        "viewports": VIEWPORTS,
        "per_viewport": {},
        "not_found_page": {},
        "og_image": {},
        "failures": [],
    }

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)

            for vp in VIEWPORTS:
                ctx = browser.new_context(viewport={"width": vp["width"], "height": vp["height"]}, device_scale_factor=1)
                page = ctx.new_page()
                console_errors: list[str] = []
                page_errors: list[str] = []
                bad_responses: list[str] = []
                failed_requests: list[str] = []
                http_res_ext: list[str] = []
                page.on("console", lambda m, b=console_errors: b.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e, b=page_errors: b.append(str(e)))
                page.on("response", lambda r, b=bad_responses: b.append(f"{r.status} {r.url}") if r.status >= 400 else None)
                page.on("requestfailed", lambda r, b=failed_requests: b.append(f"{r.url} {r.failure}"))
                page.on("request", lambda r, b=http_res_ext: b.append(r.url) if r.url.startswith("http://") and not r.url.startswith(base) else None)

                agg = {
                    "pages": 0, "console_errors": 0, "page_errors": 0, "http_ge_400": 0, "request_failed": 0,
                    "broken_images": 0, "missing_alt": 0, "img_total": 0,
                    "mixed_content_http_resources": 0, "http_anchor_pages": {}, "http_anchor_total": 0,
                    "og_missing": 0, "og_mismatch": 0, "robots_violations": 0, "forbidden_hits": 0,
                    "overflow_pages": 0, "max_overflow_px": 0, "h1_not_visible": 0, "min_body_font_px": None,
                    "pages_detail": {},
                }
                for path in paths:
                    console_errors.clear(); page_errors.clear(); bad_responses.clear(); failed_requests.clear(); http_res_ext.clear()
                    resp = page.goto(base + path, wait_until="load", timeout=20000)
                    status = resp.status if resp else None
                    page.wait_for_timeout(25)
                    m = page.evaluate(PAGE_JS)
                    pf: list[str] = []

                    agg["pages"] += 1
                    agg["img_total"] += m["imgCount"]
                    if status != 200:
                        pf.append(f"http {status}")
                    if console_errors:
                        agg["console_errors"] += len(console_errors); pf.append(f"console: {console_errors[:2]}")
                    if page_errors:
                        agg["page_errors"] += len(page_errors); pf.append(f"pageerror: {page_errors[:2]}")
                    if bad_responses:
                        agg["http_ge_400"] += len(bad_responses); pf.append(f"http>=400: {bad_responses[:2]}")
                    if failed_requests:
                        agg["request_failed"] += len(failed_requests); pf.append(f"requestfailed: {failed_requests[:2]}")
                    if http_res_ext:
                        agg["mixed_content_http_resources"] += len(http_res_ext); pf.append(f"http resource: {http_res_ext[:2]}")
                    if m["brokenImgs"]:
                        agg["broken_images"] += len(m["brokenImgs"]); pf.append(f"broken imgs: {m['brokenImgs'][:2]}")
                    if m["missingAlt"]:
                        agg["missing_alt"] += len(m["missingAlt"]); pf.append(f"missing alt: {m['missingAlt'][:2]}")
                    if m["httpLinks"]:
                        agg["http_anchor_pages"][path] = m["httpLinks"]
                        agg["http_anchor_total"] += len(m["httpLinks"])
                    og = m["og"]
                    og_missing = [k for k in ("title", "description", "image", "type", "url") if not og.get(k)]
                    if og_missing:
                        agg["og_missing"] += 1; pf.append(f"og missing: {og_missing}")
                    else:
                        if og["image"] != OG_URL:
                            agg["og_mismatch"] += 1; pf.append(f"og:image={og['image']}")
                        if og["url"] != m["canonical"]:
                            agg["og_mismatch"] += 1; pf.append(f"og:url {og['url']} != canonical {m['canonical']}")
                        if og["title"] != m["title"]:
                            agg["og_mismatch"] += 1; pf.append(f"og:title != title")
                        if og["type"] not in ("website", "article"):
                            agg["og_mismatch"] += 1; pf.append(f"og:type={og['type']}")
                    if m["robots"] != "index,follow":
                        agg["robots_violations"] += 1; pf.append(f"robots={m['robots']}")
                    if m["forbidden"]:
                        agg["forbidden_hits"] += m["forbidden"]; pf.append(f"forbidden={m['forbidden']}")
                    if m["overflowPx"] > 0:
                        agg["overflow_pages"] += 1
                        agg["max_overflow_px"] = max(agg["max_overflow_px"], m["overflowPx"])
                        pf.append(f"overflow {m['overflowPx']}px")
                    if not m["h1Visible"]:
                        agg["h1_not_visible"] += 1; pf.append("h1 not visible")
                    if agg["min_body_font_px"] is None or m["bodyFont"] < agg["min_body_font_px"]:
                        agg["min_body_font_px"] = m["bodyFont"]
                    agg["pages_detail"][path] = {
                        "http": status, "imgs": m["imgCount"], "og_title": og["title"], "og_type": og["type"],
                        "og_image": og["image"], "og_url": og["url"],
                    }
                    if pf:
                        failures.append(f"[{vp['name']}] {path}: " + "; ".join(pf))
                report["per_viewport"][vp["name"]] = agg
                ctx.close()

            # ── 404 페이지 검사 (없는 경로 2개 × 2뷰포트) ──
            for vp in VIEWPORTS:
                ctx = browser.new_context(viewport={"width": vp["width"], "height": vp["height"]}, device_scale_factor=1)
                page = ctx.new_page()
                nf_result = {}
                console_errors.clear(); page_errors.clear(); bad_responses.clear(); failed_requests.clear()
                nf_console: list[tuple[str, str]] = []
                page.on("console", lambda m, b=nf_console: b.append((m.text, (m.location or {}).get("url", ""))) if m.type == "error" else None)
                page.on("pageerror", lambda e, b=page_errors: b.append(str(e)))
                page.on("response", lambda r, b=bad_responses: b.append(f"{r.status} {r.url}") if r.status >= 400 else None)
                page.on("requestfailed", lambda r, b=failed_requests: b.append(f"{r.url} {r.failure}"))
                for nf_path in ("/no-such-page-check/", "/no-such-page-check/deep/path/"):
                    nf_console.clear(); page_errors.clear(); bad_responses.clear(); failed_requests.clear()
                    resp = page.goto(base + nf_path, wait_until="load", timeout=20000)
                    status = resp.status if resp else None
                    page.wait_for_timeout(50)
                    m = page.evaluate(NOT_FOUND_JS)
                    # 브라우저는 404 문서 자체에 대해 "Failed to load resource ... 404" 콘솔 안내를 남긴다.
                    # 이것은 JS 오류가 아니라 문서 HTTP 404 의 정상 안내이므로 따로 분리한다.
                    doc_404_notice = [t for t, u in nf_console if "status of 404" in t and (u.endswith(nf_path) or u == base + nf_path)]
                    other_console = [t for t, u in nf_console if not ("status of 404" in t and (u.endswith(nf_path) or u == base + nf_path))]
                    # 리소스 응답의 404 는 문서 자신(404) 뿐이어야 한다
                    asset_bad = [x for x in bad_responses if not x.startswith("404 " + base + nf_path)]
                    nf = {"http_status": status, "console_errors": len(other_console), "console_404_notice": doc_404_notice,
                          "page_errors": len(page_errors),
                          "asset_errors": asset_bad, "request_failed": failed_requests, **m}
                    nf_result[nf_path] = nf
                    pf = []
                    if status != 404: pf.append(f"http {status} != 404")
                    if m["h1"] != "페이지를 찾을 수 없습니다": pf.append(f"h1={m['h1']!r}")
                    if m["robots"] != "noindex,nofollow": pf.append(f"robots={m['robots']!r}")
                    btns = {b["text"]: b for b in m["buttons"]}
                    if set(btns) != {"홈으로 가기", "구장 찾기"}: pf.append(f"buttons={list(btns)}")
                    else:
                        if btns["홈으로 가기"]["href"] != "/": pf.append("홈으로 가기 href")
                        if btns["구장 찾기"]["href"] != "/region/": pf.append("구장 찾기 href")
                        if btns["홈으로 가기"]["height"] < 48: pf.append(f"홈 버튼 높이 {btns['홈으로 가기']['height']}")
                        if btns["구장 찾기"]["height"] < 48: pf.append(f"구장 찾기 버튼 높이 {btns['구장 찾기']['height']}")
                    if not m["headerBrand"] or not m["footer"]: pf.append("header/footer missing")
                    if not m["cssLoaded"]: pf.append("css not loaded")
                    if m["ogImage"] != OG_URL: pf.append(f"og:image={m['ogImage']}")
                    if m["brokenImgs"]: pf.append(f"broken imgs {m['brokenImgs']}")
                    if m["missingAlt"]: pf.append(f"missing alt {m['missingAlt']}")
                    if m["overflowPx"] > 0: pf.append(f"overflow {m['overflowPx']}px")
                    if m["forbidden"]: pf.append("forbidden word")
                    if other_console: pf.append(f"console: {other_console[:2]}")
                    if page_errors: pf.append(f"pageerror: {page_errors[:2]}")
                    if asset_bad: pf.append(f"asset errors: {asset_bad[:3]}")
                    if failed_requests: pf.append(f"reqfailed: {failed_requests[:2]}")
                    if pf:
                        failures.append(f"[{vp['name']}] 404 {nf_path}: " + "; ".join(pf))
                report["not_found_page"][vp["name"]] = nf_result
                ctx.close()
            browser.close()

            # ── og-default.png 로컬 서빙 확인 ──
            import urllib.request
            with urllib.request.urlopen(base + "/assets/og-default.png", timeout=10) as r:
                data = r.read()
                from PIL import Image
                import io
                im = Image.open(io.BytesIO(data))
                report["og_image"] = {"status": r.status, "content_type": r.headers.get("Content-Type"),
                                      "bytes": len(data), "size": list(im.size)}
                if r.status != 200 or im.size != (1200, 630):
                    failures.append(f"og-default.png local: {r.status} {im.size}")

        # 404.html 이 sitemap 에 없는지
        if any("404.html" in loc for loc in locs):
            failures.append("404.html is in sitemap.xml")
            report["page_404_in_sitemap"] = True
        else:
            report["page_404_in_sitemap"] = False

        report["failures"] = failures
        report["passed"] = len(failures) == 0
        OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        print("=== PG-H4-ADDON local QA ===")
        for name, a in report["per_viewport"].items():
            print(f"[{name}] pages={a['pages']} console_err={a['console_errors']} page_err={a['page_errors']} "
                  f"http>=400={a['http_ge_400']} reqfail={a['request_failed']} broken_img={a['broken_images']} "
                  f"missing_alt={a['missing_alt']} imgs={a['img_total']} mixed={a['mixed_content_http_resources']} "
                  f"http_links={a['http_anchor_total']} og_missing={a['og_missing']} og_mismatch={a['og_mismatch']} "
                  f"robots_bad={a['robots_violations']} forbidden={a['forbidden_hits']} overflow_pages={a['overflow_pages']} "
                  f"max_overflow={a['max_overflow_px']}px min_body_font={a['min_body_font_px']}px")
        for name, nfs in report["not_found_page"].items():
            for path, nf in nfs.items():
                print(f"[{name}] {path}: http={nf['http_status']} h1={nf['h1']!r} robots={nf['robots']} "
                      f"buttons={[(b['text'], b['href'], b['height']) for b in nf['buttons']]} console_err={nf['console_errors']} "
                      f"doc404_notice={len(nf['console_404_notice'])}")
        print("og-default.png:", report["og_image"])
        print(f"FAILURES: {len(failures)}")
        for f in failures[:20]:
            print("  -", f)
        return 0 if not failures else 1
    finally:
        httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    sys.exit(main())
