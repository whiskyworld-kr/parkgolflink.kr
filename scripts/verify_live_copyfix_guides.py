#!/usr/bin/env python3
"""파크골프링크 (ParkGolfLink) — PG-AI-COPYFIX-20270101 가이드 제목·본문 자연화 라이브 검증.

1) sitemap.xml 93 URL 전수(?cb= 캐시 버스터): HTTP 200 93/93 · index,follow 93/93 · noindex 0
   · 금지어(1음절, U+C2FC) 0 · '미확인' 0 · '확인 필요'는 '전화 확인 필요'만 · '검증 완료' 0
   · 보이는 글자 '/contact.html' 0 · '읽는 시간 약 3분' 0 · '한눈에 보기' 0 · '표로 보기' 0
   · 옛 제목 패턴(총정리·한눈에 정리·쉽게 이해하기·초보 필수·선택 기준과 주의사항) 0
2) 가이드 목록(/guide/) + 가이드 15편 직접 확인: 새 제목이 title·og:title·h1·브레드크럼에 일관 반영,
   '매너 5가지'·매너 표 5행, 공식 출처 6/3/2 보존, 1개 FAQ 가이드는 제목이 질문, 문의하기 링크,
   도입문·요약 중복(한눈에 보기) 없음, '읽는 시간' 없음
3) 라이브 Playwright 360×780(2x) 캡처 3장
   /workspace/downloads/parkgolf_copyfix_guides_20270101/guides-m360-list.png
   /workspace/downloads/parkgolf_copyfix_guides_20270101/guides-m360-what-is.png
   /workspace/downloads/parkgolf_copyfix_guides_20270101/guides-m360-etiquette.png
결과: qa/live_verify_copyfix_guides_20270101.json

실행: python3 scripts/verify_live_copyfix_guides.py [--main-sha <sha>] [--gh-pages-sha <sha>]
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
SHOTS = Path("/workspace/downloads/parkgolf_copyfix_guides_20270101")
ORIGIN = "https://parkgolflink.kr"
UA = "ParkGolfLink-QA/1.0 (read-only site verification; gentlemcw@gmail.com)"
FORBIDDEN = "\uc2fc"
TOKENS = ["UNKNOWN", "UNVERIFIED", "NEED_REVIEW", "VERIFIED_CANDIDATE", "null"]
PHONE_CHECK = "전화 확인 필요"
CB = str(int(time.time()))

GUIDES = json.loads((ROOT / "data" / "guides.json").read_text(encoding="utf-8"))["guides"]
OLD_PATTERNS = ["총정리", "한눈에 정리", "쉽게 이해하기", "(초보 필수)", "선택 기준과 주의사항"]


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


def meta_content(doc: str, prop: str) -> str:
    m = re.search(r'<meta\s+(?:property|name)="%s"\s+content="([^"]*)"' % re.escape(prop), doc)
    return html.unescape(m.group(1)) if m else ""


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
    tot = {
        "mihwakin": 0, "check_need_excl": 0, "phone_check": 0, "forbidden": 0, "verified_done": 0,
        "contact_raw_text": 0, "read_minutes": 0, "summary_box": 0, "table_generic": 0,
        "old_patterns": 0, "tokens": 0,
    }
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
            "contact_raw_text": vt.count("/contact.html"),
            "read_minutes": vt.count("읽는 시간 약 3분") + vt.count("읽는 시간"),
            "summary_box": vt.count("한눈에 보기"),
            "table_generic": vt.count("표로 보기"),
            "old_patterns": sum(vt.count(p) for p in OLD_PATTERNS),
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

    # 가이드 15편 직접 확인 — 새 제목 일관 반영 + 본문/템플릿
    guide_checks: dict = {}
    for g in GUIDES:
        path = f"/guide/{g['slug']}/"
        st, doc = fetch(ORIGIN + path + f"?cb={CB}")
        vt = visible_text(doc)
        title = g["title"]
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", doc, re.S)
        h1_text = html.unescape(re.sub(r"<[^>]+>", "", h1.group(1))).strip() if h1 else ""
        crumb = re.search(r'<li><span aria-current="page">(.*?)</span></li>', doc, re.S)
        crumb_text = html.unescape(crumb.group(1)) if crumb else ""
        rec = {
            "path": path,
            "status": st,
            "title": title,
            "title_tag": html.unescape(re.search(r"<title>(.*?)</title>", doc, re.S).group(1)) if "<title>" in doc else "",
            "h1": h1_text,
            "crumb": crumb_text,
        }
        rec["title_tag_match"] = rec["title_tag"] == f"{title} — 파크골프 가이드 | 파크골프링크"
        rec["og_title_match"] = meta_content(doc, "og:title") == f"{title} — 파크골프 가이드 | 파크골프링크"
        rec["h1_match"] = h1_text == title
        rec["crumb_match"] = crumb_text == title
        rec["old_title_hits"] = sum(vt.count(p) for p in OLD_PATTERNS)
        rec["read_minutes"] = vt.count("읽는 시간")
        rec["summary_box"] = vt.count("한눈에 보기")
        rec["table_generic"] = vt.count("표로 보기")
        rec["contact_raw_text"] = vt.count("/contact.html")
        rec["source_links"] = doc.count('class="source-link"')
        rec["lead_eq_first_section"] = False
        # 도입문과 첫 본문 문단이 같은 문장으로 복사되지 않았는지
        lead = re.search(r'<p class="lead">(.*?)</p>', doc, re.S)
        lead_text = html.unescape(lead.group(1)) if lead else ""
        ps = re.findall(r'<section class="guide-sec"[^>]*>\s*<h2>.*?</h2>\s*<p>(.*?)</p>', doc, re.S)
        rec["lead_dup_body"] = any(html.unescape(p) == lead_text for p in ps)
        rec["faq_heading"] = ""
        faq_sec = re.search(r'<section class="guide-sec" id="faq">\s*<h2>(.*?)</h2>', doc, re.S)
        if faq_sec:
            rec["faq_heading"] = html.unescape(faq_sec.group(1))
        rec["faq_single_heading_is_question"] = (len(g["faq"]) != 1) or (rec["faq_heading"] == g["faq"][0]["q"])
        rec["multi_faq_heading"] = (len(g["faq"]) == 1) or (rec["faq_heading"] == "자주 묻는 질문")
        rec["new_table_title"] = (g.get("table_title", "") in vt) if g.get("table") else True
        rec["forbidden"] = doc.count(FORBIDDEN)
        rec["mihwakin"] = vt.count("미확인")
        rec["check_need_excl_phone"] = vt.count("확인 필요") - vt.count(PHONE_CHECK)
        rec["verified_done"] = vt.count("검증 완료")
        rec["tokens"] = sum(vt.count(t) for t in TOKENS)
        guide_checks[g["slug"]] = rec
    out["guide_checks"] = guide_checks

    # 가이드 목록 · 홈 카드 제목 일관성
    list_checks = {}
    st, doc = fetch(ORIGIN + f"/guide/?cb={CB}")
    vt = visible_text(doc)
    rows = re.findall(r'<a class="guide-row" href="(/guide/([a-z-]+)/)">.*?<span class="guide-row__title">(.*?)</span>', doc, re.S)
    list_checks["status"] = st
    list_checks["row_count"] = len(rows)
    list_checks["rows_match_titles"] = all(html.unescape(t) == next(g["title"] for g in GUIDES if g["slug"] == s) for _, s, t in rows)
    list_checks["old_patterns"] = sum(vt.count(p) for p in OLD_PATTERNS)
    list_checks["summary_box"] = vt.count("한눈에 보기")
    list_checks["notice_internal_memo"] = ("규정 세부 조항" in vt) or ("원문 직접 대조" in vt)
    h1i = re.search(r"<h1[^>]*>(.*?)</h1>", doc, re.S)
    list_checks["h1"] = html.unescape(h1i.group(1)) if h1i else ""
    out["guide_list"] = list_checks

    home = {}
    st, doc = fetch(ORIGIN + f"/?cb={CB}")
    vt = visible_text(doc)
    home["status"] = st
    home["home_guide_rows_match"] = all((g["title"] in vt) for g in GUIDES[:6])
    home["old_patterns"] = sum(vt.count(p) for p in OLD_PATTERNS)
    home["read_minutes"] = vt.count("읽는 시간")
    out["home"] = home

    # P0-8 공식 출처 보존
    src = {}
    for slug, expect in (("reservation-methods", 3), ("winter-closure", 6), ("join-club", 2)):
        st, doc = fetch(ORIGIN + f"/guide/{slug}/?cb={CB}")
        src[slug] = {"status": st, "source_links": doc.count('class="source-link"'), "expected_min": expect}
    out["p08_sources"] = src

    # 라이브 Playwright 360×780 (2x) 캡처 3장
    SHOTS.mkdir(parents=True, exist_ok=True)
    shots: dict = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2)

        def snap(path: str, name: str) -> dict:
            page = ctx.new_page()
            errs = {"console": [], "page": [], "http": []}
            page.on("console", lambda m, b=errs["console"]: b.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e, b=errs["page"]: b.append(str(e)))
            page.on("response", lambda r, b=errs["http"]: b.append(f"{r.status} {r.url}") if r.status >= 400 else None)
            resp = page.goto(ORIGIN + path + f"?cb={CB}", wait_until="load", timeout=30000)
            page.wait_for_timeout(350)
            m = page.evaluate(
                """() => {
                  const d = document.documentElement, b = document.body;
                  const h1 = document.querySelector('h1');
                  const r = h1 ? h1.getBoundingClientRect() : null;
                  const vt = b ? b.innerText : '';
                  return {
                    overflowPx: Math.max(0, Math.max(d.scrollWidth, b ? b.scrollWidth : 0) - window.innerWidth),
                    h1Visible: !!(h1 && r && r.width > 0 && r.height > 0),
                    h1: h1 ? h1.innerText : '',
                    mihwakin: (vt.match(/미확인/g) || []).length,
                    check_need: (vt.match(/확인 필요/g) || []).length,
                    phone_check: (vt.match(/전화 확인 필요/g) || []).length,
                    read_minutes: (vt.match(/읽는 시간/g) || []).length,
                    contact_raw: (vt.match(/\\/contact\\.html/g) || []).length,
                    banned: (vt.match(/\\uC2FC/g) || []).length,
                    title: document.title,
                  };
                }"""
            )
            shot_path = SHOTS / f"guides-m360-{name}.png"
            page.screenshot(path=str(shot_path), full_page=False)
            page.close()
            return {
                "path": path,
                "http_status": resp.status if resp else None,
                "screenshot": str(shot_path),
                "size_bytes": shot_path.stat().st_size,
                "console_errors": len(errs["console"]),
                "page_errors": len(errs["page"]),
                "http_errors": len(errs["http"]),
                **m,
                "check_need_excl_phone": m["check_need"] - m["phone_check"],
            }

        shots["list"] = snap("/guide/", "list")
        shots["what_is"] = snap("/guide/what-is-parkgolf/", "what-is")
        shots["etiquette"] = snap("/guide/etiquette-manner/", "etiquette")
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
    for k in ("mihwakin", "check_need_excl", "forbidden", "verified_done", "contact_raw_text", "read_minutes", "summary_box", "table_generic", "old_patterns", "tokens"):
        if tot[k]:
            fails.append(f"{k}={tot[k]}")
    for slug, rec in guide_checks.items():
        bad = []
        if rec["status"] != 200:
            bad.append(f"status {rec['status']}")
        for key in ("title_tag_match", "og_title_match", "h1_match", "crumb_match", "faq_single_heading_is_question", "multi_faq_heading", "new_table_title"):
            if not rec[key]:
                bad.append(key)
        for key in ("old_title_hits", "read_minutes", "summary_box", "table_generic", "contact_raw_text", "forbidden", "mihwakin", "check_need_excl_phone", "verified_done", "tokens"):
            if rec[key]:
                bad.append(f"{key}={rec[key]}")
        if rec["lead_dup_body"]:
            bad.append("lead_dup_body")
        if bad:
            fails.append(f"guide {slug}: {', '.join(bad)}")
    if not (list_checks["status"] == 200 and list_checks["row_count"] == 15 and list_checks["rows_match_titles"] and not list_checks["old_patterns"] and not list_checks["summary_box"] and not list_checks["notice_internal_memo"]):
        fails.append(f"guide_list {list_checks}")
    if not (home["status"] == 200 and home["home_guide_rows_match"] and not home["old_patterns"] and not home["read_minutes"]):
        fails.append(f"home {home}")
    if not (guide_checks["etiquette-manner"]["status"] == 200 and "매너 5가지" in guide_checks["etiquette-manner"]["h1"]):
        fails.append("etiquette title 5가지")
    # 매너 표 5행
    st, et_doc = fetch(ORIGIN + f"/guide/etiquette-manner/?cb={CB}")
    et_tbl = re.search(r'<div class="table-wrap"><table>.*?</table></div>', et_doc, re.S)
    et_rows = (len(re.findall(r"<tr>", et_tbl.group(0))) - 1) if et_tbl else 0
    out["etiquette_table_rows"] = et_rows
    if et_rows != 5:
        fails.append(f"etiquette table rows {et_rows}")
    for slug, expect in (("reservation-methods", 3), ("winter-closure", 6), ("join-club", 2)):
        if src[slug]["status"] != 200 or src[slug]["source_links"] < expect:
            fails.append(f"p08 source {slug}: {src[slug]}")
    # 문의하기 링크 (faq 가이드)
    st, faq_doc = fetch(ORIGIN + f"/guide/faq/?cb={CB}")
    out["faq_contact_link"] = ('<a class="inline-link" href="/contact.html">문의하기</a>' in faq_doc) and ("문의하기 페이지의 이메일" in visible_text(faq_doc))
    if not out["faq_contact_link"]:
        fails.append("faq contact link")
    for name in ("list", "what_is", "etiquette"):
        s = shots[name]
        if s["http_status"] != 200 or s["console_errors"] or s["page_errors"] or s["http_errors"] or s["overflowPx"] or not s["h1Visible"] or s["mihwakin"] or s["check_need_excl_phone"] or s["banned"] or s["read_minutes"] or s["contact_raw"]:
            fails.append(f"live playwright {name}: {s}")

    out["result"] = "PASS" if not fails else "FAIL"
    out["failures"] = fails

    QA_DIR.mkdir(parents=True, exist_ok=True)
    (QA_DIR / "live_verify_copyfix_guides_20270101.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("=== parkgolflink PG-AI-COPYFIX-20270101 가이드 제목·본문 자연화 LIVE VERIFY ===")
    print(f"sitemap={sm_status} urls={len(locs)} http200={out['http_200']}/{len(locs)} index_follow={out['index_follow']}/{len(locs)} robots_bad={len(robots_bad)}")
    print(f"totals={tot} phone_check_pages={len(out['phone_check_pages'])}")
    print(f"guide_list={json.dumps(list_checks, ensure_ascii=False)}")
    print(f"home={json.dumps(home, ensure_ascii=False)}")
    print(f"p08_sources={json.dumps(src, ensure_ascii=False)} etiquette_rows={et_rows} faq_contact_link={out['faq_contact_link']}")
    for slug, rec in guide_checks.items():
        print(f"[guide {slug}] {rec['status']} h1={rec['h1_match']} title={rec['title_tag_match']} og={rec['og_title_match']} crumb={rec['crumb_match']} src={rec['source_links']} faq_h={'OK' if rec['faq_single_heading_is_question'] else 'BAD'} | {rec['title']}")
    for name in ("list", "what_is", "etiquette"):
        s = shots[name]
        print(f"[shot {name}] {s['http_status']} overflow={s['overflowPx']} h1={s['h1Visible']} console={s['console_errors']} pageerr={s['page_errors']} http>=400={s['http_errors']} banned={s['banned']} -> {s['screenshot']} ({s['size_bytes']} bytes)")
    print(f"RESULT: {out['result']} failures={len(fails)}")
    for f in fails[:20]:
        print("  -", f)
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
