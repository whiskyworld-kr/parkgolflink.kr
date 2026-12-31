#!/usr/bin/env python3
"""PG-H4 라이브 전수 검증 (https://parkgolflink.kr/).

- sitemap.xml 의 모든 URL: HTTP 200, meta robots index,follow, 보이는 글자 스캔
  (UNKNOWN / UNVERIFIED / NEED_REVIEW / VERIFIED_CANDIDATE / null / 금지어(1음절, U+C2FC))
  및 의도된 한글 표기(미확인 / 확인 필요) 건수·URL 기록.
- google86024c57f47f9ef7.html 200, / 의 Naver 메타 태그, robots.txt, CNAME 확인.
결과: qa/live_verify_h4_20261231.json
"""
from __future__ import annotations

import html
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "https://parkgolflink.kr"
UA = "ParkGolfLink-QA/1.0 (read-only site verification; gentlemcw@gmail.com)"
FORBIDDEN = "\uc2fc"
TOKENS = ["UNKNOWN", "UNVERIFIED", "NEED_REVIEW", "VERIFIED_CANDIDATE", "null"]
NAVER_META = "cf4bddd1b76cc050431feb8ba6c700106ee00766"


def fetch(url: str, tries: int = 3) -> tuple[int, str]:
    last = None
    for _ in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache", "Pragma": "no-cache"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read().decode("utf-8", errors="replace")
                return r.status, body
        except urllib.error.HTTPError as e:
            last = (e.code, "")
            if e.code == 404:
                return last
        except Exception as e:  # noqa: BLE001
            last = (0, str(e))
        time.sleep(1.5)
    return last or (0, "")


def visible_text(doc: str) -> str:
    t = re.sub(r"(?is)<head.*?</head>", "", doc)
    t = re.sub(r"(?is)<script.*?</script>", "", t)
    t = re.sub(r"(?is)<style.*?</style>", "", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html.unescape(t)
    return re.sub(r"\s+", " ", t)


def main() -> int:
    out: dict = {"origin": ORIGIN, "verified_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    sm_status, sm = fetch(ORIGIN + "/sitemap.xml")
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    out["sitemap_status"] = sm_status
    out["sitemap_urls"] = len(locs)

    page_results = []
    tok_pages = {t: [] for t in TOKENS}
    tok_totals = {t: 0 for t in TOKENS}
    korean_pages = {"미확인": [], "확인 필요": []}
    korean_totals = {"미확인": 0, "확인 필요": 0}
    forbidden_pages = []
    forbidden_total = 0
    http_bad = []
    robots_bad = []
    for loc in locs:
        st, doc = fetch(loc)
        vt = visible_text(doc)
        meta_ok = '<meta name="robots" content="index,follow">' in doc
        noindex = 'name="robots" content="noindex' in doc
        rec = {"url": loc, "status": st, "meta_robots_index_follow": meta_ok, "noindex_meta": noindex}
        if st != 200:
            http_bad.append({"url": loc, "status": st})
        if not meta_ok or noindex:
            robots_bad.append({"url": loc, "meta_ok": meta_ok, "noindex": noindex})
        for t in TOKENS:
            c = vt.count(t)
            if c:
                tok_totals[t] += c
                tok_pages[t].append({"url": loc, "count": c})
        for k in korean_pages:
            c = vt.count(k)
            if c:
                korean_totals[k] += c
                korean_pages[k].append({"url": loc, "count": c})
        fc = vt.count(FORBIDDEN)
        if fc:
            forbidden_total += fc
            forbidden_pages.append({"url": loc, "count": fc})
        page_results.append(rec)

    out["http_200"] = sum(1 for r in page_results if r["status"] == 200)
    out["http_bad"] = http_bad
    out["index_follow"] = sum(1 for r in page_results if r["meta_robots_index_follow"])
    out["noindex"] = sum(1 for r in page_results if r["noindex_meta"])
    out["robots_bad"] = robots_bad
    out["forbidden"] = forbidden_total
    out["forbidden_pages"] = forbidden_pages
    out["tech_tokens"] = {t: {"total": tok_totals[t], "urls": tok_pages[t]} for t in TOKENS}
    out["korean_intended"] = {
        k: {"total": korean_totals[k], "page_count": len(korean_pages[k]), "urls": korean_pages[k]} for k in korean_pages
    }

    g_status, _ = fetch(ORIGIN + "/google86024c57f47f9ef7.html")
    out["google_verification_file_status"] = g_status
    h_status, home = fetch(ORIGIN + "/")
    out["home_status"] = h_status
    out["naver_meta_on_home"] = NAVER_META in home
    r_status, robots = fetch(ORIGIN + "/robots.txt")
    out["robots_txt_status"] = r_status
    out["robots_txt"] = robots
    c_status, cname = fetch(ORIGIN + "/CNAME")
    out["cname_status"] = c_status
    out["cname"] = cname.strip()
    assets = {}
    for a in ["/assets/style.css", "/assets/tokens.css", "/assets/nav.js", "/assets/favicon.svg"]:
        st, _ = fetch(ORIGIN + a)
        assets[a] = st
    out["assets"] = assets
    out["pages"] = page_results
    (ROOT / "qa" / "live_verify_h4_20261231.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"sitemap={sm_status} urls={len(locs)}")
    print(f"http200={out['http_200']}/{len(locs)} bad={http_bad[:5]}")
    print(f"index_follow={out['index_follow']}/{len(locs)} noindex={out['noindex']} robots_bad={len(robots_bad)}")
    print(f"forbidden={forbidden_total}")
    for t in TOKENS:
        print(f"visible {t}: total={tok_totals[t]} urls={len(tok_pages[t])}")
    for k in korean_totals:
        print(f"visible {k}: total={korean_totals[k]} urls={len(korean_pages[k])}")
    print(f"google={g_status} home={h_status} naver_meta={out['naver_meta_on_home']} robots={r_status} cname={c_status} {cname.strip()!r}")
    print("assets:", assets)
    ok = (
        sm_status == 200 and len(locs) > 0 and out["http_200"] == len(locs)
        and out["index_follow"] == len(locs) and out["noindex"] == 0 and forbidden_total == 0
        and all(tok_totals[t] == 0 for t in TOKENS)
        and g_status == 200 and h_status == 200 and out["naver_meta_on_home"] and c_status == 200
    )
    print("LIVE VERIFY:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
