#!/usr/bin/env python3
"""파크골프링크 — PG-AI-COPYFIX-20270101 region 카피 자연화 라이브 검증.

1) sitemap.xml 93 URL 전수(?cb= 캐시 버스터): HTTP 200 93/93 · index,follow 93/93 · 금지어 0
   · 보이는 글자 '미확인' 0 · '확인 필요'는 '전화 확인 필요'만 · 기술 토큰 0
   · 93 URL 라이브 sha256 = 로컬 dist sha256
   · 비region 75페이지 라이브 sha256 = 직전 배포(gh-pages 8b6829a) 내용과 동일(무변경)
2) 지역 상세 17페이지(/region/{code}/) 상세:
   - 리드 `{약칭}에 있는 파크골프장 {N}곳입니다. 예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다.` (N = 실제 카드 수)
   - 상단 칩 `2026년 12월 31일 확인` 1개 · '확인된 구장' h2 0 · 옛 문구 0(모읍니다·확인된 구장·최종 확인일:·데이터 기준일)
   - 출처 행 `각 구장 페이지의 공식 출처 링크` · `2026-12-31` · 카드 수 = N · 구장 링크 보존
3) 지역 목록(/region/):
   - h1 `전국 17개 시·도 파크골프장 50곳` · 새 리드 · 칩 `2026년 12월 31일 확인`
   - 테마 타일 4개: 홈과 같은 설명 + 15/12/34/7곳 · 지역 타일 17개(합 50) · 카드 50 · 필터 50/15/7
   - 새 안내문 + 문의하기 링크 · 옛 문구 0(확인 현황·지역 17곳·확인된 구장 50곳·최종 확인일:·게시합니다)
4) 라이브 Playwright 360×780(2x) 캡처
   /workspace/downloads/parkgolf_region_20270101/region-index-m360.png · region-seoul-m360.png
결과: qa/live_verify_region_20270101.json

실행: python3 scripts/verify_live_region_20270101.py [--main-sha <sha>] [--gh-pages-sha <sha>] [--prev-gh-pages <sha>]
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

_LIBS = "/workspace/.libs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
QA_DIR = ROOT / "qa"
SHOTS = Path("/workspace/downloads/parkgolf_region_20270101")
ORIGIN = "https://parkgolflink.kr"
UA = "ParkGolfLink-QA/1.0 (read-only site verification; gentlemcw@gmail.com)"
FORBIDDEN = "\uc2fc"
TOKENS = ["UNKNOWN", "UNVERIFIED", "NEED_REVIEW", "VERIFIED_CANDIDATE", "null", "index,follow", "sitemap.xml", "robots.txt"]
PHONE_CHECK = "전화 확인 필요"
CB = str(int(time.time()))

CHIP_NEW = "2026년 12월 31일 확인"
INDEX_H1 = "전국 17개 시·도 파크골프장 50곳"
INDEX_LEAD = "지역 이름을 눌러 그 지역 구장만 모아 보거나, 구장 이름·지역으로 검색하고 조건을 골라 찾아보세요."
INDEX_NOTICE = "원하는 구장을 못 찾았거나, 다녀와 보니 안내와 다른 점이 있으면 문의하기로 알려 주세요."
DETAIL_LEAD_TAIL = "예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다."
TILES = [
    ("free", "무료 파크골프장", "돈 내지 않고 칠 수 있는 곳", "15곳"),
    ("non-resident", "관외 이용 가능 파크골프장", "타지역 주민도 갈 수 있는 곳", "12곳"),
    ("online-reservation", "온라인 예약 가능 파크골프장", "집에서 미리 예약할 수 있는 곳", "34곳"),
    ("open-monday", "월요일 여는 파크골프장", "월요일에도 여는 곳", "7곳"),
]
OLD_DETAIL = ["지역의 파크골프장 정보를 모읍니다", "확인된 구장", "최종 확인일:", "데이터 기준일", "공식 출처로 확인된 구장만", "4칸 요약 카드로 보여"]
OLD_INDEX = ["전국 17개 지역", "확인 현황", "지역 17곳", "확인된 구장 50곳", "최종 확인일:", "공식 출처로 확인된 구장만 지역별로 게시합니다", "공식 출처로 확인된 기록만 게시합니다", "구장명·지역 검색과 조건 필터로"]
OLD_TILE_DESCS = ["이용료가 무료로 공식 확인된 구장", "관외(타지역) 주민도 이용 가능한 구장", "온라인 예약·온라인 사전예약을 운영하는 구장", "월요일에 정기 휴장하지 않는 구장"]


def fetch(url: str, tries: int = 3) -> tuple[int, bytes]:
    last = (0, b"")
    for _ in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache", "Pragma": "no-cache"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            last = (e.code, b"")
            if e.code == 404:
                return last
        except Exception as e:  # noqa: BLE001
            last = (0, str(e).encode())
        time.sleep(1.5)
    return last


def cb(path: str) -> str:
    sep = "&" if "?" in path else "?"
    return f"{ORIGIN}{path}{sep}cb={CB}"


def visible_text(doc: str) -> str:
    t = re.sub(r"(?is)<head.*?</head>", "", doc)
    t = re.sub(r"(?is)<script.*?</script>", "", t)
    t = re.sub(r"(?is)<style.*?</style>", "", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html.unescape(t).replace("\u00a0", " ")
    return re.sub(r"\s+", " ", t)


def main_html(doc: str) -> str:
    m = re.search(r"(?s)<main.*?</main>", doc)
    return m.group(0) if m else doc


def prev_gh_pages_bytes(prev_sha: str, rel: str) -> bytes | None:
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "show", f"{prev_sha}:{rel}"], capture_output=True, check=False)
        return out.stdout if out.returncode == 0 else None
    except Exception:  # noqa: BLE001
        return None


parser = argparse.ArgumentParser()
parser.add_argument("--main-sha", default="")
parser.add_argument("--gh-pages-sha", default="")
parser.add_argument("--prev-gh-pages", default="8b6829a")
args = parser.parse_args()

regions = json.loads((ROOT / "data" / "regions.json").read_text(encoding="utf-8"))["regions"]
courses = json.loads((ROOT / "data" / "courses.json").read_text(encoding="utf-8"))["courses"]
verified = [c for c in courses if c["status"] == "VERIFIED"]
region_counts = {r["code"]: sum(1 for c in verified if c["region"] == r["code"]) for r in regions}

report: dict = {
    "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "cb": CB,
    "main_sha": args.main_sha,
    "gh_pages_sha": args.gh_pages_sha,
    "prev_gh_pages": args.prev_gh_pages,
    "fails": [],
}
fails = report["fails"]

# 1) sitemap
code, raw = fetch(cb("/sitemap.xml"))
sm = raw.decode("utf-8", "replace")
urls = re.findall(r"<loc>(.*?)</loc>", sm)
report["sitemap"] = {"http": code, "urls": len(urls)}
if code != 200 or len(urls) != 93:
    fails.append(f"sitemap http={code} urls={len(urls)}")

# 2) 93 URL 전수
perp = {
    "ok200": 0, "index_follow": 0, "noindex": 0, "banned": 0, "mihwakin": 0,
    "check_need_total": 0, "phone_check": 0, "tech_tokens": 0,
    "region_same_as_dist": 0, "region_bad": [], "non_region_same_as_dist": 0, "non_region_bad": [],
    "non_region_same_as_prev": 0, "non_region_changed_since_prev": [],
    "bad": [],
}
live_docs: dict[str, str] = {}
for u in urls:
    path = u.replace(ORIGIN, "")
    c, b = fetch(cb(path))
    t = b.decode("utf-8", "replace")
    if c != 200:
        perp["bad"].append([path, c])
        continue
    perp["ok200"] += 1
    live_docs[path] = t
    if '<meta name="robots" content="index,follow">' in t:
        perp["index_follow"] += 1
    if "noindex" in t.lower():
        perp["noindex"] += 1
    if FORBIDDEN in t:
        perp["banned"] += 1
    vt = visible_text(t)
    perp["mihwakin"] += vt.count("미확인")
    perp["check_need_total"] += vt.count("확인 필요")
    perp["phone_check"] += vt.count(PHONE_CHECK)
    perp["tech_tokens"] += sum(vt.count(x) for x in TOKENS)
    rel = path.lstrip("/") + "index.html" if path.endswith("/") else path.lstrip("/")
    local = (DIST / rel).read_bytes()
    is_region = path == "/region/" or path.startswith("/region/")
    same_dist = hashlib.sha256(b).hexdigest() == hashlib.sha256(local).hexdigest()
    if is_region:
        if same_dist:
            perp["region_same_as_dist"] += 1
        else:
            perp["region_bad"].append(path)
    else:
        if same_dist:
            perp["non_region_same_as_dist"] += 1
        else:
            perp["non_region_bad"].append(path)
        prev = prev_gh_pages_bytes(args.prev_gh_pages, rel)
        if prev is not None and hashlib.sha256(prev).hexdigest() == hashlib.sha256(b).hexdigest():
            perp["non_region_same_as_prev"] += 1
        else:
            perp["non_region_changed_since_prev"].append(path)
report["all_urls"] = perp
if perp["ok200"] != len(urls):
    fails.append(f"ok200 {perp['ok200']}/{len(urls)}")
if perp["index_follow"] != len(urls) or perp["noindex"]:
    fails.append(f"robots meta index_follow={perp['index_follow']} noindex={perp['noindex']}")
if perp["banned"] or perp["mihwakin"] or perp["tech_tokens"]:
    fails.append(f"banned={perp['banned']} mihwakin={perp['mihwakin']} tech={perp['tech_tokens']}")
if perp["check_need_total"] != perp["phone_check"]:
    fails.append(f"확인 필요 {perp['check_need_total']} != 전화 확인 필요 {perp['phone_check']}")
if perp["region_same_as_dist"] != 18:
    fails.append(f"region live != dist {perp['region_same_as_dist']}/18 bad={perp['region_bad'][:5]}")
if perp["non_region_same_as_dist"] != 75:
    fails.append(f"non-region live != dist {perp['non_region_same_as_dist']}/75 bad={perp['non_region_bad'][:5]}")
if perp["non_region_same_as_prev"] != 75:
    fails.append(f"non-region changed since prev: {perp['non_region_changed_since_prev'][:5]}")

# 3) 지역 상세 17페이지
details: dict = {}
detail_bad = []
for r in regions:
    code_r = r["code"]
    path = f"/region/{code_r}/"
    doc = live_docs.get(path, "")
    if not doc:
        detail_bad.append([code_r, "missing"])
        continue
    mv = visible_text(main_html(doc))
    n = region_counts[code_r]
    lead_re = re.search(r'<p class="lead">(.*?)</p>', doc, re.S)
    lead = html.unescape(lead_re.group(1)).strip() if lead_re else ""
    lead_expect = f"{r['short']}에 있는 파크골프장 {n}곳입니다. {DETAIL_LEAD_TAIL}"
    chips = re.findall(r'class="meta-chip[^"]*">(.*?)</span>', doc)
    cards = main_html(doc).count('class="course-card"')
    links = re.findall(r'<a class="course-card" href="(/course/[^"]+)"', doc)
    old_hits = {o: mv.count(o) for o in OLD_DETAIL if mv.count(o)}
    rec = {
        "count": n,
        "lead": lead,
        "lead_ok": lead == lead_expect,
        "chip": chips,
        "chip_ok": chips == [CHIP_NEW],
        "h2": re.findall(r"<h2[^>]*>(.*?)</h2>", main_html(doc)),
        "confirmed_heading": bool(re.search(r'<h2[^>]*>\s*확인된 구장\s*</h2>', doc)),
        "cards": cards,
        "cards_ok": cards == n,
        "source_links_in_cards": len(set(links)),
        "source_rows": [html.unescape(x) for x in re.findall(r'<div class="source-row"><dt>.*?</dt><dd>(.*?)</dd></div>', doc)],
        "old_hits": old_hits,
    }
    ok = rec["lead_ok"] and rec["chip_ok"] and not rec["confirmed_heading"] and rec["cards_ok"] and not old_hits and "2026년 12월 31일 확인" in mv
    ok = ok and rec["source_rows"] == ["각 구장 페이지의 공식 출처 링크", "2026-12-31"]
    rec["ok"] = ok
    details[code_r] = rec
    if not ok:
        detail_bad.append([code_r, rec])
report["details"] = {"regions": details, "bad": detail_bad}
if detail_bad:
    fails.append(f"detail mismatch: {[x[0] for x in detail_bad]}")

# 3b) 지역 목록 /region/
doc = live_docs.get("/region/", "")
mv = visible_text(main_html(doc))
h1 = html.unescape(re.search(r"<h1>(.*?)</h1>", doc).group(1)) if re.search(r"<h1>(.*?)</h1>", doc) else ""
lead_m = re.search(r'<p class="lead">(.*?)</p>', doc, re.S)
lead = html.unescape(lead_m.group(1)).strip() if lead_m else ""
chips = re.findall(r'class="meta-chip[^"]*">(.*?)</span>', doc)
tile_rows = re.findall(
    r'<a class="theme-tile" href="/theme/([a-z-]+)/"><span class="theme-tile__title">(.*?)</span>'
    r'<span class="theme-tile__desc">(.*?)</span><span class="theme-tile__count">(.*?)</span></a>',
    doc,
)
tiles_obs = [{"slug": s, "title": html.unescape(ti), "desc": html.unescape(d), "count": c} for s, ti, d, c in tile_rows]
tiles_expect = [{"slug": s, "title": ti, "desc": d, "count": c} for s, ti, d, c in TILES]
region_tiles = re.findall(r'class="region-tile" href="/region/([a-z]+)/" aria-label="(.*?) · (\d+)곳"', doc)
region_tile_sum = sum(int(x[2]) for x in region_tiles)
notice_m = re.search(r'<div class="notice notice--info"[^>]*>\s*<span>(.*?)</span>', doc, re.S)
notice = visible_text(notice_m.group(1)).strip() if notice_m else ""
old_hits = {o: mv.count(o) for o in OLD_INDEX if mv.count(o)}
old_tile_desc_hits = {d: mv.count(d) for d in OLD_TILE_DESCS if mv.count(d)}
idx = {
    "http": 200 if doc else None,
    "h1": h1,
    "h1_ok": h1 == INDEX_H1,
    "lead": lead,
    "lead_ok": lead == INDEX_LEAD,
    "chips": chips,
    "chip_ok": chips == [CHIP_NEW],
    "tiles": tiles_obs,
    "tiles_ok": tiles_obs == tiles_expect,
    "old_tile_desc_hits": old_tile_desc_hits,
    "region_tiles": len(region_tiles),
    "region_tile_sum": region_tile_sum,
    "region_tiles_ok": len(region_tiles) == 17 and region_tile_sum == 50,
    "cards": main_html(doc).count('class="course-card"'),
    "notice": notice,
    "notice_ok": re.sub(r"\s+", "", INDEX_NOTICE) in re.sub(r"\s+", "", notice) and 'href="/contact.html"' in (notice_m.group(1) if notice_m else ""),
    "old_hits": old_hits,
    "title": html.unescape(re.search(r"<title>(.*?)</title>", doc).group(1)) if re.search(r"<title>(.*?)</title>", doc) else "",
}
idx["ok"] = (
    idx["h1_ok"] and idx["lead_ok"] and idx["chip_ok"] and idx["tiles_ok"] and not old_tile_desc_hits
    and idx["region_tiles_ok"] and idx["cards"] == 50 and idx["notice_ok"] and not old_hits
)
report["index"] = idx
if not idx["ok"]:
    fails.append(f"index mismatch: { {k: idx[k] for k in ('h1_ok','lead_ok','chip_ok','tiles_ok','region_tiles_ok','notice_ok','old_hits','cards')} }")

# 4) 고정 파일 무변경 (dist 해시 대조)
fixed = {}
for name in ["robots.txt", "sitemap.xml", "google86024c57f47f9ef7.html", "CNAME", ".nojekyll"]:
    local = (DIST / name).read_bytes()
    c, b = fetch(cb("/" + name))
    same = hashlib.sha256(local).hexdigest() == hashlib.sha256(b).hexdigest()
    prev = prev_gh_pages_bytes(args.prev_gh_pages, name)
    same_prev = prev is not None and hashlib.sha256(prev).hexdigest() == hashlib.sha256(b).hexdigest()
    fixed[name] = {"http": c, "same": same, "same_prev": same_prev, "sha256": hashlib.sha256(local).hexdigest()}
    if c != 200 or not same or not same_prev:
        fails.append(f"fixed {name} http={c} same={same} same_prev={same_prev}")
report["fixed"] = fixed

# 5) 라이브 Playwright 360×780(2x) 캡처
SHOTS.mkdir(parents=True, exist_ok=True)
pw = {"console_errors": [], "page_errors": [], "http_ge_400": [], "shots": {}, "pages": {}}
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2)
        for path, shot_name in (("/region/", "region-index-m360.png"), ("/region/seoul/", "region-seoul-m360.png")):
            page = ctx.new_page()
            page.on("console", lambda m: pw["console_errors"].append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: pw["page_errors"].append(str(e)))
            page.on("response", lambda r: pw["http_ge_400"].append(f"{r.status} {r.url}") if r.status >= 400 else None)
            resp = page.goto(cb(path), wait_until="load", timeout=30000)
            page.wait_for_timeout(300)
            m = page.evaluate(
                """() => {
                  const vw = window.innerWidth;
                  const docEl = document.documentElement;
                  const h1 = document.querySelector('h1');
                  const hr = h1 ? h1.getBoundingClientRect() : null;
                  const main = document.querySelector('main');
                  return {
                    overflowPx: Math.max(0, Math.max(docEl.scrollWidth, document.body.scrollWidth) - vw),
                    h1Visible: !!(hr && hr.width > 0 && hr.height > 0),
                    h1: h1 ? h1.innerText.replace(/\\u00a0/g, ' ') : null,
                    lead: document.querySelector('.lead') ? document.querySelector('.lead').innerText : null,
                    chips: Array.from(document.querySelectorAll('.page-head .meta-chip')).map(x => x.innerText.trim()),
                    h2: Array.from(document.querySelectorAll('main h2')).map(x => x.innerText.replace(/\\s+/g, ' ').trim()),
                    cards: document.querySelectorAll('.course-card').length,
                    bodyFont: parseFloat(getComputedStyle(document.body).fontSize),
                  };
                }"""
            )
            filters = None
            shot = SHOTS / shot_name
            page.screenshot(path=str(shot))
            pw["shots"][shot_name] = str(shot)
            if path == "/region/":
                filters = {}
                for key in ("free", "monday", "all"):
                    page.click(f'[data-filter="{key}"]')
                    page.wait_for_timeout(80)
                    filters[key] = page.inner_text("[data-finder-count]")
            pw["pages"][path] = {"status": resp.status if resp else None, "metrics": m, "filters": filters}
            if resp is None or resp.status != 200:
                fails.append(f"pw {path} http {resp.status if resp else None}")
            if m["overflowPx"] != 0 or not m["h1Visible"]:
                fails.append(f"pw {path} layout overflow={m['overflowPx']} h1Visible={m['h1Visible']}")
            if path == "/region/":
                if m["h1"] != INDEX_H1 or m["lead"] != INDEX_LEAD or m["chips"] != [CHIP_NEW]:
                    fails.append(f"pw /region/ copy mismatch: {m['h1']} | {m['lead']} | {m['chips']}")
                if filters != {"free": "표시 15곳", "monday": "표시 7곳", "all": "표시 50곳"}:
                    fails.append(f"pw /region/ filter counts {filters}")
            else:
                seoul = details.get("seoul", {})
                if m["h1"] != "서울특별시 파크골프장" or m["lead"] != seoul.get("lead") or m["chips"] != [CHIP_NEW]:
                    fails.append(f"pw /region/seoul/ copy mismatch: {m['h1']} | {m['lead']} | {m['chips']}")
                if m["cards"] != 5:
                    fails.append(f"pw /region/seoul/ cards {m['cards']}")
            page.close()
        ctx.close()
        browser.close()
except Exception as e:  # noqa: BLE001
    pw["error"] = str(e)
    fails.append(f"playwright error: {e}")
if pw["console_errors"] or pw["page_errors"] or pw["http_ge_400"]:
    fails.append(f"pw errors: console={pw['console_errors'][:2]} page={pw['page_errors'][:2]} http={pw['http_ge_400'][:2]}")
report["playwright"] = pw

report["pass"] = len(fails) == 0
QA_DIR.mkdir(parents=True, exist_ok=True)
out = QA_DIR / "live_verify_region_20270101.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: report[k] for k in ["sitemap", "all_urls", "pass", "fails"]}, ensure_ascii=False))
print(json.dumps({k: idx[k] for k in ("h1", "lead", "chips", "tiles_ok", "region_tiles", "region_tile_sum", "cards", "notice", "old_hits", "old_tile_desc_hits", "ok")}, ensure_ascii=False))
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk in ("lead", "chip", "cards", "old_hits", "ok")} for k, v in list(details.items())[:3]}, ensure_ascii=False))
print(json.dumps({k: (v["same"], v["same_prev"]) for k, v in fixed.items()}, ensure_ascii=False))
print(json.dumps(pw["pages"], ensure_ascii=False)[:1200])
print("report:", out)
raise SystemExit(0 if report["pass"] else 1)
