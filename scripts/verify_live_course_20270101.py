#!/usr/bin/env python3
"""파크골프링크 — PG-AI-COPYFIX-20270101 course_detail 카피 자연화 라이브 검증.

1) sitemap.xml 93 URL 전수(?cb= 캐시 버스터): HTTP 200 93/93 · index,follow 93/93 · 금지어 0
   · 보이는 글자 '미확인' 0 · '확인 필요'는 '전화 확인 필요'만 · 기술 토큰 0
   · 구장 상세 50페이지 라이브 sha256 = 로컬 dist sha256
   · 비course 43페이지 라이브 sha256 = 직전 배포(gh-pages 8183f42) 내용과 동일(무변경)
2) 구장 상세 50페이지:
   - 상단 칩 `2026년 12월 31일 확인` 1개 · '최종 확인일:' 0 · '데이터 기준일' 0
   - 요약 제목 `예약·요금 한눈에` · 라벨 예약/타지역 주민/이용료/홀 수 · 4칸
   - 옛 라벨·문구 0(4칸 요약·예약 가능 여부·관외 이용 가능·이용료·무료 여부·홀 수·규모·
     휴장일 · 월요일·방문 전 확인 상투 문장·'일부 항목은 공식 출처에서…'·'명시되지 않음'·
     '관외(타지역)'·'총 N홀'·'운영기관에 전화로 문의해 주세요'·'(공식 출처 확인)')
   - 대표전화 줄에 번호·기관명이 붙어 나오는 곳 0(전수) · '·' 구분자 확인(월드컵·양평 등)
   - 출처 슬롯 한 줄 안내 1회 · 안내띠(notice_banner) 보유 구장 수 일치
3) 고유 정보 보존: 당정근린공원(화·목·토·부별 시간·휴장일·주차·2027-02-28 무료 시범·정식 운영 안내),
   아라동(064-746-1774·전화 확인 안내), 충북(요금표·운영수칙), 양평(요금표·구장별 홀·밴드 안내),
   동락(예약 규칙·요금표·취소·코스), 월드컵(서부공원여가센터 전화 분리), 불로(자연어 휴장 안내)
4) 고정 파일(robots.txt·sitemap.xml·인증파일·CNAME·.nojekyll) 해시 dist·직전 배포와 동일
5) 라이브 Playwright 360×780(2x): 월드컵·당정 overflow 0px · console 0 · h1·칩 확인, 캡처 2장
   /workspace/downloads/parkgolf_course_20270101/course-worldcup-m360.png · course-dangjeong-m360.png
결과: qa/live_verify_course_20270101.json

실행: python3 scripts/verify_live_course_20270101.py [--main-sha <sha>] [--gh-pages-sha <sha>] [--prev-gh-pages <sha>]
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
SHOTS = Path("/workspace/downloads/parkgolf_course_20270101")
ORIGIN = "https://parkgolflink.kr"
UA = "ParkGolfLink-QA/1.0 (read-only site verification; gentlemcw@gmail.com)"
FORBIDDEN = "\uc2fc"
TOKENS = ["UNKNOWN", "UNVERIFIED", "NEED_REVIEW", "VERIFIED_CANDIDATE", "null", "index,follow", "sitemap.xml", "robots.txt"]
PHONE_CHECK = "전화 확인 필요"
CB = str(int(time.time()))

CHIP_NEW = "2026년 12월 31일 확인"
CAUTION = "요금과 예약 방법은 바뀔 수 있습니다. 가기 전에 구장 안내를 확인해 주세요."
LABELS = ["예약", "타지역 주민", "이용료", "홀 수"]
OLD_COURSE_PHRASES = [
    "4칸 요약", "예약 가능 여부", "관외 이용 가능", "이용료·무료 여부", "홀 수·규모",
    "휴장일 · 월요일", "최종 확인일:", "데이터 기준일", "공식 출처 확인 구장", "(공식 출처 확인)",
    "최종 확인일 2026-12-31 · 공식 출처:", "공식 출처 확인 · 2026-12-31", "출처 정보 보기",
    "방문 전 아래 공식 출처에서 최신 안내를 확인하세요", "일부 항목은 공식 출처에서 확인되지 않아",
    "공식 출처에 이용요금이 명시되지 않음", "관외(타지역)", "운영기관에 전화로 문의해 주세요",
    "— 조건은 공식 안내 확인", "적혀 있습니다",
]
PHONE_GLUED_RE = re.compile(r"-\d{4}[가-힣]|[가-힣]\d{2,4}-\d{3,4}")
TOTAL_HOLES_RE = re.compile(r"총 \d+홀")
DETAIL_SPECIAL = {
    "/course/chungbuk/chungbuk-provincial-parkgolf/",
    "/course/gyeonggi/yangpyeong/",
    "/course/gyeongbuk/gumi-dongnak/",
    "/course/gyeonggi/gyeonggi-dangjeong-parkgolf/",
}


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
parser.add_argument("--prev-gh-pages", default="8183f42")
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
courses_data = json.loads((ROOT / "data" / "courses.json").read_text(encoding="utf-8"))["courses"]
verified = [c for c in courses_data if c.get("status") == "VERIFIED"]
expected_course_paths = {f"/course/{c['region']}/{c['slug']}/" for c in verified}
notice_paths = {f"/course/{c['region']}/{c['slug']}/" for c in verified if c.get("notice_banner")}

perp = {
    "ok200": 0, "index_follow": 0, "noindex": 0, "banned": 0, "mihwakin": 0,
    "check_need_total": 0, "phone_check": 0, "tech_tokens": 0,
    "course_same_as_dist": 0, "course_bad": [], "non_course_same_as_dist": 0, "non_course_bad": [],
    "non_course_same_as_prev": 0, "non_course_changed_since_prev": [], "bad": [],
}
live_docs: dict[str, str] = {}
live_bytes: dict[str, bytes] = {}
for u in urls:
    path = u.replace(ORIGIN, "")
    c, b = fetch(cb(path))
    t = b.decode("utf-8", "replace")
    if c != 200:
        perp["bad"].append([path, c])
        continue
    perp["ok200"] += 1
    live_docs[path] = t
    live_bytes[path] = b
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
    same_dist = hashlib.sha256(b).hexdigest() == hashlib.sha256(local).hexdigest()
    if path in expected_course_paths:
        if same_dist:
            perp["course_same_as_dist"] += 1
        else:
            perp["course_bad"].append(path)
    else:
        if same_dist:
            perp["non_course_same_as_dist"] += 1
        else:
            perp["non_course_bad"].append(path)
        prev = prev_gh_pages_bytes(args.prev_gh_pages, rel)
        if prev is not None and hashlib.sha256(prev).hexdigest() == hashlib.sha256(b).hexdigest():
            perp["non_course_same_as_prev"] += 1
        else:
            perp["non_course_changed_since_prev"].append(path)
report["all_urls"] = perp
if perp["ok200"] != len(urls):
    fails.append(f"ok200 {perp['ok200']}/{len(urls)}")
if perp["index_follow"] != len(urls) or perp["noindex"]:
    fails.append(f"robots meta index_follow={perp['index_follow']} noindex={perp['noindex']}")
if perp["banned"] or perp["mihwakin"] or perp["tech_tokens"]:
    fails.append(f"banned={perp['banned']} mihwakin={perp['mihwakin']} tech={perp['tech_tokens']}")
if perp["check_need_total"] != perp["phone_check"]:
    fails.append(f"확인 필요 {perp['check_need_total']} != 전화 확인 필요 {perp['phone_check']}")
if perp["course_same_as_dist"] != 50:
    fails.append(f"course live != dist {perp['course_same_as_dist']}/50 bad={perp['course_bad'][:5]}")
if perp["non_course_same_as_dist"] != 43:
    fails.append(f"non-course live != dist {perp['non_course_same_as_dist']}/43 bad={perp['non_course_bad'][:5]}")
if perp["non_course_same_as_prev"] != 43:
    fails.append(f"non-course changed since prev: {perp['non_course_changed_since_prev'][:5]}")

# 3) 구장 상세 50페이지 전수
courses: dict = {}
course_bad = []
notice_live = 0
old_agg: dict[str, int] = {}
glued_pages = []
detail_pages = []
for path in sorted(expected_course_paths):
    doc = live_docs.get(path, "")
    if not doc:
        course_bad.append([path, "missing"])
        continue
    mh = main_html(doc)
    mv = visible_text(mh)
    h1 = html.unescape(re.search(r"<h1>(.*?)</h1>", doc).group(1)) if re.search(r"<h1>(.*?)</h1>", doc) else ""
    chips = [html.unescape(x) for x in re.findall(r'class="meta-chip[^"]*">(.*?)</span>', doc)]
    verified_chips = [x for x in chips if "확인" in x]
    labels = re.findall(r'<dt class="sum-cell__label">(.*?)</dt>', mh)
    sum_cells = mh.count('class="sum-cell ')
    info_dts = re.findall(r"<dt>(.*?)</dt>", mh)
    phone_m = re.search(r"<dt>대표전화</dt><dd>(.*?)</dd></div>", mh, re.S)
    phone_text = html.unescape(re.sub(r"<[^>]+>", "", phone_m.group(1))) if phone_m else ""
    glued = bool(PHONE_GLUED_RE.search(phone_text))
    if glued:
        glued_pages.append(path)
    old_hits = {o: mv.count(o) for o in OLD_COURSE_PHRASES if mv.count(o)}
    old_hits["총N홀"] = len(TOTAL_HOLES_RE.findall(mv)) or 0
    old_hits = {k: v for k, v in old_hits.items() if v}
    for k, v in old_hits.items():
        old_agg[k] = old_agg.get(k, 0) + v
    has_notice = 'class="notice-banner"' in mh
    if has_notice:
        notice_live += 1
    has_detail = '<div class="detail">' in mh
    if has_detail:
        detail_pages.append(path)
    caution_count = mv.count(CAUTION)
    title = html.unescape(re.search(r"<title>(.*?)</title>", doc).group(1)) if re.search(r"<title>(.*?)</title>", doc) else ""
    desc_m = re.search(r'<meta name="description" content="([^"]*)"', doc)
    desc = html.unescape(desc_m.group(1)) if desc_m else ""
    rec = {
        "h1": h1,
        "title_ok": ("한눈에" in title) and ("4칸 요약" not in title),
        "desc_ok": ("공식 출처 확인 정보" not in desc) and ("쉬는 날" in desc),
        "chips": verified_chips,
        "chip_ok": verified_chips == [CHIP_NEW],
        "labels": labels,
        "labels_ok": labels == LABELS,
        "sum_cells": sum_cells,
        "sum_cells_ok": sum_cells == 4,
        "summary_title_ok": '<h2 class="summary-card__title" id="summary-title">예약·요금 한눈에</h2>' in mh,
        "info_dts": info_dts,
        "info_dt_ok": ("쉬는 날" in info_dts) and ("휴장일 · 월요일" not in info_dts),
        "phone_text": phone_text,
        "phone_glued": glued,
        "notice": has_notice,
        "detail": has_detail,
        "caution_count": caution_count,
        "caution_ok": caution_count == 1,
        "old_hits": old_hits,
        "source_note_ok": "요금과 예약 방법은 바뀔 수 있습니다. 가기 전에 구장 안내를 확인해 주세요." in mv,
    }
    rec["ok"] = (
        rec["title_ok"] and rec["desc_ok"] and rec["chip_ok"] and rec["labels_ok"] and rec["sum_cells_ok"]
        and rec["summary_title_ok"] and rec["info_dt_ok"] and (not rec["phone_glued"]) and rec["caution_ok"]
        and rec["source_note_ok"] and not old_hits
    )
    courses[path] = rec
    if not rec["ok"]:
        course_bad.append([path, rec])

# 3-1) 고유 정보 보존 스폿 체크
spots: dict = {}
def spot(name: str, path: str, must: list[str], must_not: list[str] | None = None) -> None:
    mv = visible_text(main_html(live_docs.get(path, "")))
    raw = live_docs.get(path, "")
    missing = [x for x in must if x not in mv]
    present_bad = [x for x in (must_not or []) if x in mv]
    spots[name] = {"path": path, "missing": missing, "present_bad": present_bad, "ok": not missing and not present_bad}
    if missing or present_bad:
        fails.append(f"spot {name}: missing={missing} bad={present_bad}")

spot(
    "dangjeong",
    "/course/gyeonggi/gyeonggi-dangjeong-parkgolf/",
    [
        "화·목·토", "이용요일 — 화·목·토 (공휴일 정상운영)", "5~11월 — 1부 07:00~08:50", "12~2월 — 1부 08:00~09:50",
        "매주 월요일 정기 휴장", "3월~4월 잔디 생육기간 휴장", "미사 경정공원 P4주차장(하남시 미사동 15) 이용",
        "2027년 2월 28일까지 무료 시범 운영", "무료 시범 운영 (2027년 2월 28일까지)",
        "정식 운영은 2027년 5월 1일 예정이며, 정식 운영 요금은 운영기관에 전화로 확인해 주세요",
        "031-790-6144", "하남도시공사 홈페이지 사전예약", "18홀",
    ],
    ["월요일 휴장", "총 18홀"],
)
spot(
    "aradong",
    "/course/jeju/jeju-aradong-parkgolf/",
    [
        "064-746-1774", "3월~4월 휴장", "방문 전 전화로 확인해 주세요",
        "예약 방법은 전화로 확인해 주세요", "타지역 주민 이용 가능 여부는 전화로 확인해 주세요",
        "요금은 전화로 확인해 주세요", "18홀",
    ],
)
spot(
    "worldcup",
    "/course/seoul/seoul-worldcup-park-parkgolf/",
    [
        "· 서부공원여가센터 02-300-5576", "02-304-3212", "65세 이상 50% 할인",
        "성인 18홀 1회 4,000원(2회 8,000원), 65세 이상·장애인·국가유공자 등 50% 할인",
        "제1구장 08:50~17:10(동절기 12~3월 휴장)", "노을공원 주차장 이용", "매주 월요일(월요일이 공휴일인 경우 다음 날)",
    ],
    ["총 36홀", "서부공원여가센터02", "3212서부"],
)
spot(
    "chungbuk",
    "/course/chungbuk/chungbuk-provincial-parkgolf/",
    [
        "충청북도 도립파크골프장 이용요금 (충청북도 공식 안내)", "면적 — 70,722㎡", "편의시설 — 클럽하우스(60평), 관리동(24평), 화장실 2개동",
        "운영수칙", "온라인 사전예약 후 현장에서 카드로 결제합니다", "65세 이상, 유공자 등은 50% 감면됩니다",
        "· 행정문의(충청북도 체육진흥과) 043-220-3883", "043-213-2573~2574",
    ],
    ["예약 방식 — ", "홀 수 — "],
)
spot(
    "yangpyeong",
    "/course/gyeonggi/yangpyeong/",
    [
        "양평파크골프장 사용료 (양평군청 공식 안내)", "파크골프 1구장 — 36홀", "파크골프 2구장 — 27홀",
        "장애인 파크골프장 — 18홀 (합계 81홀)", "네이버 밴드", "월요일 운영",
        "· 매표소 031-773-3052", "· 예약문의 031-770-2947", "031-770-2946",
        "양평군민은 현장 매표소에서 이용권을 구매하고",
    ],
    ["요금표는 양평군청 공식 안내(페이지 최종 수정일 2026-06-17) 기준입니다", "예약 문의 — 031-770-2947"],
)
spot(
    "gumi_dongnak",
    "/course/gyeongbuk/gumi-dongnak/",
    [
        "동락파크골프장 이용요금 (구미시 통합예약 시설 안내)", "관외 예약 오픈 — 매주 월요일 09:00",
        "예약 가능 기간 — 이용일 1일 전까지", "이용 정원 — 4명", "취소",
        "이용 시간 전까지 취소할 수 있습니다", "코스 — A~D코스 (36홀)",
        "현금영수증을 내면 사전 예약 없이 입장할 수 있습니다", "월요일 운영",
    ],
    ["적혀 있습니다", "정리했습니다"],
)
spot(
    "bullo",
    "/course/daegu/daegu-bullo-parkgolf/",
    [
        "정기 휴장일은 대구광역시의회 연구보고서에 없으니 방문 전 전화로 확인해 주세요",
        "요금은 전화로 확인해 주세요", "타지역 주민 이용 가능 여부는 전화로 확인해 주세요", "27홀",
    ],
    ["명시되지 않", "공식 출처에"],
)
report["spots"] = spots
report["courses"] = {
    "pages": len(courses),
    "notice_live": notice_live,
    "notice_expected": len(notice_paths),
    "detail_pages": sorted(detail_pages),
    "detail_expected": sorted(DETAIL_SPECIAL),
    "old_hits_total": old_agg,
    "phone_glued_pages": glued_pages,
    "bad": [[p, r] for p, r in course_bad],
}
if len(courses) != 50:
    fails.append(f"course pages checked {len(courses)}/50")
if course_bad:
    fails.append(f"course page checks failed: {[x[0] for x in course_bad][:5]}")
if old_agg:
    fails.append(f"old phrases remain: {old_agg}")
if glued_pages:
    fails.append(f"phone glued: {glued_pages[:5]}")
if notice_live != len(notice_paths):
    fails.append(f"notice banner pages {notice_live} != {len(notice_paths)}")
if sorted(detail_pages) != sorted(DETAIL_SPECIAL):
    fails.append(f"detail block pages {sorted(detail_pages)} != {sorted(DETAIL_SPECIAL)}")

# 4) 고정 파일 무변경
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
        for path, shot_name in (
            ("/course/seoul/seoul-worldcup-park-parkgolf/", "course-worldcup-m360.png"),
            ("/course/gyeonggi/gyeonggi-dangjeong-parkgolf/", "course-dangjeong-m360.png"),
        ):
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
                  const phoneDd = document.querySelector('#course-info .info-row:nth-child(2) dd');
                  return {
                    overflowPx: Math.max(0, Math.max(docEl.scrollWidth, document.body.scrollWidth) - vw),
                    h1Visible: !!(hr && hr.width > 0 && hr.height > 0),
                    h1: h1 ? h1.innerText.replace(/\\u00a0/g, ' ') : null,
                    chips: Array.from(document.querySelectorAll('.page-head .meta-chip')).map(x => x.innerText.replace(/\\s+/g, ' ').trim()),
                    h2: Array.from(document.querySelectorAll('main h2')).map(x => x.innerText.replace(/\\s+/g, ' ').trim()),
                    summaryLabels: Array.from(document.querySelectorAll('.sum-cell__label')).map(x => x.innerText.trim()),
                    sumCells: document.querySelectorAll('.summary-card .sum-cell').length,
                    infoDts: Array.from(document.querySelectorAll('.info-row dt')).map(x => x.innerText.trim()),
                    phoneText: phoneDd ? phoneDd.innerText : null,
                    detailBlocks: document.querySelectorAll('.detail-block').length,
                    bodyFont: parseFloat(getComputedStyle(document.body).fontSize),
                  };
                }"""
            )
            shot = SHOTS / shot_name
            page.screenshot(path=str(shot))
            pw["shots"][shot_name] = str(shot)
            pw["pages"][path] = {"status": resp.status if resp else None, "metrics": m}
            if resp is None or resp.status != 200:
                fails.append(f"pw {path} http {resp.status if resp else None}")
            if m["overflowPx"] != 0 or not m["h1Visible"]:
                fails.append(f"pw {path} layout overflow={m['overflowPx']} h1Visible={m['h1Visible']}")
            if m["summaryLabels"] != LABELS or m["sumCells"] != 4 or "쉬는 날" not in m["infoDts"]:
                fails.append(f"pw {path} summary/info mismatch: {m['summaryLabels']} {m['sumCells']} {m['infoDts']}")
            if CHIP_NEW not in m["chips"]:
                fails.append(f"pw {path} chip missing: {m['chips']}")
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
out = QA_DIR / "live_verify_course_20270101.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: report[k] for k in ["sitemap", "all_urls", "pass", "fails"]}, ensure_ascii=False))
print(json.dumps({k: v for k, v in report["courses"].items() if k not in ("bad",)}, ensure_ascii=False))
print(json.dumps({k: v["ok"] for k, v in spots.items()}, ensure_ascii=False))
print(json.dumps({k: (v["same"], v["same_prev"]) for k, v in fixed.items()}, ensure_ascii=False))
print(json.dumps({k: v["metrics"] for k, v in pw["pages"].items()}, ensure_ascii=False)[:1800])
print("report:", out)
raise SystemExit(0 if report["pass"] else 1)
