#!/usr/bin/env python3
"""파크골프링크 (ParkGolfLink) — PG-AI-COPYFIX-20270101 P0-5~P0-8 로컬 QA.

P0-5 /guide/etiquette-manner/: 제목 '매너 5가지' = 표 5행 일치, '매너 10가지' 0건
P0-6 /theme/free/ 당정근린공원: 무료 시범 운영 2027-02-28 연장 반영, '2026년 12월 31일까지' 0건,
     당정 상세 새 요금 문구·하남도시공사 대관안내 출처, 무료 구장 15곳 일관(홈 타일·테마·필터)
P0-7 /theme/open-monday/: 확인된 월요일 운영 7곳(홈 타일·테마 배지·필터 data-monday=1),
     아라동파크골프장은 별도 '방문 전 전화 확인' 안내로 분리(카드 목록에서 제외)
P0-8 winter-closure·reservation-methods·join-club: '검증 완료' 0건, 공식 출처 보강 확인,
     출처로 뒷받침되지 않던 표현 제거 확인
공통: 금지어 0, 보이는 글자 '미확인' 0, '확인 필요'는 '전화 확인 필요'만, 기술 토큰 0

Playwright 로컬 서버(127.0.0.1): 필터 칩 카운트(무료 15 / 월요일 운영 7 / 전체 50),
아라동 상세 '관련 이용 가이드' 3링크 렌더 확인.

실행: python3 scripts/qa_copyfix_p058.py
결과: qa/copyfix_p058_local.json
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

_LIBS = "/workspace/.libs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
QA_DIR = ROOT / "qa"
FORBIDDEN = "\uc2fc"
TECH_TOKENS = ["UNKNOWN", "UNVERIFIED", "NEED_REVIEW", "VERIFIED_CANDIDATE", "null", "index,follow", "sitemap.xml", "robots.txt"]
PHONE_CHECK = "전화 확인 필요"
OLD_DANGJEONG = "2026년 12월 31일까지"
HUIC_URL = "https://www.huic.co.kr/www/contents.do?key=130"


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

    et_html = docs["/guide/etiquette-manner/"]
    et_table = re.search(r'<div class="table-wrap"><table>.*?</table></div>', et_html, re.S)
    et_rows = len(re.findall(r"<tr>", et_table.group(0))) - 1 if et_table else 0

    free_html = docs["/theme/free/"]
    monday_html = docs["/theme/open-monday/"]
    theme_paths = ["/theme/free/", "/theme/non-resident/", "/theme/online-reservation/", "/theme/open-monday/"]
    theme_vis = "\n".join(vis[k] for k in theme_paths)
    old_theme_notes = ["무료 구장 기준", "관외 이용 기준", "온라인 예약 기준", "월요일 운영 기준",
                       "이 목록에서 뺐습니다", "이 목록에서 제외", "포함했습니다", "분류해",
                       "데이터 기준일", "최종 확인일:", "정상 운영으로 확인된", "총 15곳", "총 7곳"]
    lead_counts = {
        "/theme/free/": "무료인 파크골프장 15곳입니다",
        "/theme/non-resident/": "파크골프장 12곳입니다",
        "/theme/online-reservation/": "파크골프장 34곳입니다",
        "/theme/open-monday/": "문을 여는 파크골프장 7곳입니다",
    }

    def course_slugs(page_html: str) -> list[str]:
        return re.findall(r'<a class="course-card" href="/course/([a-z]+)/([a-z0-9-]+)/"', page_html)

    return {
        "html_files": len(html_files),
        "sitemap_urls": (DIST / "sitemap.xml").read_text(encoding="utf-8").count("<loc>"),
        # P0-5
        "p05_title_5": "파크골프 매너 5가지" in vis["/guide/etiquette-manner/"],
        "p05_table_rows": et_rows,
        "p05_old_title_hits": all_vis.count("매너 10가지"),
        # P0-6
        "p06_old_period_hits": all_vis.count(OLD_DANGJEONG),
        "p06_free_lead_count": "무료인 파크골프장 15곳입니다" in vis["/theme/free/"],
        "p06_free_chip_new": ("2026년 12월 31일 확인" in vis["/theme/free/"]) and ("최종 확인일: 2026-12-31" not in vis["/theme/free/"]),
        "p06_free_cards": len(course_slugs(free_html)),
        "p06_free_has_dangjeong": "gyeonggi-dangjeong-parkgolf" in free_html,
        "p06_free_new_period": "2027년 2월 28일까지 무료 시범 운영" in vis["/theme/free/"],
        "p06_home_free_tile_15": bool(re.search(r"무료 파크골프장.*?15곳", vis["/"], re.S)),
        "p06_home_data_free": docs["/"].count('data-free="1"'),
        "p06_region_data_free": docs["/region/"].count('data-free="1"'),
        "p06_dangjeong_new_fee": "무료 시범 운영 (2027년 2월 28일까지)" in vis["/course/gyeonggi/gyeonggi-dangjeong-parkgolf/"],
        "p06_dangjeong_huic_source": HUIC_URL in docs["/course/gyeonggi/gyeonggi-dangjeong-parkgolf/"],
        "p06_dangjeong_old_period": OLD_DANGJEONG in vis["/course/gyeonggi/gyeonggi-dangjeong-parkgolf/"],
        # P0-7
        "p07_monday_lead_count": "문을 여는 파크골프장 7곳입니다" in vis["/theme/open-monday/"],
        "p07_monday_chip_new": ("2026년 12월 31일 확인" in vis["/theme/open-monday/"]) and ("최종 확인일: 2026-12-31" not in vis["/theme/open-monday/"]),
        "p07_monday_no_old_heading": "정상 운영으로 확인된 구장" not in vis["/theme/open-monday/"],
        "p07_monday_cards": len(course_slugs(monday_html)),
        "p07_monday_has_aradong_card": ("jeju", "jeju-aradong-parkgolf") in course_slugs(monday_html),
        "p07_monday_phone_note": ("방문 전 전화 확인" in vis["/theme/open-monday/"]) and ("아라동파크골프장" in vis["/theme/open-monday/"]) and ("064-746-1774" in vis["/theme/open-monday/"]),
        "p07_home_monday_tile_7": bool(re.search(r"월요일 여는 파크골프장.*?7곳", vis["/"], re.S)),
        "p07_home_data_monday": docs["/"].count('data-monday="1"'),
        "p07_region_data_monday": docs["/region/"].count('data-monday="1"'),
        "p07_aradong_data_monday_0": bool(re.search(r'href="/course/jeju/jeju-aradong-parkgolf/"[^>]*data-monday="0"', docs["/"])),
        "p07_monday_partial_note": (
            ("월요일 일부만 쉬는 곳" in vis["/theme/open-monday/"])
            and ("심학산 파크골프장" in vis["/theme/open-monday/"])
            and ("성남시파크골프장" in vis["/theme/open-monday/"])
            and ("일부 구장이나 일부 주에만" in vis["/theme/open-monday/"])
        ),
        "theme_old_notes_hits": {x: theme_vis.count(x) for x in old_theme_notes if theme_vis.count(x)},
        "theme_lead_counts_ok": all(txt in vis[k] for k, txt in lead_counts.items()),
        "theme_chips_ok": all(
            ("2026년 12월 31일 확인" in vis[k]) and ("최종 확인일: 2026-12-31" not in vis[k]) for k in theme_paths
        ),
        "theme_caution_once": all(
            vis[k].count("요금과 예약 방법은 바뀔 수 있습니다. 가기 전에 구장 안내를 확인해 주세요.") == 1 for k in theme_paths
        ),
        # P0-8
        "p08_verified_done_hits": raw_all.count("검증 완료"),
        "p08_reservation_sources": docs["/guide/reservation-methods/"].count('class="source-link"'),
        "p08_winter_sources": docs["/guide/winter-closure/"].count('class="source-link"'),
        "p08_join_sources": docs["/guide/join-club/"].count('class="source-link"'),
        "p08_reservation_new_source": "월드컵공원 제2파크골프장 개장 안내" in vis["/guide/reservation-methods/"],
        "p08_winter_new_sources": ("인천시설공단 — 송도파크골프장 안내" in vis["/guide/winter-closure/"]) and ("경주시시설관리공단 — 경주파크골프장 1구장 안내" in vis["/guide/winter-closure/"]),
        "p08_join_new_source": "시·도협회 안내" in vis["/guide/join-club/"],
        "p08_old_claims": {
            "전국 다수 공공 파크골프장": all_vis.count("전국 다수 공공 파크골프장"),
            "12월~3월 동절기 또는": all_vis.count("12월~3월 동절기 또는"),
            "일부 5월 초": all_vis.count("일부 5월 초"),
            "1~2회 게스트": all_vis.count("1~2회 게스트"),
            "클럽이 많아": all_vis.count("클럽이 많아"),
            "전국 공공 파크골프장 예약은": all_vis.count("전국 공공 파크골프장 예약은"),
        },
        # 공통
        "mihwakin_total": all_vis.count("미확인"),
        "check_need_excl_phone": all_vis.count("확인 필요") - all_vis.count(PHONE_CHECK),
        "banned_hits": raw_all.count(FORBIDDEN),
        "tech_token_hits": sum(all_vis.count(t) for t in TECH_TOKENS),
    }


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
    out: dict = {"base_url": base, "failures": [], "checks": {}}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=1)

            # 홈 필터 칩: 무료 15 / 월요일 운영 7 / 전체 50
            page = ctx.new_page()
            page.goto(base + "/", wait_until="load", timeout=20000)
            page.wait_for_timeout(120)
            counts = {}
            for key in ("all", "free", "monday"):
                page.click(f'[data-filter="{key}"]')
                page.wait_for_timeout(60)
                counts[key] = page.inner_text("[data-finder-count]")
            out["checks"]["filter_counts"] = counts
            if counts != {"all": "표시 50곳", "free": "표시 15곳", "monday": "표시 7곳"}:
                out["failures"].append(f"filter counts {counts}")
            page.close()

            # 테마 3페이지: 카드 수·overflow 0
            for path, expect in (("/theme/free/", 15), ("/theme/open-monday/", 7)):
                page = ctx.new_page()
                page.goto(base + path, wait_until="load", timeout=20000)
                page.wait_for_timeout(60)
                info = page.evaluate(
                    "() => ({cards: document.querySelectorAll('.course-card').length, overflow: Math.max(0, Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth), text: document.body.innerText})"
                )
                out["checks"][path] = {"cards": info["cards"], "overflowPx": info["overflow"]}
                if info["cards"] != expect:
                    out["failures"].append(f"{path} cards {info['cards']} != {expect}")
                if info["overflow"] > 0:
                    out["failures"].append(f"{path} overflow {info['overflow']}px")
                if path == "/theme/open-monday/" and ("아라동파크골프장" in " ".join(x.inner_text() for x in page.query_selector_all(".course-card"))):
                    out["failures"].append("open-monday 카드 목록에 아라동이 남아 있습니다")
                page.close()

            # P0-5 매너 표 5행
            page = ctx.new_page()
            page.goto(base + "/guide/etiquette-manner/", wait_until="load", timeout=20000)
            page.wait_for_timeout(60)
            et = page.evaluate(
                "() => ({h1: document.querySelector('h1').innerText, rows: document.querySelectorAll('.table-wrap tbody tr').length, overflow: Math.max(0, document.documentElement.scrollWidth - window.innerWidth)})"
            )
            out["checks"]["etiquette"] = et
            if "매너 5가지" not in et["h1"] or et["rows"] != 5:
                out["failures"].append(f"etiquette {et}")
            page.close()

            # 보리 관찰: 아라동 상세 '관련 이용 가이드' 제목 아래 링크 렌더
            page = ctx.new_page()
            page.goto(base + "/course/jeju/jeju-aradong-parkgolf/", wait_until="load", timeout=20000)
            page.wait_for_timeout(60)
            rel = page.evaluate(
                """() => {
                  const h = document.getElementById('course-guide-title');
                  const sec = h ? h.closest('section') : null;
                  const links = sec ? Array.from(sec.querySelectorAll('.related-links a')) : [];
                  const boxes = links.map(a => { const r = a.getBoundingClientRect(); return {text: a.innerText.trim(), w: Math.round(r.width), h: Math.round(r.height)}; });
                  return {title: h ? h.innerText : null, count: links.length, boxes};
                }"""
            )
            out["checks"]["aradong_related_guides"] = rel
            if rel["count"] != 3 or any(b["h"] < 40 or b["w"] < 100 for b in rel["boxes"]):
                out["failures"].append(f"aradong related guides {rel}")
            page.close()

            # P0-6 당정 상세 새 요금 문구
            page = ctx.new_page()
            page.goto(base + "/course/gyeonggi/gyeonggi-dangjeong-parkgolf/", wait_until="load", timeout=20000)
            page.wait_for_timeout(60)
            dj = page.evaluate("() => document.body.innerText")
            out["checks"]["dangjeong_has_new_fee"] = "2027년 2월 28일까지 무료 시범 운영" in dj
            if not out["checks"]["dangjeong_has_new_fee"]:
                out["failures"].append("당정 상세 새 요금 문구 없음")
            page.close()

            ctx.close()
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()
    return out


def main() -> int:
    scan = dist_scan()
    pw = playwright_check()
    failures = list(pw["failures"])

    if scan["html_files"] != 93 or scan["sitemap_urls"] != 93:
        failures.append("페이지/사이트맵 수 이상")
    if not scan["p05_title_5"] or scan["p05_table_rows"] != 5 or scan["p05_old_title_hits"]:
        failures.append(f"P0-5 불일치: title5={scan['p05_title_5']} rows={scan['p05_table_rows']} old={scan['p05_old_title_hits']}")
    p06_ok = (
        scan["p06_old_period_hits"] == 0
        and scan["p06_free_lead_count"]
        and scan["p06_free_chip_new"]
        and scan["p06_free_cards"] == 15
        and scan["p06_free_has_dangjeong"]
        and scan["p06_free_new_period"]
        and scan["p06_home_free_tile_15"]
        and scan["p06_home_data_free"] == 15
        and scan["p06_region_data_free"] == 15
        and scan["p06_dangjeong_new_fee"]
        and scan["p06_dangjeong_huic_source"]
        and not scan["p06_dangjeong_old_period"]
    )
    if not p06_ok:
        failures.append("P0-6 불일치: " + json.dumps({k: v for k, v in scan.items() if k.startswith("p06_")}, ensure_ascii=False))
    p07_ok = (
        scan["p07_monday_lead_count"]
        and scan["p07_monday_chip_new"]
        and scan["p07_monday_no_old_heading"]
        and scan["p07_monday_cards"] == 7
        and not scan["p07_monday_has_aradong_card"]
        and scan["p07_monday_phone_note"]
        and scan["p07_home_monday_tile_7"]
        and scan["p07_home_data_monday"] == 7
        and scan["p07_region_data_monday"] == 7
        and scan["p07_aradong_data_monday_0"]
        and scan["p07_monday_partial_note"]
    )
    if not p07_ok:
        failures.append("P0-7 불일치: " + json.dumps({k: v for k, v in scan.items() if k.startswith("p07_")}, ensure_ascii=False))
    if scan["theme_old_notes_hits"]:
        failures.append(f"테마 옛 분류 메모 남음: {scan['theme_old_notes_hits']}")
    if not scan["theme_lead_counts_ok"] or not scan["theme_chips_ok"]:
        failures.append(f"테마 리드/칩 불일치: lead={scan['theme_lead_counts_ok']} chips={scan['theme_chips_ok']}")
    if not scan["theme_caution_once"]:
        failures.append("테마 페이지 주의 문구가 1회가 아닙니다")
    if scan["p08_verified_done_hits"]:
        failures.append(f"P0-8 '검증 완료' {scan['p08_verified_done_hits']}건")
    if not (scan["p08_reservation_sources"] >= 3 and scan["p08_winter_sources"] >= 6 and scan["p08_join_sources"] >= 2):
        failures.append("P0-8 공식 출처 보강 수 미달")
    if not (scan["p08_reservation_new_source"] and scan["p08_winter_new_sources"] and scan["p08_join_new_source"]):
        failures.append("P0-8 새 공식 출처 라벨 누락")
    if any(scan["p08_old_claims"].values()):
        failures.append(f"P0-8 옛 표현 남음: {scan['p08_old_claims']}")
    if scan["mihwakin_total"] or scan["check_need_excl_phone"] or scan["banned_hits"] or scan["tech_token_hits"]:
        failures.append("공통 불변식 위반(미확인/확인 필요/금지어/기술토큰)")

    report = {"result": "PASS" if not failures else "FAIL", "failures": failures, "dist_scan": scan, "playwright": pw}
    QA_DIR.mkdir(parents=True, exist_ok=True)
    (QA_DIR / "copyfix_p058_local.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("=== parkgolflink PG-AI-COPYFIX-20270101 P0-5~P0-8 local QA ===")
    print(f"html={scan['html_files']} sitemap={scan['sitemap_urls']}")
    print(f"P0-5 매너 5가지={scan['p05_title_5']} 표행={scan['p05_table_rows']} 옛제목={scan['p05_old_title_hits']}")
    print(f"P0-6 무료 {scan['p06_free_cards']}곳·당정포함={scan['p06_free_has_dangjeong']} 새기간={scan['p06_free_new_period']} 옛기간={scan['p06_old_period_hits']} 홈data-free={scan['p06_home_data_free']} 지역index={scan['p06_region_data_free']} 당정huic={scan['p06_dangjeong_huic_source']} 리드={scan['p06_free_lead_count']} 칩={scan['p06_free_chip_new']}")
    print(f"P0-7 월요일 {scan['p07_monday_cards']}곳·리드={scan['p07_monday_lead_count']} 칩={scan['p07_monday_chip_new']} 옛소제목0={scan['p07_monday_no_old_heading']} 아라동카드잔존={scan['p07_monday_has_aradong_card']} 전화안내={scan['p07_monday_phone_note']} 홈data-monday={scan['p07_home_data_monday']} 일부휴관안내={scan['p07_monday_partial_note']}")
    print(f"테마 4p: 옛 분류 메모={scan['theme_old_notes_hits']} 리드개수={scan['theme_lead_counts_ok']} 칩={scan['theme_chips_ok']} 주의1회={scan['theme_caution_once']}")
    print(f"P0-8 검증완료={scan['p08_verified_done_hits']} 출처수(res/winter/join)={scan['p08_reservation_sources']}/{scan['p08_winter_sources']}/{scan['p08_join_sources']} 옛표현={scan['p08_old_claims']}")
    print(f"공통 미확인={scan['mihwakin_total']} 확인필요(전화 외)={scan['check_need_excl_phone']} 금지어={scan['banned_hits']} tech={scan['tech_token_hits']}")
    print(f"필터 카운트: {pw['checks'].get('filter_counts')}")
    print(f"아라동 관련 이용 가이드: {pw['checks'].get('aradong_related_guides')}")
    print(f"FAILURES: {len(failures)}")
    for f in failures[:20]:
        print("  -", f)
    print(f"report: {QA_DIR / 'copyfix_p058_local.json'}")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
