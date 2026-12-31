#!/usr/bin/env python3
"""파크골프링크 — PG-AI-COPYFIX-20270101 목록 카드 라벨·링크 문구 후속 라운드 라이브 검증.

1) sitemap.xml 93 URL 전수(?cb= 캐시 버스터): HTTP 200 93/93 · index,follow 93/93 · 금지어 0
   · 보이는 글자 '미확인' 0 · '검증 완료' 0 · 기술 토큰 0 · '확인 필요' = 전부 '전화 확인 필요'
2) 카드가 있는 23페이지(홈 + /region/ + region/*/ 17 + theme/*/ 4) 라이브 sha256 = 로컬 dist
   · 비대상 70페이지 라이브 sha256 = 직전 배포(gh-pages 3f6d24d)와 동일(무변경)
3) 카드 218장(라이브 HTML) 전수:
   - 미니칸 라벨은 예약 / 타지역 주민 / 이용료 / 홀 수만 · 옛 라벨 4종 0
   - 링크 문구 '자세히 보기 →' · 옛 '4칸 요약과 출처 보기' 0
   - 메타 줄 '2026년 12월 31일 확인'으로 시작 · '확인일 2026-12-31' 0
   - 카드 값(href·data-*·구장명·지역·주소·안내띠·미니칸 값·요금 문구)은 직전 배포와 불일치 0
   - 홈 4칸 범례 라벨 = 예약 / 타지역 주민 / 이용료 / 홀 수
4) 고정 파일(robots.txt·sitemap.xml·인증파일·CNAME·.nojekyll) 해시 dist·직전 배포와 동일
5) 라이브 Playwright 360×780(2x): 홈·/theme/free/ 카드 화면 overflow 0px · console 0 · h1 표시
   캡처 2장 /workspace/downloads/parkgolf_cards_20270101/cards-home-m360.png · cards-theme-free-m360.png
결과: qa/live_verify_cards_20270101.json

실행: python3 scripts/verify_live_cards_20270101.py [--main-sha <sha>] [--gh-pages-sha <sha>] [--prev-gh-pages 3f6d24d]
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
SHOTS = Path("/workspace/downloads/parkgolf_cards_20270101")
ORIGIN = "https://parkgolflink.kr"
UA = "ParkGolfLink-QA/1.0 (read-only site verification; gentlemcw@gmail.com)"
FORBIDDEN = "\uc2fc"
TOKENS = ["UNKNOWN", "UNVERIFIED", "NEED_REVIEW", "VERIFIED_CANDIDATE", "null", "index,follow", "sitemap.xml", "robots.txt"]
PHONE_CHECK = "전화 확인 필요"
CB = str(int(time.time()))

OLD_LABELS = {"예약 가능 여부": "예약", "관외 이용 가능": "타지역 주민", "이용료·무료 여부": "이용료", "홀 수·규모": "홀 수"}
NEW_LABELS = {"예약", "타지역 주민", "이용료", "홀 수"}
OLD_CTA = "4칸 요약과 출처 보기"
NEW_CTA = "자세히 보기 →"
OLD_META = "확인일 2026-12-31"
NEW_META_PREFIX = "2026년 12월 31일 확인"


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


def rel_path(path: str) -> str:
    return path.lstrip("/") + "index.html" if path.endswith("/") else path.lstrip("/")


def prev_gh_pages_text(prev_sha: str, rel: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "show", f"{prev_sha}:{rel}"], capture_output=True, check=False)
        return out.stdout.decode("utf-8") if out.returncode == 0 else None
    except Exception:  # noqa: BLE001
        return None


def prev_gh_pages_bytes(prev_sha: str, rel: str) -> bytes | None:
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "show", f"{prev_sha}:{rel}"], capture_output=True, check=False)
        return out.stdout if out.returncode == 0 else None
    except Exception:  # noqa: BLE001
        return None


def cards_of(doc: str) -> list[dict]:
    out = []
    for m in re.finditer(r'<a class="course-card" href="([^"]+)"([^>]*)>(.*?)</a>', doc, re.S):
        body = m.group(3)
        meta = re.search(r'<span class="course-card__meta"[^>]*>(.*?)</span>', body)
        more = re.search(r'<span class="course-card__more">(.*?)</span>', body)
        name = re.search(r'<span class="course-card__name">(.*?)</span>', body)
        region = re.search(r'<span class="course-card__region">(.*?)</span>', body)
        addr = re.search(r'<span class="course-card__addr">(.*?)</span>', body)
        notice = re.search(r'<span class="course-card__notice">(.*?)</span>', body)
        cells = re.findall(r'<span class="mini-cell__label">(.*?)</span><span class="mini-cell__value ([^"]+)">(.*?)</span>', body)
        out.append({
            "href": m.group(1), "attrs": m.group(2),
            "name": name.group(1) if name else "",
            "region": region.group(1) if region else "",
            "addr": addr.group(1) if addr else None,
            "notice": notice.group(1) if notice else None,
            "meta": meta.group(1) if meta else "",
            "more": more.group(1) if more else "",
            "cells": cells,
            "raw": m.group(0),
        })
    return out


def card_data(card: dict) -> dict:
    """데이터 값만 — 라벨 글자·링크 문구·날짜 표기를 뺀 비교용."""
    fee = card["meta"].split(" · 요금 ", 1)[1] if " · 요금 " in card["meta"] else None
    return {
        "href": card["href"], "attrs": card["attrs"], "name": card["name"], "region": card["region"],
        "addr": card["addr"], "notice": card["notice"], "fee": fee,
        "cells": [(t, v) for _, t, v in card["cells"]],
    }


parser = argparse.ArgumentParser()
parser.add_argument("--main-sha", default="")
parser.add_argument("--gh-pages-sha", default="")
parser.add_argument("--prev-gh-pages", default="3f6d24d")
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

# 대상 페이지 = 로컬 dist 에서 구장 카드가 있는 HTML
card_pages_local = sorted(
    "/" + str(p.relative_to(DIST)).replace("index.html", "")
    for p in DIST.rglob("*.html")
    if 'class="course-card"' in p.read_text(encoding="utf-8")
)
card_pages_set = set(card_pages_local)
report["card_pages_expected"] = len(card_pages_local)
if len(card_pages_local) != 23:
    fails.append(f"local card pages {len(card_pages_local)} != 23")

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
    "check_need_total": 0, "phone_check": 0, "tech_tokens": 0, "geomdung": 0,
    "card_same_as_dist": 0, "card_bad": [], "non_card_same_as_dist": 0, "non_card_bad": [],
    "non_card_same_as_prev": 0, "non_card_changed_since_prev": [], "bad": [],
}
live_docs: dict[str, str] = {}
prev_docs: dict[str, str] = {}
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
    perp["geomdung"] += vt.count("검증 완료")
    perp["check_need_total"] += vt.count("확인 필요")
    perp["phone_check"] += vt.count(PHONE_CHECK)
    perp["tech_tokens"] += sum(vt.count(x) for x in TOKENS)
    rel = rel_path(path)
    local = (DIST / rel).read_bytes()
    same_dist = hashlib.sha256(b).hexdigest() == hashlib.sha256(local).hexdigest()
    if path in card_pages_set:
        if same_dist:
            perp["card_same_as_dist"] += 1
        else:
            perp["card_bad"].append(path)
        pt = prev_gh_pages_text(args.prev_gh_pages, rel)
        if pt is not None:
            prev_docs[path] = pt
    else:
        if same_dist:
            perp["non_card_same_as_dist"] += 1
        else:
            perp["non_card_bad"].append(path)
        prev = prev_gh_pages_bytes(args.prev_gh_pages, rel)
        if prev is not None and hashlib.sha256(prev).hexdigest() == hashlib.sha256(b).hexdigest():
            perp["non_card_same_as_prev"] += 1
        else:
            perp["non_card_changed_since_prev"].append(path)
report["all_urls"] = perp
if perp["ok200"] != len(urls):
    fails.append(f"ok200 {perp['ok200']}/{len(urls)}")
if perp["index_follow"] != len(urls) or perp["noindex"]:
    fails.append(f"robots meta index_follow={perp['index_follow']} noindex={perp['noindex']}")
if perp["banned"] or perp["mihwakin"] or perp["tech_tokens"] or perp["geomdung"]:
    fails.append(f"banned={perp['banned']} mihwakin={perp['mihwakin']} geomdung={perp['geomdung']} tech={perp['tech_tokens']}")
if perp["check_need_total"] != perp["phone_check"]:
    fails.append(f"확인 필요 {perp['check_need_total']} != 전화 확인 필요 {perp['phone_check']}")
if perp["card_same_as_dist"] != 23:
    fails.append(f"card pages live != dist {perp['card_same_as_dist']}/23 bad={perp['card_bad'][:5]}")
if perp["non_card_same_as_dist"] != 70:
    fails.append(f"non-card live != dist {perp['non_card_same_as_dist']}/70 bad={perp['non_card_bad'][:5]}")
if perp["non_card_same_as_prev"] != 70:
    fails.append(f"non-card changed since prev: {perp['non_card_changed_since_prev'][:5]}")

# 3) 카드 218장 전수
cards: dict = {
    "pages": 0, "cards": 0, "cta_new": 0, "old_cta_in_card": 0, "old_labels_in_card": 0,
    "meta_new_prefix": 0, "meta_with_fee": 0, "old_meta_in_card": 0,
    "labels_bad": [], "cells_ok": 0, "data_diff": [], "per_page": {},
}
for path in card_pages_local:
    doc = live_docs.get(path)
    if not doc:
        fails.append(f"card page missing live {path}")
        continue
    cards["pages"] += 1
    cl = cards_of(doc)
    prev_cl = cards_of(prev_docs[path]) if path in prev_docs else []
    rec = {"cards": len(cl)}
    if prev_cl and len(prev_cl) != len(cl):
        fails.append(f"{path} card count {len(cl)} != prev {len(prev_cl)}")
    for i, c in enumerate(cl):
        cards["cards"] += 1
        rawc = c["raw"]
        if c["more"] == NEW_CTA:
            cards["cta_new"] += 1
        if OLD_CTA in rawc:
            cards["old_cta_in_card"] += 1
        for old in OLD_LABELS:
            if old in rawc:
                cards["old_labels_in_card"] += 1
                cards["labels_bad"].append([path, c["href"], old])
        if OLD_META in rawc:
            cards["old_meta_in_card"] += 1
        if c["meta"].startswith(NEW_META_PREFIX):
            cards["meta_new_prefix"] += 1
        if " · 요금 " in c["meta"]:
            cards["meta_with_fee"] += 1
        labs = [lab for lab, _, _ in c["cells"]]
        order = [x for x in ("예약", "타지역 주민", "이용료", "홀 수") if x in labs]
        if not labs or len(labs) != len(set(labs)) or not set(labs) <= NEW_LABELS or labs != order:
            cards["labels_bad"].append([path, c["href"], labs])
        else:
            cards["cells_ok"] += 1
        if prev_cl and i < len(prev_cl):
            if card_data(prev_cl[i]) != card_data(c):
                cards["data_diff"].append([path, c["href"]])
    rec["fails"] = [x for x in cards["labels_bad"] if x[0] == path]
    cards["per_page"][path] = rec
report["cards"] = cards
if cards["cards"] != 218:
    fails.append(f"live cards {cards['cards']} != 218")
if cards["cta_new"] != cards["cards"] or cards["old_cta_in_card"]:
    fails.append(f"CTA new {cards['cta_new']}/{cards['cards']} old_in_card={cards['old_cta_in_card']}")
if cards["old_labels_in_card"] or cards["labels_bad"]:
    fails.append(f"card labels old={cards['old_labels_in_card']} bad={cards['labels_bad'][:5]}")
if cards["meta_new_prefix"] != cards["cards"] or cards["old_meta_in_card"]:
    fails.append(f"meta new prefix {cards['meta_new_prefix']}/{cards['cards']} old={cards['old_meta_in_card']}")
if cards["data_diff"]:
    fails.append(f"card data diff vs prev: {cards['data_diff'][:5]}")

# 홈 4칸 범례 라벨
home = live_docs.get("/", "")
legend = re.findall(r'<div class="legend-cell__label">(.*?)</div>', home)
report["home_legend"] = legend
if legend != ["예약", "타지역 주민", "이용료", "홀 수"]:
    fails.append(f"home legend {legend}")
if any(old in visible_text(home) for old in ("예약 가능 여부", "이용료·무료 여부", "홀 수·규모")):
    fails.append("home old legend label remains")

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
        for path, shot_name in (("/", "cards-home-m360.png"), ("/theme/free/", "cards-theme-free-m360.png")):
            page = ctx.new_page()
            page.on("console", lambda m: pw["console_errors"].append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: pw["page_errors"].append(str(e)))
            page.on("response", lambda r: pw["http_ge_400"].append(f"{r.status} {r.url}") if r.status >= 400 else None)
            resp = page.goto(cb(path), wait_until="load", timeout=30000)
            page.wait_for_timeout(300)
            page.evaluate("() => { const c = document.querySelector('.course-card'); if (c) c.scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(200)
            m = page.evaluate(
                """() => {
                  const vw = window.innerWidth;
                  const docEl = document.documentElement;
                  const h1 = document.querySelector('h1');
                  const hr = h1 ? h1.getBoundingClientRect() : null;
                  const cards = Array.from(document.querySelectorAll('a.course-card'));
                  const first = cards[0];
                  const fv = first ? first.getBoundingClientRect() : null;
                  const visCards = cards.filter(c => { const r = c.getBoundingClientRect(); return r.bottom > 0 && r.top < window.innerHeight; }).length;
                  const labels = Array.from(document.querySelectorAll('.course-card .mini-cell__label')).map(x => x.textContent.trim());
                  const mores = Array.from(document.querySelectorAll('.course-card .course-card__more')).map(x => x.textContent.trim());
                  const metas = Array.from(document.querySelectorAll('.course-card .course-card__meta')).map(x => x.textContent.trim());
                  const legend = Array.from(document.querySelectorAll('.legend-cell__label')).map(x => x.textContent.trim());
                  return {
                    overflowPx: Math.max(0, Math.max(docEl.scrollWidth, document.body.scrollWidth) - vw),
                    h1Visible: !!(hr && hr.width > 0 && hr.height > 0),
                    h1: h1 ? h1.innerText.replace(/\\u00a0/g, ' ') : null,
                    cards: cards.length, visCards,
                    firstCard: fv ? {top: Math.round(fv.top), bottom: Math.round(fv.bottom), height: Math.round(fv.height)} : null,
                    firstMeta: metas[0] || null,
                    moreAllNew: mores.length > 0 && mores.every(t => t === '자세히 보기 →'),
                    labelsAllNew: labels.length > 0 && labels.every(t => ['예약','타지역 주민','이용료','홀 수'].includes(t)),
                    legend,
                    bodyFont: parseFloat(getComputedStyle(document.body).fontSize),
                    visibleText: document.body ? document.body.innerText : '',
                  };
                }"""
            )
            shot = SHOTS / shot_name
            page.screenshot(path=str(shot))
            pw["shots"][shot_name] = str(shot)
            vt = m.pop("visibleText")
            pw["pages"][path] = {"status": resp.status if resp else None, "metrics": m}
            if resp is None or resp.status != 200:
                fails.append(f"pw {path} http {resp.status if resp else None}")
            if m["overflowPx"] != 0 or not m["h1Visible"]:
                fails.append(f"pw {path} layout overflow={m['overflowPx']} h1Visible={m['h1Visible']}")
            if not m["moreAllNew"] or not m["labelsAllNew"]:
                fails.append(f"pw {path} card labels/cta not new: more={m['moreAllNew']} labels={m['labelsAllNew']}")
            if m["firstMeta"] is None or not m["firstMeta"].startswith(NEW_META_PREFIX):
                fails.append(f"pw {path} first meta {m['firstMeta']}")
            if FORBIDDEN in vt or "미확인" in vt or "검증 완료" in vt:
                fails.append(f"pw {path} forbidden/mihwakin text found")
            if path == "/" and m["legend"] != ["예약", "타지역 주민", "이용료", "홀 수"]:
                fails.append(f"pw / legend {m['legend']}")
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
out = QA_DIR / "live_verify_cards_20270101.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: report[k] for k in ["sitemap", "all_urls", "pass", "fails"]}, ensure_ascii=False))
print(json.dumps({k: v for k, v in cards.items() if k not in ("per_page",)}, ensure_ascii=False)[:1800])
print("home legend:", legend)
print(json.dumps({k: (v["same"], v["same_prev"]) for k, v in fixed.items()}, ensure_ascii=False))
print(json.dumps({k: v["metrics"] for k, v in pw["pages"].items()}, ensure_ascii=False)[:1600])
print("report:", out)
raise SystemExit(0 if report["pass"] else 1)
