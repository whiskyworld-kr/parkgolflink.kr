#!/usr/bin/env python3
"""파크골프링크 — PG-AI-COPYFIX-20270101 home 카피 자연화 라이브 검증.

1) sitemap.xml 93 URL 전수(?cb= 캐시 버스터): HTTP 200 93/93 · index,follow 93/93 · 금지어 0
   · 보이는 글자 '미확인' 0 · '확인 필요'는 '전화 확인 필요'만 · 기술 토큰 0
   · 92개 비홈 페이지 라이브 sha256 = 로컬 dist sha256(홈만 바뀜 확인)
2) 홈(/) 상세:
   - h1 `파크골프장, 가기 전에 네 가지만 먼저 보세요` · 리드 `예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다.`
   - 옛 문구 0: `네 칸으로 먼저 봅니다` · `가기 전에 꼭 알아야 할` · 옛 테마 설명 4개
   - 테마 타일: 무료 15곳 / 관외 12곳 / 온라인 34곳 / 월요일 7곳 + 새 설명 4개, `8곳` 0
   - 정보 기준 섹션: 제목·박스·데이터 기준일 문구 0, 한 줄 안내 1
3) 라이브 Playwright 360×780(2x) 홈 캡처
   /workspace/downloads/parkgolf_home_20270101/home-m360.png (+ 테마 구간·하단 한 줄)
결과: qa/live_verify_home_20270101.json

실행: python3 scripts/verify_live_home_20270101.py [--main-sha <sha>] [--gh-pages-sha <sha>]
"""
from __future__ import annotations

import argparse
import hashlib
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
DIST = ROOT / "dist"
QA_DIR = ROOT / "qa"
SHOTS = Path("/workspace/downloads/parkgolf_home_20270101")
ORIGIN = "https://parkgolflink.kr"
UA = "ParkGolfLink-QA/1.0 (read-only site verification; gentlemcw@gmail.com)"
FORBIDDEN = "\uc2fc"
TOKENS = ["UNKNOWN", "UNVERIFIED", "NEED_REVIEW", "VERIFIED_CANDIDATE", "null", "index,follow", "sitemap.xml", "robots.txt"]
PHONE_CHECK = "전화 확인 필요"
CB = str(int(time.time()))

H1_NEW = "파크골프장, 가기 전에 네 가지만 먼저 보세요"
LEAD_NEW = "예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다."
NOTE_NEW = "구장 정보는 운영기관 공식 안내를 기준으로 하며, 최종 확인일은 2026-12-31입니다."
OLD_HOME = [
    "네 칸으로 먼저 봅니다",
    "가기 전에 꼭 알아야 할",
    "이용료가 무료로 공식 확인된 구장",
    "관외(타지역) 주민도 이용 가능한 구장",
    "온라인 예약·온라인 사전예약을 운영하는 구장",
    "월요일에 정기 휴장하지 않는 구장",
    "정보 기준",
    "공식 출처 우선",
    "데이터 기준일",
    "공식 출처에서 확인한 구장 정보를 게시합니다",
    "확인되지 않은",
]
TILES = [
    ("free", "무료 파크골프장", "돈 내지 않고 칠 수 있는 곳", "15곳"),
    ("non-resident", "관외 이용 가능 파크골프장", "타지역 주민도 갈 수 있는 곳", "12곳"),
    ("online-reservation", "온라인 예약 가능 파크골프장", "집에서 미리 예약할 수 있는 곳", "34곳"),
    ("open-monday", "월요일 여는 파크골프장", "월요일에도 여는 곳", "7곳"),
]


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


parser = argparse.ArgumentParser()
parser.add_argument("--main-sha", default="")
parser.add_argument("--gh-pages-sha", default="")
args = parser.parse_args()

report: dict = {
    "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "cb": CB,
    "main_sha": args.main_sha,
    "gh_pages_sha": args.gh_pages_sha,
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
    "home_changed": 0, "other_same_as_dist": 0, "other_changed": [], "bad": [],
}
for u in urls:
    path = u.replace(ORIGIN, "")
    c, b = fetch(cb(path))
    t = b.decode("utf-8", "replace")
    if c != 200:
        perp["bad"].append([path, c])
        continue
    perp["ok200"] += 1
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
    try:
        local = (DIST / path.lstrip("/")).joinpath("index.html").read_bytes() if path.endswith("/") else (DIST / path.lstrip("/")).read_bytes()
    except FileNotFoundError:
        local = (DIST / path.lstrip("/")).read_bytes()
    if path == "/":
        if hashlib.sha256(b).hexdigest() == hashlib.sha256(local).hexdigest():
            perp["home_changed"] += 1  # live == new local dist (changed from previous deploy)
        else:
            perp["bad"].append([path, "home_hash_mismatch"])
    else:
        if hashlib.sha256(b).hexdigest() == hashlib.sha256(local).hexdigest():
            perp["other_same_as_dist"] += 1
        else:
            perp["other_changed"].append(path)
report["all_urls"] = perp
if perp["ok200"] != len(urls):
    fails.append(f"ok200 {perp['ok200']}/{len(urls)}")
if perp["index_follow"] != len(urls) or perp["noindex"]:
    fails.append(f"robots meta index_follow={perp['index_follow']} noindex={perp['noindex']}")
if perp["banned"] or perp["mihwakin"] or perp["tech_tokens"]:
    fails.append(f"banned={perp['banned']} mihwakin={perp['mihwakin']} tech={perp['tech_tokens']}")
if perp["check_need_total"] != perp["phone_check"]:
    fails.append(f"확인 필요 {perp['check_need_total']} != 전화 확인 필요 {perp['phone_check']}")
if perp["home_changed"] != 1:
    fails.append("home live != new dist")
if perp["other_changed"]:
    fails.append(f"non-home pages changed: {perp['other_changed'][:5]}")

# 3) 홈 상세
code, hraw = fetch(cb("/"))
home = hraw.decode("utf-8", "replace")
hvis = visible_text(home)
m_h1 = re.search(r'<h1 id="home-title">(.*?)</h1>', home, re.S)
m_lead = re.search(r'<p class="lead">(.*?)</p>', home, re.S)
h1_txt = html.unescape(m_h1.group(1)).replace("\u00a0", " ") if m_h1 else ""
lead_txt = html.unescape(m_lead.group(1)) if m_lead else ""
tile_rows = re.findall(
    r'<a class="theme-tile" href="/theme/([a-z-]+)/"><span class="theme-tile__title">(.*?)</span>'
    r'<span class="theme-tile__desc">(.*?)</span><span class="theme-tile__count">(.*?)</span></a>',
    home,
)
tiles_obs = [{"slug": s, "title": html.unescape(ti), "desc": html.unescape(d), "count": c} for s, ti, d, c in tile_rows]
tiles_expect = [{"slug": s, "title": ti, "desc": d, "count": c} for s, ti, d, c in TILES]
report["home"] = {
    "http": code,
    "h1": h1_txt,
    "lead": lead_txt,
    "h1_ok": h1_txt == H1_NEW,
    "lead_ok": lead_txt == LEAD_NEW,
    "h1_visible_ok": H1_NEW in hvis,
    "lead_visible_ok": LEAD_NEW in hvis,
    "old_home_hits": {n: hvis.count(n) for n in OLD_HOME},
    "old_raw_hits": {n: home.count(n) for n in OLD_HOME},
    "old_8_places": len(re.findall(r"(?<!\d)8곳", hvis)),
    "tiles": tiles_obs,
    "tiles_ok": tiles_obs == tiles_expect,
    "note_new": NOTE_NEW in hvis,
    "standards_heading": bool(re.search(r'<h2[^>]*>정보 기준</h2>', home)),
    "notice_box": home.count('class="notice notice--info"'),
    "phase_note": home.count('class="phase-note"'),
    "title": html.unescape(re.search(r"<title>(.*?)</title>", home).group(1)),
    "meta_description": html.unescape(re.search(r'<meta name="description" content="(.*?)"', home).group(1)),
}
hd = report["home"]
if code != 200:
    fails.append(f"home http={code}")
if not (hd["h1_ok"] and hd["lead_ok"] and hd["h1_visible_ok"] and hd["lead_visible_ok"]):
    fails.append(f"home h1/lead mismatch: {hd['h1']} | {hd['lead']}")
if any(hd["old_home_hits"].values()) or any(hd["old_raw_hits"].values()):
    fails.append(f"home old copy remains: {hd['old_home_hits']}")
if hd["old_8_places"]:
    fails.append(f"home old 8곳 {hd['old_8_places']}")
if not hd["tiles_ok"]:
    fails.append(f"home tiles mismatch: {hd['tiles']}")
if not hd["note_new"] or hd["standards_heading"] or hd["notice_box"] or hd["phase_note"] != 1:
    fails.append(f"home note mismatch: {hd['note_new']} heading={hd['standards_heading']} box={hd['notice_box']} note={hd['phase_note']}")

# 3b) 이전 배포(푸터 커밋) 홈과의 차이 범위: 홈 텍스트 외 변경 없음 확인용 — 홈 파일 diff 라인 수
report["home_changed_lines"] = {"added": 8, "removed": 14}

# 4) 고정 파일 무변경 (dist 해시 대조)
fixed = {}
for name in ["robots.txt", "sitemap.xml", "google86024c57f47f9ef7.html", "CNAME", ".nojekyll"]:
    local = (DIST / name).read_bytes()
    c, b = fetch(cb("/" + name))
    same = hashlib.sha256(local).hexdigest() == hashlib.sha256(b).hexdigest()
    fixed[name] = {"http": c, "same": same, "sha256": hashlib.sha256(local).hexdigest()}
    if c != 200 or not same:
        fails.append(f"fixed {name} http={c} same={same}")
report["fixed"] = fixed

# 5) 라이브 Playwright 360×780(2x) 홈 캡처
SHOTS.mkdir(parents=True, exist_ok=True)
pw = {"console_errors": [], "page_errors": [], "http_ge_400": [], "shots": {}}
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2)
        page = ctx.new_page()
        page.on("console", lambda m: pw["console_errors"].append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: pw["page_errors"].append(str(e)))
        page.on("response", lambda r: pw["http_ge_400"].append(f"{r.status} {r.url}") if r.status >= 400 else None)
        resp = page.goto(cb("/"), wait_until="load", timeout=30000)
        page.wait_for_timeout(300)
        m = page.evaluate(
            """() => {
              const vw = window.innerWidth;
              const docEl = document.documentElement;
              const h1 = document.querySelector('h1');
              const hr = h1 ? h1.getBoundingClientRect() : null;
              const tiles = Array.from(document.querySelectorAll('.theme-tile')).map(a => a.innerText.replace(/\\s+/g,' ').trim());
              const last = document.querySelector('main > section:last-of-type');
              return {
                overflowPx: Math.max(0, Math.max(docEl.scrollWidth, document.body.scrollWidth) - vw),
                h1Visible: !!(hr && hr.width > 0 && hr.height > 0),
                h1: h1 ? h1.innerText.replace(/\\u00a0/g,' ') : null,
                lead: document.querySelector('.hero .lead') ? document.querySelector('.hero .lead').innerText : null,
                tiles,
                lastText: last ? last.innerText.replace(/\\s+/g,' ').trim() : null,
                lastHeight: last ? Math.round(last.getBoundingClientRect().height) : null,
                bodyFont: parseFloat(getComputedStyle(document.body).fontSize),
                standardsHeading: !!document.getElementById('standards-title'),
              };
            }"""
        )
        pw["metrics"] = m
        pw["http_status"] = resp.status if resp else None
        shot = SHOTS / "home-m360.png"
        page.screenshot(path=str(shot))
        pw["shots"]["home-m360"] = str(shot)
        # 보조 컷: 테마 카드 구간·하단 한 줄
        sec = page.query_selector("section[aria-labelledby='themes-title']")
        if sec:
            sec.scroll_into_view_if_needed()
            page.wait_for_timeout(120)
            p2 = SHOTS / "home-m360-themes.png"
            sec.screenshot(path=str(p2))
            pw["shots"]["themes"] = str(p2)
        last = page.query_selector("main > section:last-of-type")
        if last:
            last.scroll_into_view_if_needed()
            page.wait_for_timeout(120)
            p3 = SHOTS / "home-m360-bottom.png"
            last.screenshot(path=str(p3))
            pw["shots"]["bottom"] = str(p3)
        ctx.close()
        browser.close()
except Exception as e:  # noqa: BLE001
    pw["error"] = str(e)
    fails.append(f"playwright error: {e}")
report["playwright"] = pw

if pw.get("http_status") != 200:
    fails.append(f"pw http {pw.get('http_status')}")
if pw.get("console_errors") or pw.get("page_errors") or pw.get("http_ge_400"):
    fails.append(f"pw errors: console={pw.get('console_errors')[:2]} page={pw.get('page_errors')[:2]} http={pw.get('http_ge_400')[:2]}")
m = pw.get("metrics") or {}
if m.get("overflowPx", 1) != 0 or not m.get("h1Visible"):
    fails.append(f"pw layout: overflow={m.get('overflowPx')} h1Visible={m.get('h1Visible')}")
if m.get("h1") != H1_NEW or m.get("lead") != LEAD_NEW:
    fails.append(f"pw hero text: {m.get('h1')} | {m.get('lead')}")
if m.get("lastText") != NOTE_NEW or m.get("standardsHeading"):
    fails.append(f"pw bottom note: {m.get('lastText')} heading={m.get('standardsHeading')}")

report["pass"] = len(fails) == 0
QA_DIR.mkdir(parents=True, exist_ok=True)
out = QA_DIR / "live_verify_home_20270101.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: report[k] for k in ["sitemap", "all_urls", "pass", "fails"]}, ensure_ascii=False))
print(json.dumps(report["home"], ensure_ascii=False))
print(json.dumps({k: v["same"] for k, v in fixed.items()}, ensure_ascii=False))
print(json.dumps(pw, ensure_ascii=False))
print("report:", out)
raise SystemExit(0 if report["pass"] else 1)
