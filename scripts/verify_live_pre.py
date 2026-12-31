#!/usr/bin/env python3
"""PRE-ADSENSE 라이브 전수 검증 (https://parkgolflink.kr/).

- sitemap.xml 의 모든 URL(93)을 캐시 버스터(?cb=)와 함께 요청:
  HTTP 200, meta robots index,follow, 보이는 글자 스캔(기술 토큰 0 · 금지어 0)
- google86024c57f47f9ef7.html 200, / 의 Naver 메타 태그, robots.txt, CNAME, 주요 에셋
- 테마 4페이지: 구장 수 배지 · 최종 확인일 · /region/ · /guide/ 링크
- 구장 상세 스팟(경주 2구장·천안 유관순): 구장 기본 정보 5항목 · tel: · mailto 수정 · 관련 가이드
결과: qa/live_verify_pre_adsense_20261231.json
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
TOKENS = ["UNKNOWN", "UNVERIFIED", "NEED_REVIEW", "VERIFIED_CANDIDATE", "null", "index,follow", "sitemap.xml", "robots.txt"]
NAVER_META = "cf4bddd1b76cc050431feb8ba6c700106ee00766"
CB = str(int(time.time()))
THEMES = {"free": 15, "non-resident": 12, "online-reservation": 34, "open-monday": 8}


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
        time.sleep(1.2)
    return last or (0, "")


def with_cb(url: str) -> str:
    return url + ("&" if "?" in url else "?") + "cb=" + CB


def visible_text(doc: str) -> str:
    t = re.sub(r"(?is)<head.*?</head>", "", doc)
    t = re.sub(r"(?is)<script.*?</script>", "", t)
    t = re.sub(r"(?is)<style.*?</style>", "", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html.unescape(t)
    return re.sub(r"\s+", " ", t)


def main() -> int:
    out: dict = {"origin": ORIGIN, "verified_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "cache_buster": CB}
    sm_status, sm = fetch(with_cb(ORIGIN + "/sitemap.xml"))
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    out["sitemap_status"] = sm_status
    out["sitemap_urls"] = len(locs)

    page_results = []
    tok_pages = {t: [] for t in TOKENS}
    tok_totals = {t: 0 for t in TOKENS}
    forbidden_pages = []
    forbidden_total = 0
    http_bad = []
    robots_bad = []
    content_bad = []
    theme_ok = {}
    spot = {}
    for loc in locs:
        st, doc = fetch(with_cb(loc))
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
        fc = vt.count(FORBIDDEN)
        if fc:
            forbidden_total += fc
            forbidden_pages.append({"url": loc, "count": fc})
        path = loc.replace(ORIGIN, "")
        if path.startswith("/theme/"):
            slug = path.split("/")[2]
            exp_n = THEMES.get(slug)
            checks = {
                "count_badge": f"총 {exp_n}곳" in vt,
                "last_checked": "최종 확인일: 2026-12-31" in vt,
                "link_region": 'href="/region/"' in doc,
                "link_guide": 'href="/guide/"' in doc,
                "card_count": doc.count('class="course-card"') == exp_n,
            }
            theme_ok[slug] = checks
            if not all(checks.values()):
                content_bad.append({"url": loc, "checks": checks})
        if path == "/course/gyeongbuk/gyeongbuk-gyeongju-parkgolf-2/":
            spot["gyeongju2"] = {
                "address_note": "석장동 1175-11" in vt and "충효동 7-1" in vt,
                "tel": 'href="tel:0547508595"' in doc,
                "fix_mailto": "mailto:gentlemcw@gmail.com?subject=%5B파크골프링크%20정보수정%5D%20" in doc,
                "guide_links": doc.count('href="/guide/') >= 3,
                "last_checked": "최종 확인일: 2026-12-31" in vt,
                "monday_badge": "월요일 휴장" in vt,
            }
            if not all(spot["gyeongju2"].values()):
                content_bad.append({"url": loc, "checks": spot["gyeongju2"]})
        if path == "/course/chungnam/chungnam-cheonan-yugwansun-parkgolf/":
            spot["cheonan"] = {
                "tel": 'href="tel:0415593645"' in doc,
                "parking": "가능 (구장 내 주차장" in vt,
                "monday_badge": "월요일 운영" in vt,
                "fix_mailto": "mailto:gentlemcw@gmail.com?subject=%5B파크골프링크%20정보수정%5D%20" in doc,
            }
            if not all(spot["cheonan"].values()):
                content_bad.append({"url": loc, "checks": spot["cheonan"]})
        if path in ("/", "/region/"):
            ok_finder = ('data-finder' in doc) and ('placeholder="구장명·지역 검색"' in doc) and ('data-finder-count' in doc) and doc.count('class="chip') == 5
            ok_theme = all(f'href="/theme/{s}/"' in doc for s in THEMES)
            if not (ok_finder and ok_theme):
                content_bad.append({"url": loc, "checks": {"finder": ok_finder, "theme_links": ok_theme}})
        if path.startswith("/region/") and path != "/region/":
            if 'class="page-head__count"' not in doc:
                content_bad.append({"url": loc, "checks": {"region_count_line": False}})
        if path == "/region/":
            if doc.count("region-tile__count") != 17:
                content_bad.append({"url": loc, "checks": {"region_tiles": 17}})
        page_results.append(rec)

    out["http_200"] = sum(1 for r in page_results if r["status"] == 200)
    out["http_bad"] = http_bad
    out["index_follow"] = sum(1 for r in page_results if r["meta_robots_index_follow"])
    out["noindex"] = sum(1 for r in page_results if r["noindex_meta"])
    out["robots_bad"] = robots_bad
    out["forbidden"] = forbidden_total
    out["forbidden_pages"] = forbidden_pages
    out["tech_tokens"] = {t: {"total": tok_totals[t], "urls": tok_pages[t]} for t in TOKENS}
    out["theme_checks"] = theme_ok
    out["spot_checks"] = spot
    out["content_bad"] = content_bad

    g_status, _ = fetch(with_cb(ORIGIN + "/google86024c57f47f9ef7.html"))
    out["google_verification_file_status"] = g_status
    h_status, home = fetch(with_cb(ORIGIN + "/"))
    out["home_status"] = h_status
    out["naver_meta_on_home"] = NAVER_META in home
    r_status, robots = fetch(with_cb(ORIGIN + "/robots.txt"))
    out["robots_txt_status"] = r_status
    out["robots_txt"] = robots
    out["robots_txt_ok"] = robots.strip() == "User-agent: *\nAllow: /\nSitemap: https://parkgolflink.kr/sitemap.xml".strip()
    c_status, cname = fetch(with_cb(ORIGIN + "/CNAME"))
    out["cname_status"] = c_status
    out["cname"] = cname.strip()
    assets = {}
    for a in ["/assets/style.css", "/assets/tokens.css", "/assets/nav.js", "/assets/filter.js", "/assets/favicon.svg"]:
        st, _ = fetch(with_cb(ORIGIN + a))
        assets[a] = st
    out["assets"] = assets
    out["pages"] = page_results
    (ROOT / "qa" / "live_verify_pre_adsense_20261231.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"sitemap={sm_status} urls={len(locs)} (expected 93)")
    print(f"http200={out['http_200']}/{len(locs)} bad={http_bad[:5]}")
    print(f"index_follow={out['index_follow']}/{len(locs)} noindex={out['noindex']} robots_bad={len(robots_bad)}")
    print(f"forbidden={forbidden_total}")
    for t in TOKENS:
        print(f"visible {t}: total={tok_totals[t]} urls={len(tok_pages[t])}")
    print("themes:", json.dumps(theme_ok, ensure_ascii=False))
    print("spot:", json.dumps(spot, ensure_ascii=False))
    print(f"content_bad={content_bad[:5]} (n={len(content_bad)})")
    print(f"google={g_status} home={h_status} naver_meta={out['naver_meta_on_home']} robots={r_status}/{out['robots_txt_ok']} cname={c_status} {cname.strip()!r}")
    print("assets:", assets)
    ok = (
        sm_status == 200 and len(locs) == 93 and out["http_200"] == 93
        and out["index_follow"] == 93 and out["noindex"] == 0 and forbidden_total == 0
        and all(tok_totals[t] == 0 for t in TOKENS)
        and not content_bad
        and g_status == 200 and h_status == 200 and out["naver_meta_on_home"] and r_status == 200 and out["robots_txt_ok"]
        and c_status == 200 and all(v == 200 for v in assets.values())
    )
    print("LIVE VERIFY:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
