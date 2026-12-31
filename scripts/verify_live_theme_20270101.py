#!/usr/bin/env python3
"""파크골프링크 — PG-AI-COPYFIX-20270101 theme 카피 자연화 라이브 검증.

1) sitemap.xml 93 URL 전수(?cb= 캐시 버스터): HTTP 200 93/93 · index,follow 93/93 · 금지어 0
   · 보이는 글자 '미확인' 0 · '확인 필요'는 '전화 확인 필요'만 · 기술 토큰 0
   · 테마 4페이지 라이브 sha256 = 로컬 dist sha256
   · 비theme 89페이지 라이브 sha256 = 직전 배포(gh-pages a19ab47) 내용과 동일(무변경)
2) 테마 4페이지(/theme/{free,non-resident,online-reservation,open-monday}/):
   - 리드 `…파크골프장 N곳입니다. …` (N = 실제 카드 수 15/12/34/7) · 상단 칩 `2026년 12월 31일 확인` 1개
   - 카드 수 = N · 구장 링크 보존 · 출처 행 `각 구장 페이지의 공식 출처 링크` · `2026-12-31`
   - 분류 메모·옛 문구 0(무료 구장 기준·관외 이용 기준·온라인 예약 기준·월요일 운영 기준·
     이 목록에서 뺐습니다·포함했습니다·확인된 구장 소제목·데이터 기준일·최종 확인일: 2026-12-31·총 N곳)
   - 주의 문구 1회(요금과 예약 방법은 바뀔 수 있습니다…), 그 외 '확인하세요' 0
   - /theme/free/: 무료 시범 운영 상자(당정근린공원 2027-02-28까지·정식 운영 2027-05-01 예정), 당정 카드 포함
   - /theme/non-resident/·/theme/online-reservation/: 안내 상자 0
   - /theme/open-monday/: 카드 7장·아라동 카드 0·'방문 전 전화 확인' 상자(아라동·064-746-1774)·
     '월요일 일부만 쉬는 곳' 상자(심학산·성남시)
3) 고정 파일(robots.txt·sitemap.xml·인증파일·CNAME·.nojekyll) 해시 dist·직전 배포와 동일
4) 라이브 Playwright 360×780(2x): 4페이지 overflow 0px · console 0 · h1·칩 확인, 캡처 2장
   /workspace/downloads/parkgolf_theme_20270101/theme-free-m360.png · theme-monday-m360.png
결과: qa/live_verify_theme_20270101.json

실행: python3 scripts/verify_live_theme_20270101.py [--main-sha <sha>] [--gh-pages-sha <sha>] [--prev-gh-pages <sha>]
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
SHOTS = Path("/workspace/downloads/parkgolf_theme_20270101")
ORIGIN = "https://parkgolflink.kr"
UA = "ParkGolfLink-QA/1.0 (read-only site verification; gentlemcw@gmail.com)"
FORBIDDEN = "\uc2fc"
TOKENS = ["UNKNOWN", "UNVERIFIED", "NEED_REVIEW", "VERIFIED_CANDIDATE", "null", "index,follow", "sitemap.xml", "robots.txt"]
PHONE_CHECK = "전화 확인 필요"
CB = str(int(time.time()))

CHIP_NEW = "2026년 12월 31일 확인"
CAUTION = "요금과 예약 방법은 바뀔 수 있습니다. 가기 전에 구장 안내를 확인해 주세요."
OLD_PHRASES = [
    "무료 구장 기준", "관외 이용 기준", "온라인 예약 기준", "월요일 운영 기준",
    "분류했습니다", "분류해", "이 목록에서 뺐습니다", "이 목록에서 제외", "포함했습니다",
    "데이터 기준일", "최종 확인일: 2026-12-31", "(공식 출처 확인)", "참조 (",
    "총 15곳", "총 12곳", "총 34곳", "총 7곳",
    "무료로 확인된 구장", "관외 이용 '가능'으로 확인된 구장", "온라인 예약으로 확인된 구장", "월요일 정상 운영으로 확인된 구장",
    "단정하지 않고", "확정하지 않았", "방문 전 운영기관에 문의", "월요일 운영을 확인하지 못한 구장",
    "무료 여부와 이용 조건은", "공휴일·기상악화·잔디 생육기간에는 쉴 수 있습니다",
]

THEMES = [
    {
        "slug": "free",
        "count": 15,
        "h1": "무료 파크골프장",
        "lead": "이용료가 무료인 파크골프장 15곳입니다. 예약 방법, 관외 이용 여부, 홀 수, 주소를 구장마다 정리했습니다.",
        "notes": ["무료 시범 운영"],
    },
    {
        "slug": "non-resident",
        "count": 12,
        "h1": "관외 이용 가능 파크골프장",
        "lead": "거주 지역과 상관없이 이용할 수 있는 파크골프장 12곳입니다. 구장마다 온라인 예약이나 신분증 확인 같은 조건이 다릅니다.",
        "notes": [],
    },
    {
        "slug": "online-reservation",
        "count": 34,
        "h1": "온라인 예약 가능 파크골프장",
        "lead": "온라인 예약이나 온라인 사전예약(추첨 포함)으로 접수하는 파크골프장 34곳입니다. 회원가입, 관내 주민 한정, 시간대별 인원 제한 같은 조건이 구장마다 다릅니다.",
        "notes": [],
    },
    {
        "slug": "open-monday",
        "count": 7,
        "h1": "월요일 여는 파크골프장",
        "lead": "월요일에 문을 여는 파크골프장 7곳입니다. 정기 휴장일이 화요일·수요일이거나 따로 정한 휴장일이 없는 곳입니다. 월요일이 공휴일이면 다음 날 쉬는 구장(서울 월드컵공원 등)이 있고, 겨울이나 잔디 생육기간에는 운영시간이 줄거나 쉴 수 있습니다.",
        "notes": ["방문 전 전화 확인", "월요일 일부만 쉬는 곳"],
    },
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
    return re.sub(r"\s+", " ", t).strip()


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
parser.add_argument("--prev-gh-pages", default="a19ab47")
args = parser.parse_args()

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
theme_prefixes = tuple(f"/theme/{t['slug']}/" for t in THEMES)
perp = {
    "ok200": 0, "index_follow": 0, "noindex": 0, "banned": 0, "mihwakin": 0,
    "check_need_total": 0, "phone_check": 0, "tech_tokens": 0,
    "theme_same_as_dist": 0, "theme_bad": [], "non_theme_same_as_dist": 0, "non_theme_bad": [],
    "non_theme_same_as_prev": 0, "non_theme_changed_since_prev": [],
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
    is_theme = path in theme_prefixes
    same_dist = hashlib.sha256(b).hexdigest() == hashlib.sha256(local).hexdigest()
    if is_theme:
        if same_dist:
            perp["theme_same_as_dist"] += 1
        else:
            perp["theme_bad"].append(path)
    else:
        if same_dist:
            perp["non_theme_same_as_dist"] += 1
        else:
            perp["non_theme_bad"].append(path)
        prev = prev_gh_pages_bytes(args.prev_gh_pages, rel)
        if prev is not None and hashlib.sha256(prev).hexdigest() == hashlib.sha256(b).hexdigest():
            perp["non_theme_same_as_prev"] += 1
        else:
            perp["non_theme_changed_since_prev"].append(path)
report["all_urls"] = perp
if perp["ok200"] != len(urls):
    fails.append(f"ok200 {perp['ok200']}/{len(urls)}")
if perp["index_follow"] != len(urls) or perp["noindex"]:
    fails.append(f"robots meta index_follow={perp['index_follow']} noindex={perp['noindex']}")
if perp["banned"] or perp["mihwakin"] or perp["tech_tokens"]:
    fails.append(f"banned={perp['banned']} mihwakin={perp['mihwakin']} tech={perp['tech_tokens']}")
if perp["check_need_total"] != perp["phone_check"]:
    fails.append(f"확인 필요 {perp['check_need_total']} != 전화 확인 필요 {perp['phone_check']}")
if perp["theme_same_as_dist"] != 4:
    fails.append(f"theme live != dist {perp['theme_same_as_dist']}/4 bad={perp['theme_bad'][:5]}")
if perp["non_theme_same_as_dist"] != 89:
    fails.append(f"non-theme live != dist {perp['non_theme_same_as_dist']}/89 bad={perp['non_theme_bad'][:5]}")
if perp["non_theme_same_as_prev"] != 89:
    fails.append(f"non-theme changed since prev: {perp['non_theme_changed_since_prev'][:5]}")

# 3) 테마 4페이지
details: dict = {}
theme_bad = []
for t in THEMES:
    slug = t["slug"]
    path = f"/theme/{slug}/"
    doc = live_docs.get(path, "")
    if not doc:
        theme_bad.append([slug, "missing"])
        continue
    mh = main_html(doc)
    mv = visible_text(mh)
    h1 = html.unescape(re.search(r"<h1>(.*?)</h1>", doc).group(1)) if re.search(r"<h1>(.*?)</h1>", doc) else ""
    lead_m = re.search(r'<p class="lead">(.*?)</p>', doc, re.S)
    lead = html.unescape(lead_m.group(1)).strip() if lead_m else ""
    chips = re.findall(r'class="meta-chip[^"]*">(.*?)</span>', doc)
    cards = mh.count('class="course-card"')
    links = re.findall(r'<a class="course-card" href="(/course/[^"]+)"', mh)
    labels = [html.unescape(x) for x in re.findall(r'<p class="note-box__label">(.*?)</p>', mh)]
    h2s = [html.unescape(x) for x in re.findall(r"<h2[^>]*>(.*?)</h2>", mh)]
    source_rows = [html.unescape(x) for x in re.findall(r'<div class="source-row"><dt>.*?</dt><dd>(.*?)</dd></div>', doc)]
    old_hits = {o: mv.count(o) for o in OLD_PHRASES if mv.count(o)}
    rec = {
        "h1": h1,
        "h1_ok": h1 == t["h1"],
        "lead": lead,
        "lead_ok": lead == t["lead"],
        "chips": chips,
        "chip_ok": chips == [CHIP_NEW],
        "cards": cards,
        "cards_ok": cards == t["count"],
        "course_links": len(set(links)),
        "note_labels": labels,
        "note_labels_ok": labels == t["notes"],
        "h2": h2s,
        "source_rows": source_rows,
        "source_rows_ok": source_rows == ["각 구장 페이지의 공식 출처 링크", "2026-12-31"],
        "caution_count": mv.count(CAUTION),
        "caution_ok": mv.count(CAUTION) == 1,
        "check_please_count": mv.count("확인해 주세요"),
        "check_haseyo_count": mv.count("확인하세요"),
        "old_hits": old_hits,
        "title": html.unescape(re.search(r"<title>(.*?)</title>", doc).group(1)) if re.search(r"<title>(.*?)</title>", doc) else "",
    }
    if slug == "free":
        rec["dangjeong_card"] = "/course/gyeonggi/gyeonggi-dangjeong-parkgolf/" in links
        rec["dangjeong_note"] = all(x in mv for x in (
            "당정근린공원 파크골프장(하남)", "2027년 2월 28일까지 무료 시범 운영", "정식 운영은 2027년 5월 1일 예정입니다",
        ))
        rec["content_ok"] = rec["dangjeong_card"] and rec["dangjeong_note"]
    elif slug == "open-monday":
        aradong_card = "/course/jeju/jeju-aradong-parkgolf/" in links
        rec["aradong_card"] = aradong_card
        rec["phone_note"] = all(x in mv for x in ("방문 전 전화 확인", "아라동파크골프장", "064-746-1774", "화요일 휴장으로 안내되어 있습니다"))
        rec["partial_note"] = all(x in mv for x in (
            "월요일 일부만 쉬는 곳", "심학산 파크골프장", "성남시파크골프장", "일부 구장이나 일부 주에만 쉽습니다",
            "매월 둘째·넷째 월요일", "A코스 1·3주 월요일",
        ))
        rec["check_please_ok"] = rec["check_please_count"] == 2  # 공통 안내 1 + 아라동 전화 확인 1
        rec["content_ok"] = (not aradong_card) and rec["phone_note"] and rec["partial_note"] and rec["check_please_ok"]
    else:
        rec["check_please_ok"] = rec["check_please_count"] == 1
        rec["content_ok"] = rec["check_please_ok"]
    rec["ok"] = (
        rec["h1_ok"] and rec["lead_ok"] and rec["chip_ok"] and rec["cards_ok"] and rec["note_labels_ok"]
        and rec["source_rows_ok"] and rec["caution_ok"] and rec["check_haseyo_count"] == 0
        and not old_hits and rec["content_ok"]
    )
    details[slug] = rec
    if not rec["ok"]:
        theme_bad.append([slug, rec])
report["themes"] = {"pages": details, "bad": theme_bad}
if theme_bad:
    fails.append(f"theme mismatch: {[x[0] for x in theme_bad]}")

# 4) 고정 파일 무변경 (dist 해시 대조 + 직전 배포 대조)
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

# 5) 라이브 Playwright 360×780(2x)
SHOTS.mkdir(parents=True, exist_ok=True)
pw: dict = {"console_errors": [], "page_errors": [], "http_ge_400": [], "shots": {}, "pages": {}}
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2)
        for t in THEMES:
            slug = t["slug"]
            path = f"/theme/{slug}/"
            shot_name = {"free": "theme-free-m360.png", "open-monday": "theme-monday-m360.png"}.get(slug)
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
                  return {
                    overflowPx: Math.max(0, Math.max(docEl.scrollWidth, document.body.scrollWidth) - vw),
                    h1Visible: !!(hr && hr.width > 0 && hr.height > 0),
                    h1: h1 ? h1.innerText.replace(/\\u00a0/g, ' ') : null,
                    lead: document.querySelector('.lead') ? document.querySelector('.lead').innerText.replace(/\\s+/g, ' ').trim() : null,
                    chips: Array.from(document.querySelectorAll('.page-head .meta-chip')).map(x => x.innerText.trim()),
                    h2: Array.from(document.querySelectorAll('main h2')).map(x => x.innerText.replace(/\\s+/g, ' ').trim()),
                    noteLabels: Array.from(document.querySelectorAll('.note-box__label')).map(x => x.innerText.trim()),
                    cards: document.querySelectorAll('.course-card').length,
                    bodyFont: parseFloat(getComputedStyle(document.body).fontSize),
                    mainText: document.querySelector('main') ? document.querySelector('main').innerText : '',
                  };
                }"""
            )
            shot = None
            if shot_name:
                shot = SHOTS / shot_name
                page.screenshot(path=str(shot))
                pw["shots"][shot_name] = str(shot)
            pw["pages"][path] = {"status": resp.status if resp else None, "metrics": {k: v for k, v in m.items() if k != "mainText"}}
            if resp is None or resp.status != 200:
                fails.append(f"pw {path} http {resp.status if resp else None}")
            if m["overflowPx"] != 0 or not m["h1Visible"]:
                fails.append(f"pw {path} layout overflow={m['overflowPx']} h1Visible={m['h1Visible']}")
            if m["h1"] != t["h1"] or m["lead"] != t["lead"] or m["chips"] != [CHIP_NEW]:
                fails.append(f"pw {path} copy mismatch: {m['h1']} | {m['lead']} | {m['chips']}")
            if m["cards"] != t["count"] or m["noteLabels"] != t["notes"]:
                fails.append(f"pw {path} cards/notes mismatch: {m['cards']} | {m['noteLabels']}")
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
out = QA_DIR / "live_verify_theme_20270101.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: report[k] for k in ["sitemap", "all_urls", "pass", "fails"]}, ensure_ascii=False))
for slug, rec in details.items():
    print(json.dumps({k: rec[k] for k in ("h1", "chips", "cards", "note_labels", "caution_count", "check_please_count", "check_haseyo_count", "old_hits", "source_rows", "ok")}, ensure_ascii=False))
print(json.dumps({k: (v["same"], v["same_prev"]) for k, v in fixed.items()}, ensure_ascii=False))
print(json.dumps({k: v["metrics"] for k, v in pw["pages"].items()}, ensure_ascii=False)[:1400])
print("report:", out)
raise SystemExit(0 if report["pass"] else 1)
