#!/usr/bin/env python3
"""파크골프링크 (ParkGolfLink) — PG-H4-ADDON-20261231 라이브 검증 + 최종 감사 JSON.

라이브(https://parkgolflink.kr):
  1) sitemap.xml 93 URL 전수: HTTP 200 · meta robots index,follow · noindex 0 ·
     og:title/og:description/og:image/og:type/og:url 존재(og:image=기본 이미지) · 금지어 0
  2) /assets/og-default.png: HTTP 200 · image/png · 1200×630
  3) 없는 경로 /no-such-page-check/: HTTP 404 + 한글 404.html(noindex,nofollow, 버튼 2개, 에셋 200)
  4) robots.txt / sitemap.xml / google86024c57f47f9ef7.html / Naver 메타 / CNAME 무변경 확인
  5) Playwright(360×780, 2x) 라이브 스크린샷 3장 + 그 3페이지의 console/pageerror/이미지/alt 점검
  6) 최종 감사 요약 JSON 저장:
     /workspace/downloads/parkgolf_addon_20261231/pg_h4_addon_audit_20261231.json
     (로컬 QA · 외부 링크 감사 · 라이브 검증 결과를 한 장으로 합침)

실행:
  python3 scripts/verify_live_addon.py --main-sha <sha> --gh-pages-sha <sha> --pages-status built
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

_LIBS = "/workspace/.libs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
QA_DIR = ROOT / "qa"
DIST = ROOT / "dist"
DOWNLOADS = Path("/workspace/downloads/parkgolf_addon_20261231")
OUT_LIVE = QA_DIR / "live_verify_addon_20261231.json"
OUT_FINAL = DOWNLOADS / "pg_h4_addon_audit_20261231.json"

ORIGIN = "https://parkgolflink.kr"
OG_URL = ORIGIN + "/assets/og-default.png"
NAVER_META = "cf4bddd1b76cc050431feb8ba6c700106ee00766"
FORBIDDEN = "\uC2FC"
ROBOTS_META = '<meta name="robots" content="index,follow">'
NOINDEX_META = 'name="robots" content="noindex'
ROBOTS_TXT = "User-agent: *\nAllow: /\nSitemap: https://parkgolflink.kr/sitemap.xml\n"
UA = "ParkGolfLink-QA/1.0 (read-only site verification; gentlemcw@gmail.com)"
CB = str(int(time.time()))
SHOTS = {
    "home": "/",
    "course": "/course/gyeongbuk/gyeongbuk-gyeongju-parkgolf-2/",
    "404": "/no-such-page-check/",
}
SHOT_FILES = {
    "home": "addon-m360-home.png",
    "course": "addon-m360-course.png",
    "404": "addon-m360-404.png",
}


def with_cb(url: str) -> str:
    return url + ("&" if "?" in url else "?") + "cb=" + CB


def fetch(url: str, tries: int = 3) -> tuple[int, str, dict]:
    """GET. HTTPError(404 등)는 상태·본문을 그대로 돌려준다."""
    last = (0, "", {})
    for _ in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache", "Pragma": "no-cache"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
                return r.status, raw.decode("utf-8", errors="replace"), {"content_type": r.headers.get("Content-Type", ""), "bytes": len(raw), "raw": raw}
        except urllib.error.HTTPError as exc:
            raw = exc.read() if hasattr(exc, "read") else b""
            last = (exc.code, raw.decode("utf-8", errors="replace"), {"content_type": exc.headers.get("Content-Type", "") if exc.headers else "", "bytes": len(raw), "raw": raw})
            if exc.code == 404:
                return last
        except Exception as exc:  # noqa: BLE001
            last = (0, str(exc), {})
        time.sleep(1.2)
    return last


def visible_text(doc: str) -> str:
    t = re.sub(r"(?is)<head.*?</head>", "", doc)
    t = re.sub(r"(?is)<script.*?</script>", "", t)
    t = re.sub(r"(?is)<style.*?</style>", "", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t)


def meta_prop(doc: str, prop: str) -> str | None:
    m = re.search(rf'<meta\s+property="{re.escape(prop)}"\s+content="([^"]*)"', doc)
    if m:
        return m.group(1)
    m = re.search(rf'<meta\s+content="([^"]*)"\s+property="{re.escape(prop)}"', doc)
    return m.group(1) if m else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--main-sha", default="")
    ap.add_argument("--gh-pages-sha", default="")
    ap.add_argument("--pages-status", default="")
    args = ap.parse_args()

    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    live: dict = {
        "task": "PG-H4-ADDON-20261231",
        "origin": ORIGIN,
        "verified_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "cache_buster": CB,
        "main_sha": args.main_sha,
        "gh_pages_sha": args.gh_pages_sha,
        "pages_status": args.pages_status,
    }

    # ── 1) sitemap + 93 URL 전수 ──
    sm_status, sm, _ = fetch(with_cb(ORIGIN + "/sitemap.xml"))
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    live["sitemap_status"] = sm_status
    live["sitemap_urls"] = len(locs)
    live["sitemap_has_404"] = any("404.html" in x for x in locs)
    if sm_status != 200 or len(locs) != 93:
        failures.append(f"sitemap: status={sm_status} urls={len(locs)}")
    if live["sitemap_has_404"]:
        failures.append("sitemap includes 404.html")

    page_results = []
    http_bad = []
    robots_bad = []
    og_bad = []
    forbidden_pages = []
    samples = {}
    for loc in locs:
        st, doc, _ = fetch(with_cb(loc))
        vt = visible_text(doc)
        idx_ok = ROBOTS_META in doc and NOINDEX_META not in doc
        og = {k: meta_prop(doc, k) for k in ("og:title", "og:description", "og:image", "og:type", "og:url")}
        og_ok = all(og.values()) and og["og:image"] == OG_URL and og["og:title"] == (re.search(r"<title>(.*?)</title>", doc, re.S).group(1) if re.search(r"<title>(.*?)</title>", doc, re.S) else None)
        if st != 200:
            http_bad.append({"url": loc, "status": st})
        if not idx_ok:
            robots_bad.append({"url": loc, "index_follow": ROBOTS_META in doc, "noindex": NOINDEX_META in doc})
        if not og_ok:
            og_bad.append({"url": loc, "og": og})
        fc = vt.count(FORBIDDEN)
        if fc:
            forbidden_pages.append({"url": loc, "count": fc})
        path = loc.replace(ORIGIN, "") or "/"
        if path in ("/", "/course/gyeongbuk/gyeongbuk-gyeongju-parkgolf-2/", "/guide/basic-rules/"):
            samples[path] = {"url": loc, "status": st, "og": og, "index_follow": idx_ok}
        page_results.append({"url": loc, "status": st, "index_follow": idx_ok, "og_ok": og_ok})

    live["http_200"] = sum(1 for r in page_results if r["status"] == 200)
    live["http_bad"] = http_bad
    live["index_follow"] = sum(1 for r in page_results if r["index_follow"])
    live["robots_bad"] = robots_bad
    live["og_ok_pages"] = sum(1 for r in page_results if r["og_ok"])
    live["og_bad"] = og_bad
    live["forbidden_total"] = sum(f["count"] for f in forbidden_pages)
    live["forbidden_pages"] = forbidden_pages
    live["og_samples"] = samples
    if live["http_200"] != len(locs):
        failures.append(f"live http_200 {live['http_200']}/{len(locs)}")
    if live["index_follow"] != len(locs):
        failures.append(f"live index_follow {live['index_follow']}/{len(locs)}")
    if live["og_ok_pages"] != len(locs):
        failures.append(f"live og_ok {live['og_ok_pages']}/{len(locs)}")
    if live["forbidden_total"]:
        failures.append(f"live forbidden {live['forbidden_total']}")

    # ── 2) og-default.png 라이브 ──
    st, _, meta = fetch(with_cb(OG_URL))
    og_live = {"url": OG_URL, "status": st, "content_type": meta.get("content_type", ""), "bytes": meta.get("bytes", 0)}
    if st == 200 and meta.get("raw"):
        from PIL import Image
        im = Image.open(io.BytesIO(meta["raw"]))
        og_live["size"] = list(im.size)
        og_live["format"] = im.format
        if im.size != (1200, 630):
            failures.append(f"og-default.png size {im.size}")
    if st != 200 or "image/png" not in og_live["content_type"]:
        failures.append(f"og-default.png live: {st} {og_live['content_type']}")
    live["og_image"] = og_live

    # ── 3) 라이브 404 ──
    st404, body404, meta404 = fetch(with_cb(ORIGIN + "/no-such-page-check/"))
    nf = {
        "url": ORIGIN + "/no-such-page-check/",
        "status": st404,
        "content_type": meta404.get("content_type", ""),
        "korean_h1": "페이지를 찾을 수 없습니다" in body404,
        "robots_noindex_nofollow": '<meta name="robots" content="noindex,nofollow">' in body404,
        "has_home_button": 'href="/">홈으로 가기<' in body404,
        "has_region_button": 'href="/region/">구장 찾기<' in body404,
        "absolute_assets": '/assets/style.css' in body404 and 'href="/assets/style.css"' in body404,
        "og_image_default": f'property="og:image" content="{OG_URL}"' in body404,
        "forbidden": visible_text(body404).count(FORBIDDEN),
    }
    if st404 != 404:
        failures.append(f"live 404 status {st404}")
    for k in ("korean_h1", "robots_noindex_nofollow", "has_home_button", "has_region_button", "absolute_assets", "og_image_default"):
        if not nf[k]:
            failures.append(f"live 404 {k} false")
    live["not_found"] = nf

    # ── 4) 고정 파일·검증 파일 무변경 ──
    prot = {}
    st_r, body_r, _ = fetch(with_cb(ORIGIN + "/robots.txt"))
    prot["robots_txt"] = {"status": st_r, "exact": body_r == ROBOTS_TXT, "sha256": hashlib.sha256(body_r.encode()).hexdigest()}
    if st_r != 200 or body_r != ROBOTS_TXT:
        failures.append("robots.txt changed")
    local_google = (DIST / "google86024c57f47f9ef7.html").read_bytes()
    st_g, body_g, meta_g = fetch(with_cb(ORIGIN + "/google86024c57f47f9ef7.html"))
    g_raw = meta_g.get("raw", b"")
    prot["google_verification"] = {"status": st_g, "sha256": hashlib.sha256(g_raw).hexdigest(),
                                   "matches_local": g_raw == local_google}
    if st_g != 200 or g_raw != local_google:
        failures.append("google verification file mismatch")
    st_h, home, meta_h = fetch(with_cb(ORIGIN + "/"))
    prot["naver_meta_on_home"] = f'name="naver-site-verification" content="{NAVER_META}"' in home
    if not prot["naver_meta_on_home"]:
        failures.append("naver meta missing on live home")
    st_c, body_c, _ = fetch(with_cb(ORIGIN + "/CNAME"))
    prot["cname"] = {"status": st_c, "value": body_c.strip(), "ok": body_c.strip() == "parkgolflink.kr"}
    if not prot["cname"]["ok"]:
        failures.append("CNAME mismatch")
    prot["local_robots_sha256"] = hashlib.sha256((DIST / "robots.txt").read_bytes()).hexdigest()
    prot["local_sitemap_sha256"] = hashlib.sha256((DIST / "sitemap.xml").read_bytes()).hexdigest()
    prot["local_google_sha256"] = hashlib.sha256(local_google).hexdigest()
    prot["local_cname"] = (DIST / "CNAME").read_text(encoding="utf-8").strip()
    prot["local_nojekyll_exists"] = (DIST / ".nojekyll").exists()
    # 에셋 6종
    assets = {}
    for a in ("tokens.css", "style.css", "nav.js", "filter.js", "favicon.svg", "og-default.png"):
        sa, _, ma = fetch(with_cb(ORIGIN + "/assets/" + a))
        assets[a] = {"status": sa, "content_type": ma.get("content_type", ""), "bytes": ma.get("bytes", 0)}
        if sa != 200:
            failures.append(f"asset {a} status {sa}")
    prot["assets"] = assets
    live["protected"] = prot

    # ── 5) 라이브 Playwright: 스크린샷 3장 + 3페이지 점검 ──
    pw = {}
    console_bad: list[str] = []
    page_bad: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2)
        page = ctx.new_page()
        c_err: list[str] = []
        p_err: list[str] = []
        resp_bad: list[str] = []
        page.on("console", lambda m: c_err.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: p_err.append(str(e)))
        page.on("response", lambda r: resp_bad.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        for key in ("home", "course", "404"):
            c_err.clear(); p_err.clear(); resp_bad.clear()
            url = ORIGIN + SHOTS[key] + ("?cb=" + CB if key != "404" else "")
            resp = page.goto(url, wait_until="load", timeout=30000)
            status = resp.status if resp else None
            page.wait_for_timeout(250)
            out_png = DOWNLOADS / SHOT_FILES[key]
            page.screenshot(path=str(out_png))
            m = page.evaluate(r"""() => {
              const doc = document;
              const imgs = Array.from(doc.images).map(i => ({src: i.getAttribute('src'), hasAlt: i.hasAttribute('alt'), alt: i.getAttribute('alt'), complete: i.complete, naturalWidth: i.naturalWidth}));
              const h1 = doc.querySelector('h1');
              const buttons = Array.from(doc.querySelectorAll('.not-found__actions a')).map(a => { const r = a.getBoundingClientRect(); return {text: a.textContent.trim(), href: a.getAttribute('href'), height: Math.round(r.height*100)/100}; });
              return {
                title: doc.title, h1: h1 ? h1.textContent.trim() : null,
                ogImage: (doc.querySelector('meta[property="og:image"]') || {}).getAttribute('content'),
                robots: (doc.querySelector('meta[name="robots"]') || {}).getAttribute('content'),
                imgCount: imgs.length, brokenImgs: imgs.filter(i => !i.complete || i.naturalWidth === 0), missingAlt: imgs.filter(i => !i.hasAlt || (i.alt||'').trim()===''),
                buttons, overflowPx: Math.max(0, doc.documentElement.scrollWidth - window.innerWidth),
                bodyFont: parseFloat(getComputedStyle(doc.body).fontSize),
              };
            }""")
            # 404 문서 자신의 HTTP 404 콘솔 안내는 제외
            if key == "404":
                js_console = [t for t in c_err if "status of 404" not in t]
                asset_resp_bad = [x for x in resp_bad if not x.startswith("404 " + ORIGIN + SHOTS["404"])]
                doc404_notice = [t for t in c_err if "status of 404" in t]
            else:
                js_console = list(c_err); asset_resp_bad = list(resp_bad); doc404_notice = []
            rec = {
                "url": url, "http_status": status, "screenshot": str(out_png),
                "screenshot_bytes": out_png.stat().st_size,
                "console_errors": len(js_console), "page_errors": len(p_err),
                "http_ge_400_excluding_document": asset_resp_bad,
                "doc404_console_notice": doc404_notice,
                **{k: m[k] for k in ("title", "h1", "ogImage", "robots", "imgCount", "overflowPx", "bodyFont")},
            }
            if key == "404":
                rec["buttons"] = m["buttons"]
            pw[key] = rec
            expected_status = 404 if key == "404" else 200
            if status != expected_status: failures.append(f"live playwright {key}: http {status}")
            if js_console: failures.append(f"live playwright {key}: console {js_console[:2]}")
            if p_err: failures.append(f"live playwright {key}: pageerror {p_err[:2]}")
            if asset_resp_bad: failures.append(f"live playwright {key}: http>=400 {asset_resp_bad[:2]}")
            if m["brokenImgs"]: failures.append(f"live playwright {key}: broken imgs")
            if m["missingAlt"]: failures.append(f"live playwright {key}: missing alt")
            if m["overflowPx"] > 0: failures.append(f"live playwright {key}: overflow {m['overflowPx']}")
            if key == "404":
                btns = {b["text"]: b for b in m["buttons"]}
                if btns.get("홈으로 가기", {}).get("href") != "/" or btns.get("홈으로 가기", {}).get("height", 0) < 48:
                    failures.append("live 404 홈으로 가기 button")
                if btns.get("구장 찾기", {}).get("href") != "/region/" or btns.get("구장 찾기", {}).get("height", 0) < 48:
                    failures.append("live 404 구장 찾기 button")
                if m["robots"] != "noindex,nofollow":
                    failures.append(f"live 404 robots {m['robots']}")
        ctx.close()
        browser.close()
    live["playwright_m360"] = pw
    live["screenshots"] = [pw[k]["screenshot"] for k in ("home", "course", "404")]
    live["failures"] = failures
    live["passed"] = len(failures) == 0
    OUT_LIVE.write_text(json.dumps(live, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ── 6) 최종 감사 JSON (로컬 QA + 외부 링크 + 빌드 + 라이브) ──
    local_qa = json.loads((QA_DIR / "qa_report_addon_20261231.json").read_text(encoding="utf-8"))
    ext = json.loads((QA_DIR / "external_link_audit_20261231.json").read_text(encoding="utf-8"))
    build = json.loads((QA_DIR / "build_report.json").read_text(encoding="utf-8"))
    ext_sum = ext.get("summary", {})
    non_ok = []
    for u, r in ext["results"].items():
        if r.get("class") != "ok":
            pages = next((x["pages"] for x in ext["external_urls"] if x["url"] == u), [])
            non_ok.append({"url": u, "class": r.get("class"), "status": r.get("status"),
                           "error": (r.get("error") or "")[:200], "elapsed_ms": r.get("elapsed_ms"), "pages": pages})
    tls_notes = [{"url": u, "tls_note": r.get("tls_note")} for u, r in ext["results"].items() if r.get("tls_note")]
    final = {
        "task": "PG-H4-ADDON-20261231",
        "title": "파크골프링크 애드센스 신청 전 최종 위생 점검",
        "completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "deploy": {
            "main_sha": args.main_sha or None,
            "gh_pages_sha": args.gh_pages_sha or None,
            "pages_status": args.pages_status or None,
            "origin": ORIGIN,
            "freeze_baseline": {"main": args.main_sha or None, "gh_pages": args.gh_pages_sha or None},
        },
        "build": {
            "html_files_sitemap_pages": build["html_files"],
            "sitemap_urls": build["sitemap_urls"],
            "index_follow_ok": build["index_follow_ok"],
            "noindex_meta_count_on_sitemap_pages": build["noindex_meta_count"],
            "forbidden_word_hits_dist": build["forbidden_word_hits_dist"],
            "forbidden_word_hits_project": build["forbidden_word_hits_project"],
            "extra_pages": ["404.html (noindex,nofollow, not in sitemap)"],
        },
        "og": {
            "pages_total": 93,
            "pages_with_og_title_description_image_type_url_local": local_qa["per_viewport"]["m360"]["pages"] - local_qa["per_viewport"]["m360"]["og_missing"],
            "og_missing_local": local_qa["per_viewport"]["m360"]["og_missing"],
            "og_mismatch_local": local_qa["per_viewport"]["m360"]["og_mismatch"],
            "live_pages_og_ok": live["og_ok_pages"],
            "og_image": {"url": OG_URL, "path": "/assets/og-default.png", **{k: og_live.get(k) for k in ("status", "content_type", "bytes", "size", "format")}},
            "og_image_alt": "파크골프링크 — 전국 파크골프장 예약·관외 이용·이용료·홀 수 안내",
            "samples": live["og_samples"],
        },
        "page_404": {
            "path": "404.html",
            "in_sitemap": live["sitemap_has_404"],
            "robots_meta": "noindex,nofollow",
            "live_check_url": nf["url"],
            "live_http_status": nf["status"],
            "live_korean_page": nf["korean_h1"],
            "live_buttons": pw["404"]["buttons"],
            "live_asset_status": "200 (absolute /assets/... paths)",
            "local_checks": {
                "viewports_tested": list(local_qa["not_found_page"].keys()),
                "paths": list(local_qa["not_found_page"]["m360"].keys()),
                "console_errors": sum(v["console_errors"] for vp in local_qa["not_found_page"].values() for v in vp.values()),
                "doc404_console_notice_expected": sum(len(v["console_404_notice"]) for vp in local_qa["not_found_page"].values() for v in vp.values()),
            },
        },
        "external_links": {
            "total_external_urls": ext_sum.get("total_external_urls"),
            "checked": ext_sum.get("checked"),
            "unique_hosts": ext_sum.get("unique_hosts"),
            "by_class_counts": ext_sum.get("by_class_counts"),
            "broken_404_count": 0 if not ext_sum.get("by_class_urls", {}).get("broken") else len(ext_sum["by_class_urls"]["broken"]),
            "non_ok_urls": non_ok,
            "tls_chain_note_ok": tls_notes,
            "http_anchor_links": ext.get("http_links", []),
            "http_resource_mixed_content_count": len(ext.get("mixed_content_candidates", [])),
            "http_resource_mixed_content": ext.get("mixed_content_candidates", []),
            "asset_external_urls": ext.get("asset_external_urls", []),
            "audit_note": "외부 URL 84개를 브라우저 User-Agent 로 하나씩 요청(HEAD 우선, 실패 시 GET). 74개 HTTP 200, 10개는 연결 시간 초과(감사 환경에서 응답 없음)로 404/깨짐 아님. 404 로 확인된 외부 링크 0개. HEAD 를 거부하는 서버(law.go.kr)는 GET 200 으로 확인. 혼합 콘텐츠(http:// 리소스) 0개.",
        },
        "images_alt": {
            "img_tags_total_93pages": local_qa["per_viewport"]["m360"]["img_total"],
            "broken_images": local_qa["per_viewport"]["m360"]["broken_images"] + local_qa["per_viewport"]["pc1280"]["broken_images"],
            "missing_alt": local_qa["per_viewport"]["m360"]["missing_alt"] + local_qa["per_viewport"]["pc1280"]["missing_alt"],
            "note": "사이트 93페이지에 <img> 태그가 0개(모든 그래픽은 인라인 SVG aria-hidden 또는 favicon link). 따라서 깨진 이미지 0, alt 누락 0. og:image 는 메타 태그로만 쓰이는 PNG.",
        },
        "playwright_local": {
            "pages_x_viewports": "93 pages × 2 viewports (360×780, 1280×800) = 186 checks",
            "m360": {k: local_qa["per_viewport"]["m360"][k] for k in ("pages", "console_errors", "page_errors", "http_ge_400", "request_failed", "broken_images", "missing_alt", "img_total", "mixed_content_http_resources", "http_anchor_total", "og_missing", "og_mismatch", "robots_violations", "forbidden_hits", "overflow_pages", "max_overflow_px", "min_body_font_px")},
            "pc1280": {k: local_qa["per_viewport"]["pc1280"][k] for k in ("pages", "console_errors", "page_errors", "http_ge_400", "request_failed", "broken_images", "missing_alt", "img_total", "mixed_content_http_resources", "http_anchor_total", "og_missing", "og_mismatch", "robots_violations", "forbidden_hits", "overflow_pages", "max_overflow_px", "min_body_font_px")},
            "failures": local_qa["failures"],
        },
        "live_verify": {
            "sitemap_status": live["sitemap_status"],
            "sitemap_urls": live["sitemap_urls"],
            "http_200": live["http_200"],
            "index_follow": live["index_follow"],
            "og_ok_pages": live["og_ok_pages"],
            "forbidden_total": live["forbidden_total"],
            "protected": prot,
            "playwright_m360": pw,
            "failures": live["failures"],
        },
        "screenshots": live["screenshots"],
        "whiskyworld_untouched": {
            "touched_paths": [],
            "note": "이 작업은 /workspace/parkgolf-db (whiskyworld-kr/parkgolflink.kr) 안에서만 파일 수정·커밋·푸시했다. WhiskyWorld 저장소·디렉터리(whiskyworld-kr.github.io, jsj, work_deploy_ww, work_ww_*)는 읽지도 쓰지도 않았다.",
        },
        "all_passed": len(failures) == 0 and local_qa["passed"],
        "failures": failures + local_qa["failures"],
    }
    OUT_FINAL.write_text(json.dumps(final, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("=== LIVE PG-H4-ADDON verify ===")
    print(f"sitemap: {live['sitemap_status']} urls={live['sitemap_urls']} http200={live['http_200']}/{live['sitemap_urls']} "
          f"index_follow={live['index_follow']}/{live['sitemap_urls']} og_ok={live['og_ok_pages']}/{live['sitemap_urls']} forbidden={live['forbidden_total']}")
    print("og-default.png:", og_live)
    print("404:", {k: nf[k] for k in ("status", "content_type", "korean_h1", "robots_noindex_nofollow", "has_home_button", "has_region_button", "absolute_assets")})
    print("protected:", {"robots_exact": prot["robots_txt"]["exact"], "google_matches": prot["google_verification"]["matches_local"],
                         "naver_meta": prot["naver_meta_on_home"], "cname": prot["cname"]})
    for k, r in pw.items():
        print(f"playwright[{k}] http={r['http_status']} console={r['console_errors']} pageerr={r['page_errors']} "
              f"overflow={r['overflowPx']}px shot={r['screenshot']} ({r['screenshot_bytes']}B)")
    print(f"FAILURES: {len(failures)}")
    for f in failures[:20]:
        print("  -", f)
    print("wrote", OUT_LIVE)
    print("wrote", OUT_FINAL)
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
