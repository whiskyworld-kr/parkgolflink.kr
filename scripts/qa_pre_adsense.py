#!/usr/bin/env python3
"""파크골프링크 (ParkGolfLink) — PRE-ADSENSE 풀 Playwright QA
(PG-BENCHMARK-2SITES-PRE-POST-20261231 + PG-H4-PRE-ADSENSE, 2026-12-31).

dist/ 를 127.0.0.1 임의 포트로 서빙한 뒤(외부 노출 없음), 세 뷰포트
(360x780, 390x844, 1280x800)에서 sitemap.xml 의 모든 페이지(93)를 동적으로 검사한다.

공통 검사
  - horizontal overflow (px) == 0 · body font-size >= 17px · 터치 대상 >= 44px
  - 스플래시/전체화면 오버레이 0, h1 즉시 표시
  - console error 0, pageerror 0, HTTP >= 400 0, requestfailed 0
  - meta robots == index,follow · 금지어(1음절) 0
  - 보이는 글자에 UNKNOWN / UNVERIFIED / NEED_REVIEW / VERIFIED_CANDIDATE / null /
    index,follow / sitemap.xml / robots.txt 0건
  - 푸터 필수 링크 4개 + 문의 이메일 유지
  - 구장·가이드 상세 공식 출처 외부 링크(target=_blank rel=noopener noreferrer) 1개 이상

이번 배치 추가 검사
  - 홈·/region/: 검색 입력 1개(placeholder '구장명·지역 검색', 높이 >= 44px), 칩 5개(전체/무료/관외 가능/
    온라인 예약/월요일 운영) 각 높이 >= 44px, 결과 수 '표시 N곳', 테마 페이지 4개 링크
  - 모든 구장 카드(홈·지역·테마): '2026년 12월 31일 확인 · 요금 ' 한 줄 메타 존재 (2027-01-01 카드 라벨 라운드에서 문구 갱신)
  - /region/ 17개 타일과 각 /region/{code}/: 구장 수 표기 일치(예: 서울 · 5곳)
  - 구장 상세 50곳: 구장 기본 정보 카드(비어 있지 않은 항목만), tel: 링크 유효·높이 >= 44px,
    틀린 정보 알려주기 mailto(제목 [파크골프링크 정보수정] {구장명}, 높이 >= 44px),
    관련 이용 가이드 2~3개(/guide/.../ 내부 링크), '최종 확인일: 2026-12-31' 문구
  - 테마 4페이지: 구장 수 배지·최종 확인일·'/region/'·'/guide/' 링크·카드 수 = 기대값
  - 홈·/region/ 360px 검색+필터 인터랙티브 테스트(검색어, 무료/관외 가능/온라인 예약/월요일 운영,
    0곳 빈 상태, 결과 수 '표시 N곳')
  - 뒤로가기 스택·부모 폴백·스크롤 복원
  - 스크린샷 3장 (/workspace/downloads/parkgolf_preapproval_20261231/)

실행:  python3 scripts/qa_pre_adsense.py            (전체)
       python3 scripts/qa_pre_adsense.py m360       (해당 뷰포트만, 부분 리포트)
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
from pathlib import Path
from urllib.parse import urlparse

# 이 환경의 chromium-headless-shell 은 시스템에 없는 공유 라이브러리(libnspr4 등)를
# /workspace/.libs 아래에서 찾는다. 브라우저 실행 전에 LD_LIBRARY_PATH 를 맞춘다.
_LIBS = "/workspace/.libs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
QA_DIR = ROOT / "qa"
SHOTS_DIR = Path("/workspace/downloads/parkgolf_preapproval_20261231")
def _expected_notice_slugs() -> list[str]:
    courses = json.loads((ROOT / "data" / "courses.json").read_text(encoding="utf-8"))["courses"]
    return [
        f"/course/{c['region']}/{c['slug']}/"
        for c in courses
        if c.get("status") == "VERIFIED" and c.get("notice_banner")
    ]


EXPECTED_NOTICE_SLUGS = _expected_notice_slugs()
SHOT_HOME_PATH = "/"
SHOT_THEME_PATH = "/theme/free/"
SHOT_COURSE_PATH = "/course/gyeongbuk/gyeongbuk-gyeongju-parkgolf-2/"


def load_expectations() -> dict:
    courses = json.loads((ROOT / "data" / "courses.json").read_text(encoding="utf-8"))["courses"]
    regions = json.loads((ROOT / "data" / "regions.json").read_text(encoding="utf-8"))["regions"]
    report = json.loads((QA_DIR / "build_report.json").read_text(encoding="utf-8"))
    verified = [c for c in courses if c.get("status") == "VERIFIED"]
    region_counts = {r["short"]: sum(1 for c in verified if c["region"] == r["code"]) for r in regions}
    return {
        "verified": verified,
        "by_slug": {c["slug"]: c for c in verified},
        "by_path": {f"/course/{c['region']}/{c['slug']}/": c for c in verified},
        "region_counts": region_counts,
        "themes": report["themes"],
        "theme_slugs": report["theme_slugs"],
        "theme_paths": report["theme_paths"],
        "total_verified": len(verified),
        "data_date": report["data_date"],
    }


def expected_theme_path(path: str) -> str | None:
    for slug in ("free", "non-resident", "online-reservation", "open-monday"):
        if path == f"/theme/{slug}/":
            return slug
    return None

VIEWPORTS = [
    {"name": "m360", "width": 360, "height": 780},
    {"name": "m390", "width": 390, "height": 844},
    {"name": "pc1280", "width": 1280, "height": 800},
]

METRICS_JS = r"""
() => {
  const docEl = document.documentElement;
  const body = document.body;
  const vw = window.innerWidth;
  const scrollW = Math.max(docEl.scrollWidth, body ? body.scrollWidth : 0);
  const overflowPx = Math.max(0, scrollW - vw);
  const bodyFont = body ? parseFloat(getComputedStyle(body).fontSize) : 0;

  const interactiveSel = 'a[href], button, [role="button"], input, select, textarea, summary';
  const all = Array.from(document.querySelectorAll(interactiveSel));
  const visible = all.filter((el) => {
    if (el.classList.contains('inline-link') || el.classList.contains('skip-link')) return false;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  });
  let minH = null, minW = null, minHInfo = null, minWInfo = null;
  const describe = (el) => {
    const cls = (el.className && typeof el.className === 'string') ? '.' + el.className.trim().split(/\s+/).join('.') : '';
    const label = (el.getAttribute('aria-label') || el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 28);
    return el.tagName.toLowerCase() + cls + ' "' + label + '"';
  };
  for (const el of visible) {
    const r = el.getBoundingClientRect();
    if (minH === null || r.height < minH) { minH = r.height; minHInfo = describe(el); }
    if (minW === null || r.width < minW) { minW = r.width; minWInfo = describe(el); }
  }

  const splashEls = document.querySelectorAll('[class*="splash" i], [id*="splash" i]').length;
  const overlays = Array.from(document.querySelectorAll('body *')).filter((el) => {
    const cs = getComputedStyle(el);
    if (cs.position !== 'fixed' && cs.position !== 'absolute') return false;
    if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) < 0.5) return false;
    const r = el.getBoundingClientRect();
    return r.width >= vw * 0.9 && r.height >= window.innerHeight * 0.9;
  }).length;

  const h1 = document.querySelector('h1');
  const h1Rect = h1 ? h1.getBoundingClientRect() : null;
  const h1Visible = !!(h1 && h1Rect && h1Rect.width > 0 && h1Rect.height > 0 && getComputedStyle(h1).visibility !== 'hidden');

  const robots = document.querySelector('meta[name="robots"]');
  const text = (docEl.outerHTML || '') + '\n' + (body ? body.innerText : '');
  const forbiddenCount = (text.match(/\uC2FC/g) || []).length;
  const visibleText = body ? body.innerText : '';
  const techTokens = {};
  for (const tok of ['UNKNOWN', 'UNVERIFIED', 'NEED_REVIEW', 'VERIFIED_CANDIDATE', 'null', 'index,follow', 'sitemap.xml', 'robots.txt']) {
    let n = 0;
    let idx = 0;
    while ((idx = visibleText.indexOf(tok, idx)) !== -1) { n += 1; idx += tok.length; }
    techTokens[tok] = n;
  }

  // ── 이번 배치 추가 측정 ──
  const finder = document.querySelector('[data-finder]');
  const cards = Array.from(document.querySelectorAll('.course-card[data-course]'));
  const visibleCards = cards.filter((c) => !c.hidden && c.getClientRects().length > 0).length;
  const metaOk = cards.filter((c) => {
    const m = c.querySelector('.course-card__meta');
    return !!(m && /^2026년 12월 31일 확인 · 요금 /.test(m.textContent.trim()));
  }).length;
  const finderInput = finder ? finder.querySelector('input[data-finder-input]') : null;
  const chips = finder ? Array.from(finder.querySelectorAll('.chip[data-filter]')) : [];
  const countEl = finder ? finder.querySelector('[data-finder-count]') : null;
  const telEls = Array.from(document.querySelectorAll('a[href^="tel:"]'));
  const fixEls = Array.from(document.querySelectorAll('a.info-fix__btn'));
  const guideSec = document.querySelector('section[aria-labelledby="course-guide-title"]');
  const relatedGuide = guideSec ? Array.from(guideSec.querySelectorAll('a[href^="/guide/"]')).map((a) => a.getAttribute('href')) : [];
  const infoCard = document.querySelector('.info-card');
  const regionTiles = Array.from(document.querySelectorAll('.region-tile')).map((a) => a.textContent.replace(/\s+/g, ' ').trim());
  const themeLinks = Array.from(new Set(Array.from(document.querySelectorAll('a[href^="/theme/"]')).map((a) => a.getAttribute('href'))));

  const extraMetrics = {
    finder: {
      exists: !!finder,
      inputCount: finder ? finder.querySelectorAll('input[data-finder-input]').length : 0,
      inputPlaceholder: finderInput ? finderInput.getAttribute('placeholder') : null,
      inputHeight: finderInput ? Math.round(finderInput.getBoundingClientRect().height * 100) / 100 : null,
      chipCount: chips.length,
      chipLabels: chips.map((c) => c.textContent.trim()),
      chipMinHeight: chips.length ? Math.round(Math.min(...chips.map((c) => c.getBoundingClientRect().height)) * 100) / 100 : null,
      chipMinWidth: chips.length ? Math.round(Math.min(...chips.map((c) => c.getBoundingClientRect().width)) * 100) / 100 : null,
      countText: countEl ? countEl.textContent.trim() : null,
    },
    cards: { total: cards.length, visible: visibleCards, metaOk: metaOk, metaMissing: cards.length - metaOk },
    telLinks: telEls.map((a) => a.getAttribute('href')),
    telBad: telEls.filter((a) => !/^tel:[0-9+]{7,15}$/.test(a.getAttribute('href') || '')).length,
    telMinHeight: telEls.length ? Math.round(Math.min(...telEls.map((a) => a.getBoundingClientRect().height)) * 100) / 100 : null,
    fixButtons: fixEls.length,
    fixMailtoOk: fixEls.filter((a) => (a.getAttribute('href') || '').startsWith('mailto:gentlemcw@gmail.com?subject=%5B파크골프링크%20정보수정%5D%20')).length,
    fixMinHeight: fixEls.length ? Math.round(Math.min(...fixEls.map((a) => a.getBoundingClientRect().height)) * 100) / 100 : null,
    relatedGuide: relatedGuide,
    infoCard: !!infoCard,
    infoRows: infoCard ? infoCard.querySelectorAll('.info-row').length : 0,
    infoText: infoCard ? infoCard.innerText.replace(/\s+/g, ' ').trim() : '',
    infoDateOk: !!(infoCard && infoCard.innerText.includes('최종 확인일: 2026-12-31')),
    lastCheckedLine: visibleText.includes('최종 확인일: 2026-12-31'),
    regionTiles: regionTiles,
    themeLinks: themeLinks,
    h1Full: h1 ? h1.textContent.trim() : null,
    metaChips: Array.from(document.querySelectorAll('.page-head .meta-chip')).map((c) => c.textContent.trim()),
    pageCountLine: document.querySelector('.page-head__count') ? document.querySelector('.page-head__count').textContent.trim() : null,
    dataNoteOk: visibleText.includes('이 목록은 2026-12-31 기준 지자체·운영기관 공식 안내로 확인된 내용만 담았습니다'),
    hasRegionLink: Array.from(document.querySelectorAll('main a[href]')).some((a) => a.getAttribute('href') === '/region/'),
    hasGuideLink: Array.from(document.querySelectorAll('main a[href]')).some((a) => a.getAttribute('href') === '/guide/'),
    sourceHrefs: Array.from(document.querySelectorAll('.source-slot a.source-link')).map((a) => a.getAttribute('href')),
    omNote: {
      araCaution: visibleText.includes('화요일 휴장으로 안내된 사례'),
      partialSim: visibleText.includes('심학산 파크골프장'),
      partialSeongnam: visibleText.includes('성남시파크골프장'),
    },
  };
  const unknownKoreanCount = (visibleText.match(/미확인/g) || []).length;
  const footerLinks = document.querySelectorAll('.site-footer .footer-links a').length;
  const footerMail = document.querySelectorAll('.site-footer a.footer-mail[href="mailto:gentlemcw@gmail.com"]').length;

  const overflowers = [];
  if (overflowPx > 0) {
    for (const el of Array.from(document.querySelectorAll('body *'))) {
      const r = el.getBoundingClientRect();
      if (r.right > vw + 1 || r.left < -1) {
        overflowers.push(describe(el) + ' left=' + Math.round(r.left) + ' right=' + Math.round(r.right));
        if (overflowers.length >= 8) break;
      }
    }
  }

  return {
    vw: vw,
    scrollW: scrollW,
    overflowPx: overflowPx,
    overflowers: overflowers,
    bodyFont: bodyFont,
    touchTargets: visible.length,
    minTouchHeight: minH === null ? null : Math.round(minH * 100) / 100,
    minTouchWidth: minW === null ? null : Math.round(minW * 100) / 100,
    minHInfo: minHInfo,
    minWInfo: minWInfo,
    splashEls: splashEls,
    overlays: overlays,
    h1Visible: h1Visible,
    h1Text: h1 ? h1.textContent.trim().slice(0, 60) : null,
    robotsContent: robots ? robots.getAttribute('content') : null,
    forbiddenCount: forbiddenCount,
    backButtons: document.querySelectorAll('button[data-back]').length,
    scrollRestoration: history.scrollRestoration,
    noticeBanners: document.querySelectorAll('.notice-banner').length,
    cardNotices: document.querySelectorAll('.course-card__notice').length,
    extSourceLinks: document.querySelectorAll('a.source-link[target="_blank"][rel="noopener noreferrer"]').length,
    techTokens: techTokens,
    unknownKoreanCount: unknownKoreanCount,
    footerLinks: footerLinks,
    footerMail: footerMail,
    ...extraMetrics,
  };
}
"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):  # noqa: A002 - silence server log
        pass


def start_server() -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(DIST))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def sitemap_paths() -> list[str]:
    text = (DIST / "sitemap.xml").read_text(encoding="utf-8")
    paths = []
    for loc in re.findall(r"<loc>(.*?)</loc>", text):
        paths.append(urlparse(loc).path)
    return paths


THEME_TITLES = {
    "free": "무료 파크골프장",
    "non-resident": "관외 이용 가능 파크골프장",
    "online-reservation": "온라인 예약 가능 파크골프장",
    "open-monday": "월요일 여는 파크골프장",
}


def extra_page_failures(path: str, m: dict, exp: dict) -> list[str]:
    """PRE-ADSENSE 배치 전용 페이지별 검사."""
    fails: list[str] = []
    total = exp["total_verified"]

    # 모든 구장 카드 — '2026년 12월 31일 확인 · 요금 ' 한 줄
    if m["cards"]["total"] and m["cards"]["metaMissing"]:
        fails.append(f"card meta line missing on {m['cards']['metaMissing']}/{m['cards']['total']} cards")

    # 홈·/region/ — 검색 + 필터 + 테마 링크
    if path in ("/", "/region/"):
        f = m["finder"]
        if not f["exists"]:
            fails.append("finder missing")
        if f["inputCount"] != 1:
            fails.append(f"finder input count {f['inputCount']} != 1")
        if f["inputPlaceholder"] != "구장명·지역 검색":
            fails.append(f"finder placeholder {f['inputPlaceholder']!r}")
        if f["inputHeight"] is None or f["inputHeight"] < 44:
            fails.append(f"finder input height {f['inputHeight']} < 44")
        if f["chipCount"] != 5:
            fails.append(f"finder chips {f['chipCount']} != 5")
        if f["chipLabels"] != ["전체", "무료", "관외 가능", "온라인 예약", "월요일 운영"]:
            fails.append(f"finder chip labels {f['chipLabels']}")
        if f["chipMinHeight"] is None or f["chipMinHeight"] < 44:
            fails.append(f"chip height {f['chipMinHeight']} < 44")
        if f["chipMinWidth"] is None or f["chipMinWidth"] < 44:
            fails.append(f"chip width {f['chipMinWidth']} < 44")
        if f["countText"] != f"표시 {total}곳":
            fails.append(f"finder count {f['countText']!r} != 표시 {total}곳")
        if m["cards"]["total"] != total or m["cards"]["visible"] != total:
            fails.append(f"cards total/visible {m['cards']['total']}/{m['cards']['visible']} != {total}")
        need = {f"/theme/{s}/" for s in ("free", "non-resident", "online-reservation", "open-monday")}
        missing = sorted(need - set(m["themeLinks"]))
        if missing:
            fails.append(f"theme links missing: {missing}")

    # /region/ — 17개 타일 구장 수
    if path == "/region/":
        if len(m["regionTiles"]) != 17:
            fails.append(f"region tiles {len(m['regionTiles'])} != 17")
        for tile in m["regionTiles"]:
            mm = re.match(r"^(.*?)(\d+)곳$", tile.replace(" ", ""))
            if not mm:
                fails.append(f"region tile text malformed: {tile!r}")
                continue
            short, n = mm.group(1), int(mm.group(2))
            if exp["region_counts"].get(short) != n:
                fails.append(f"region tile {short} count {n} != {exp['region_counts'].get(short)}")

    # /region/{code}/ — 머리말 구장 수(예: 서울 · 5곳)
    if re.match(r"^/region/[a-z]+/$", path):
        cnt = None
        for chip in m["metaChips"]:
            mc = re.match(r"^확인된 구장 (\d+)곳$", chip)
            if mc:
                cnt = int(mc.group(1))
        if cnt is None:
            fails.append("region meta chip '확인된 구장 N곳' missing")
        if not m["lastCheckedLine"]:
            fails.append("'최종 확인일: 2026-12-31' missing")
        if m["cards"]["total"] != cnt:
            fails.append(f"region cards {m['cards']['total']} != {cnt}")
        if cnt is not None and f" · {cnt}곳" not in (m.get("pageCountLine") or ""):
            fails.append(f"region count line '· {cnt}곳' missing: {m.get('pageCountLine')!r}")

    # 구장 상세 50곳 — 구장 기본 정보 5항목 + 틀린 정보 + 관련 가이드 + 최종 확인일 + 출처
    c = exp["by_path"].get(path)
    if c is not None:
        if not m["infoCard"]:
            fails.append("info card missing")
        if m["infoRows"] < 1:
            fails.append("info rows missing")
        if not m["infoDateOk"]:
            fails.append("info card '최종 확인일: 2026-12-31' missing")
        if not m["lastCheckedLine"]:
            fails.append("'최종 확인일: 2026-12-31' line missing")
        itxt = m["infoText"]
        addr = (c.get("address") or "").strip()
        if addr:
            main_addr = addr.split(" — ")[0]
            if main_addr not in itxt:
                fails.append(f"address not shown: {main_addr[:24]}")
            if " — " in addr:
                note = addr.split(" — ", 1)[1]
                if note not in itxt:
                    fails.append("address note (병기) not shown")
        phone = (c.get("phone") or "").strip()
        if phone:
            if phone not in itxt:
                fails.append(f"phone not shown: {phone}")
            if not m["telLinks"]:
                fails.append("tel link missing")
        else:
            if "대표전화" in itxt:
                fails.append("phone is null but 대표전화 row shown")
            if m["telLinks"]:
                fails.append("phone is null but tel link present")
        for d in c.get("phone_detail") or []:
            if d["value"] not in itxt:
                fails.append(f"phone_detail missing: {d['value']}")
        if m["telBad"]:
            fails.append(f"invalid tel href: {m['telLinks']}")
        if m["telMinHeight"] is not None and m["telMinHeight"] < 44:
            fails.append(f"tel link height {m['telMinHeight']} < 44")
        hours = (c.get("hours") or "").strip()
        if hours and hours not in itxt:
            fails.append("hours not shown")
        if not hours and "운영시간" in itxt:
            fails.append("hours is null but 운영시간 row shown")
        parking = (c.get("parking") or "").strip()
        if parking and parking not in itxt:
            fails.append("parking not shown")
        if not parking and "주차" in itxt:
            fails.append("parking is null but 주차 row shown")
        if (c.get("closed_note") or "") not in itxt:
            fails.append("closed_note not shown")
        om = c.get("open_monday")
        badge = "월요일 운영" if om is True else ("월요일 휴장" if om is False else "월요일 운영 확인 필요")
        if badge not in itxt:
            fails.append(f"monday badge {badge!r} missing")
        if m["fixButtons"] != 1 or m["fixMailtoOk"] != 1:
            fails.append(f"fix button {m['fixButtons']}/{m['fixMailtoOk']} != 1")
        if m["fixMinHeight"] is None or m["fixMinHeight"] < 44:
            fails.append(f"fix button height {m['fixMinHeight']} < 44")
        rg = m["relatedGuide"]
        if not (2 <= len(rg) <= 3):
            fails.append(f"related guide links {len(rg)} not in 2..3")
        for g in rg:
            if not (g.startswith("/guide/") and g.endswith("/")):
                fails.append(f"guide link invalid: {g}")
        src_set = set(m["sourceHrefs"])
        for s in c.get("official_sources") or []:
            if s["url"] not in src_set:
                fails.append(f"official source link missing: {s['url'][:50]}")
        for u in c.get("source_urls") or []:
            if u not in src_set:
                fails.append(f"source_urls link missing: {u[:50]}")

    # 테마 4페이지
    slug = expected_theme_path(path)
    if slug is not None:
        n = exp["themes"][slug]
        if m["h1Full"] != THEME_TITLES[slug]:
            fails.append(f"theme h1 {m['h1Full']!r} != {THEME_TITLES[slug]!r}")
        if f"총 {n}곳" not in m["metaChips"]:
            fails.append(f"theme count badge '총 {n}곳' missing: {m['metaChips']}")
        if "최종 확인일: 2026-12-31" not in m["metaChips"]:
            fails.append("theme '최종 확인일: 2026-12-31' chip missing")
        if m["cards"]["total"] != n or m["cards"]["visible"] != n:
            fails.append(f"theme cards {m['cards']['total']}/{m['cards']['visible']} != {n}")
        if not m["dataNoteOk"]:
            fails.append("theme data note missing")
        if not m["hasRegionLink"]:
            fails.append("theme link to /region/ missing")
        if not m["hasGuideLink"]:
            fails.append("theme link to /guide/ missing")
        if slug == "open-monday":
            om = m["omNote"]
            if not om["araCaution"]:
                fails.append("open-monday: 제주 아라동 caution note missing")
            if not (om["partialSim"] and om["partialSeongnam"]):
                fails.append("open-monday: partial closure note (파주 심학산·성남시) missing")
    return fails


def run_filter_tests(browser, base: str, exp: dict) -> tuple[dict, list[str]]:
    """360px에서 홈·/region/ 의 검색 + 조건 필터를 실제로 조작해 검증한다."""
    out: dict = {}
    fails: list[str] = []
    total = exp["total_verified"]
    themes = exp["themes"]
    STATE_JS = r"""
    () => {
      const cards = Array.from(document.querySelectorAll('.course-card[data-course]'));
      const vis = cards.filter((c) => !c.hidden && c.getClientRects().length > 0);
      const countEl = document.querySelector('[data-finder-count]');
      const emptyEl = document.querySelector('[data-finder-empty]');
      const pressed = Array.from(document.querySelectorAll('[data-finder] .chip[aria-pressed="true"]')).map((c) => c.textContent.trim());
      const input = document.querySelector('input[data-finder-input]');
      return {
        count: countEl ? countEl.textContent.trim() : null,
        visible: vis.length,
        emptyVisible: emptyEl ? !emptyEl.hidden : null,
        pressed: pressed,
        inputValue: input ? input.value : null,
        overflowPx: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
        firstVisible: vis.length ? vis[0].querySelector('.course-card__name').textContent.trim() : null,
      };
    }
    """
    for path in ("/", "/region/"):
        ctx = browser.new_context(viewport={"width": 360, "height": 780})
        page = ctx.new_page()
        console_errors: list[str] = []
        page.on("console", lambda msg, b=console_errors: b.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda e, b=console_errors: b.append(str(e)))
        page.goto(base + path, wait_until="load")
        page.wait_for_timeout(80)
        steps: list[dict] = []

        def snap(label: str, exp_count: int, exp_visible: int, exp_pressed: str) -> None:
            s = page.evaluate(STATE_JS)
            s["step"] = label
            s["expected"] = {"count": f"표시 {exp_count}곳", "visible": exp_visible, "pressed": exp_pressed}
            steps.append(s)
            if s["count"] != f"표시 {exp_count}곳" or s["visible"] != exp_visible:
                fails.append(f"[filter {path}] {label}: count={s['count']!r} visible={s['visible']} (expected {exp_count})")
            if s["pressed"] != [exp_pressed]:
                fails.append(f"[filter {path}] {label}: pressed={s['pressed']} (expected [{exp_pressed!r}])")
            if s["overflowPx"] != 0:
                fails.append(f"[filter {path}] {label}: overflow {s['overflowPx']}px")

        # 1) 초기 상태
        s0 = page.evaluate(STATE_JS)
        if s0["emptyVisible"] is not False:
            fails.append(f"[filter {path}] initial: empty state should be hidden")
        snap("initial", total, total, "전체")

        # 2) 검색어: 천안 → 1곳
        page.fill("input[data-finder-input]", "천안")
        page.wait_for_timeout(30)
        snap("search 천안", 1, 1, "전체")

        # 3) 검색어 지우기 → 50곳
        page.fill("input[data-finder-input]", "")
        page.wait_for_timeout(30)
        snap("search cleared", total, total, "전체")

        # 4) 칩: 무료 / 관외 가능 / 온라인 예약 / 월요일 운영 / 전체
        chip_cases = [
            ("free", "무료", themes["free"]),
            ("nonresident", "관외 가능", themes["non-resident"]),
            ("online", "온라인 예약", themes["online-reservation"]),
            ("monday", "월요일 운영", themes["open-monday"]),
            ("all", "전체", total),
        ]
        for key, label, n in chip_cases:
            page.click(f'[data-finder] .chip[data-filter="{key}"]')
            page.wait_for_timeout(30)
            snap(f"chip {label}", n, n, label)

        # 5) 칩(월요일 운영) + 검색(천안) → 1곳, 검색(파주) → 0곳 + 빈 상태
        page.click('[data-finder] .chip[data-filter="monday"]')
        page.fill("input[data-finder-input]", "천안")
        page.wait_for_timeout(30)
        snap("monday + 천안", 1, 1, "월요일 운영")
        page.fill("input[data-finder-input]", "파주")
        page.wait_for_timeout(30)
        s = page.evaluate(STATE_JS)
        steps.append({"step": "monday + 파주 (0곳)", "count": s["count"], "visible": s["visible"], "emptyVisible": s["emptyVisible"]})
        if s["count"] != "표시 0곳" or s["visible"] != 0 or s["emptyVisible"] is not True:
            fails.append(f"[filter {path}] monday + 파주: count={s['count']!r} visible={s['visible']} empty={s['emptyVisible']}")

        # 6) 초기화
        page.click('[data-finder] .chip[data-filter="all"]')
        page.fill("input[data-finder-input]", "")
        page.wait_for_timeout(30)
        snap("reset", total, total, "전체")
        if console_errors:
            fails.append(f"[filter {path}] console errors: {console_errors[:3]}")
        out[path] = {"steps": steps, "console_errors": len(console_errors)}
        page.close()
        ctx.close()
    return out, fails


def main() -> int:
    if not (DIST / "index.html").exists():
        print("dist/ 가 없습니다. 먼저 python3 scripts/build.py 를 실행하세요.", file=sys.stderr)
        return 1

    httpd, port = start_server()
    base = f"http://127.0.0.1:{port}"
    paths = sitemap_paths()
    exp = load_expectations()
    selected = sys.argv[1] if len(sys.argv) > 1 else "all"
    if selected == "all":
        run_vps = VIEWPORTS
    else:
        run_vps = [v for v in VIEWPORTS if v["name"] == selected]
        if not run_vps:
            print(f"알 수 없는 뷰포트: {selected} (m360 | m390 | pc1280 | all)", file=sys.stderr)
            return 2
    full_run = selected == "all"
    failures: list[str] = []
    results: dict = {
        "base_url": base,
        "viewports": VIEWPORTS,
        "pages_tested": len(paths),
        "paths": paths,
        "per_viewport": {},
        "per_page_failures": {},
        "nav_tests": {},
        "screenshots": [],
    }

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)

            # ── 1) 전 페이지 × 3 뷰포트 측정 ──
            for vp in run_vps:
                ctx = browser.new_context(
                    viewport={"width": vp["width"], "height": vp["height"]},
                    device_scale_factor=1,
                )
                agg = {
                    "pages": 0,
                    "max_overflow_px": 0,
                    "max_overflow_page": None,
                    "min_body_font_px": None,
                    "min_touch_height_px": None,
                    "min_touch_height_page": None,
                    "min_touch_height_info": None,
                    "min_touch_width_px": None,
                    "total_touch_targets": 0,
                    "console_errors": 0,
                    "page_errors": 0,
                    "http_ge_400": 0,
                    "request_failed": 0,
                    "splash_elements": 0,
                    "fullscreen_overlays": 0,
                    "h1_not_visible": 0,
                    "forbidden_word_hits": 0,
                    "robots_violations": 0,
                    "back_button_violations": 0,
                    "scroll_restoration_not_manual": 0,
                    "tech_token_hits": 0,
                    "tech_token_pages": [],
                    "unknown_korean_total": 0,
                    "unknown_korean_page_count": 0,
                    "footer_link_violations": 0,
                    "footer_mail_violations": 0,
                    "per_page": {},
                }

                for path in paths:
                    page = ctx.new_page()
                    console_errors: list[str] = []
                    page_errors: list[str] = []
                    http_errors: list[str] = []
                    req_failed: list[str] = []

                    page.on("console", lambda msg, bucket=console_errors: bucket.append(msg.text) if msg.type == "error" else None)
                    page.on("pageerror", lambda err, bucket=page_errors: bucket.append(str(err)))
                    page.on("response", lambda resp, bucket=http_errors: bucket.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None)
                    page.on("requestfailed", lambda req, bucket=req_failed: bucket.append(f"{req.url} {req.failure}"))

                    resp = page.goto(base + path, wait_until="load", timeout=20000)
                    status = resp.status if resp else None
                    if status is None or status >= 400:
                        http_errors.append(f"document {status} {path}")
                    page.wait_for_timeout(40)

                    m = page.evaluate(METRICS_JS)
                    m["http_status"] = status
                    m["console_errors"] = len(console_errors)
                    m["page_errors"] = len(page_errors)
                    m["http_errors"] = len(http_errors)
                    m["request_failed"] = len(req_failed)

                    agg["pages"] += 1
                    agg["total_touch_targets"] += m["touchTargets"]
                    if m["overflowPx"] > agg["max_overflow_px"]:
                        agg["max_overflow_px"] = m["overflowPx"]
                        agg["max_overflow_page"] = path
                    if agg["min_body_font_px"] is None or m["bodyFont"] < agg["min_body_font_px"]:
                        agg["min_body_font_px"] = m["bodyFont"]
                    if m["minTouchHeight"] is not None:
                        if agg["min_touch_height_px"] is None or m["minTouchHeight"] < agg["min_touch_height_px"]:
                            agg["min_touch_height_px"] = m["minTouchHeight"]
                            agg["min_touch_height_page"] = path
                            agg["min_touch_height_info"] = m["minHInfo"]
                    if m["minTouchWidth"] is not None:
                        if agg["min_touch_width_px"] is None or m["minTouchWidth"] < agg["min_touch_width_px"]:
                            agg["min_touch_width_px"] = m["minTouchWidth"]
                    agg["console_errors"] += len(console_errors)
                    agg["page_errors"] += len(page_errors)
                    agg["http_ge_400"] += len(http_errors)
                    agg["request_failed"] += len(req_failed)
                    agg["splash_elements"] += m["splashEls"]
                    agg["fullscreen_overlays"] += m["overlays"]
                    if not m["h1Visible"]:
                        agg["h1_not_visible"] += 1
                    agg["forbidden_word_hits"] += m["forbiddenCount"]
                    if m["robotsContent"] != "index,follow":
                        agg["robots_violations"] += 1
                    expected_back = 0 if path == "/" else 1
                    if m["backButtons"] != expected_back:
                        agg["back_button_violations"] += 1
                    if m["scrollRestoration"] != "manual":
                        agg["scroll_restoration_not_manual"] += 1
                    if m["noticeBanners"]:
                        agg["notice_banner_pages"] = agg.get("notice_banner_pages", 0) + 1
                    agg["ext_source_links_total"] = agg.get("ext_source_links_total", 0) + m["extSourceLinks"]
                    tech_total = sum(m["techTokens"].values())
                    agg["tech_token_hits"] += tech_total
                    if tech_total:
                        agg["tech_token_pages"].append({path: m["techTokens"]})
                    agg["unknown_korean_total"] += m["unknownKoreanCount"]
                    if m["unknownKoreanCount"]:
                        agg["unknown_korean_page_count"] += 1
                    if m["footerLinks"] != 4:
                        agg["footer_link_violations"] += 1
                    if m["footerMail"] != 1:
                        agg["footer_mail_violations"] += 1
                    is_guide_detail = path.startswith("/guide/") and path != "/guide/"
                    is_course_detail = path.startswith("/course/")
                    page_fail_src = None
                    if (is_guide_detail or is_course_detail) and m["extSourceLinks"] < 1:
                        page_fail_src = f"official source link missing (extSourceLinks={m['extSourceLinks']})"

                    page_fail = []
                    if m["overflowPx"] > 0:
                        page_fail.append(f"overflow {m['overflowPx']}px: {m['overflowers']}")
                    if m["bodyFont"] < 17:
                        page_fail.append(f"body font {m['bodyFont']}px < 17px")
                    if m["minTouchHeight"] is not None and m["minTouchHeight"] < 44:
                        page_fail.append(f"touch height {m['minTouchHeight']}px < 44px ({m['minHInfo']})")
                    if m["minTouchWidth"] is not None and m["minTouchWidth"] < 44:
                        page_fail.append(f"touch width {m['minTouchWidth']}px < 44px ({m['minWInfo']})")
                    if m["splashEls"] or m["overlays"]:
                        page_fail.append(f"splash/overlay detected (splash={m['splashEls']}, overlays={m['overlays']})")
                    if not m["h1Visible"]:
                        page_fail.append("h1 not visible at load")
                    if console_errors:
                        page_fail.append(f"console errors: {console_errors[:3]}")
                    if page_errors:
                        page_fail.append(f"page errors: {page_errors[:3]}")
                    if http_errors:
                        page_fail.append(f"http >=400: {http_errors[:3]}")
                    if req_failed:
                        page_fail.append(f"request failed: {req_failed[:3]}")
                    if m["robotsContent"] != "index,follow":
                        page_fail.append(f"robots meta = {m['robotsContent']!r} (expected index,follow)")
                    if m["forbiddenCount"]:
                        page_fail.append(f"forbidden word hits: {m['forbiddenCount']}")
                    if m["backButtons"] != expected_back:
                        page_fail.append(f"back button count {m['backButtons']} != {expected_back}")
                    if page_fail_src:
                        page_fail.append(page_fail_src)
                    ex_fail = extra_page_failures(path, m, exp)
                    agg["extra_checks"] = agg.get("extra_checks", 0) + 1
                    if ex_fail:
                        page_fail.extend(ex_fail)
                    else:
                        agg["extra_pass"] = agg.get("extra_pass", 0) + 1
                    if tech_total:
                        page_fail.append(f"visible tech token: {m['techTokens']}")
                    if m["footerLinks"] != 4:
                        page_fail.append(f"footer links {m['footerLinks']} != 4")
                    if m["footerMail"] != 1:
                        page_fail.append(f"footer mailto link {m['footerMail']} != 1")

                    if page_fail:
                        failures.append(f"[{vp['name']}] {path}: " + "; ".join(page_fail))
                        results["per_page_failures"].setdefault(f"{vp['name']} {path}", []).extend(page_fail)

                    agg["per_page"][path] = {
                        "overflowPx": m["overflowPx"],
                        "bodyFont": m["bodyFont"],
                        "minTouchHeight": m["minTouchHeight"],
                        "minTouchWidth": m["minTouchWidth"],
                        "touchTargets": m["touchTargets"],
                        "httpStatus": status,
                        "techTokens": m["techTokens"],
                        "unknownKorean": m["unknownKoreanCount"],
                    }
                    page.close()

                results["per_viewport"][vp["name"]] = agg
                ctx.close()

            # ── 2) 뒤로가기 스택 / 부모 폴백 / 스크롤 복원 ──
            ctx = browser.new_context(viewport={"width": 360, "height": 780})
            page = ctx.new_page()
            page.goto(base + "/region/", wait_until="load")
            page.click('a.region-tile[href="/region/gyeonggi/"]')
            page.wait_for_url(base + "/region/gyeonggi/")
            page.wait_for_load_state("load")
            page.click("a.course-card")
            page.wait_for_url(base + "/course/gyeonggi/yangpyeong/")
            page.wait_for_load_state("load")
            chain = [page.url]
            page.click("button[data-back]")
            page.wait_for_url(base + "/region/gyeonggi/")
            page.wait_for_load_state("load")
            chain.append(page.url)
            page.click("button[data-back]")
            page.wait_for_url(base + "/region/")
            page.wait_for_load_state("load")
            chain.append(page.url)
            page.click("button[data-back]")
            page.wait_for_url(base + "/")
            page.wait_for_load_state("load")
            chain.append(page.url)
            results["nav_tests"]["back_stack_chain"] = [u.replace(base, "") for u in chain]
            ok_chain = [u.replace(base, "") for u in chain] == [
                "/course/gyeonggi/yangpyeong/",
                "/region/gyeonggi/",
                "/region/",
                "/",
            ]
            if not ok_chain:
                failures.append(f"back stack chain unexpected: {chain}")
            page.close()

            # 부모 폴백: 스택이 빈 상태에서 바로 들어온 페이지
            ctx2 = browser.new_context(viewport={"width": 360, "height": 780})
            page2 = ctx2.new_page()
            page2.goto(base + "/region/seoul/", wait_until="load")
            page2.click("button[data-back]")
            page2.wait_for_url(base + "/region/")
            page2.wait_for_load_state("load")
            fb = page2.url.replace(base, "")
            results["nav_tests"]["fallback_parent"] = fb
            if fb != "/region/":
                failures.append(f"fallback parent unexpected: {fb}")
            page2.close()

            # 스크롤 복원
            ctx3 = browser.new_context(viewport={"width": 360, "height": 780})
            page3 = ctx3.new_page()
            page3.goto(base + "/guide/", wait_until="load")
            page3.evaluate("window.scrollTo(0, 400)")
            page3.wait_for_timeout(400)
            page3.evaluate("document.querySelector('a.guide-row').click()")
            page3.wait_for_url("**/guide/what-is-parkgolf/")
            page3.wait_for_load_state("load")
            page3.wait_for_timeout(120)
            page3.click("button[data-back]")
            page3.wait_for_url(base + "/guide/")
            page3.wait_for_load_state("load")
            page3.wait_for_timeout(200)
            restored_y = page3.evaluate("window.scrollY")
            results["nav_tests"]["scroll_restore_guide_list"] = {
                "expected_y": 400,
                "restored_y": restored_y,
                "ok": abs(restored_y - 400) <= 4,
            }
            if abs(restored_y - 400) > 4:
                failures.append(f"scroll restore failed: restored {restored_y} != 400")
            page3.close()
            ctx.close()
            ctx2.close()
            ctx3.close()

            # ── 3) 검색 + 필터 인터랙티브 테스트 (360px, 홈·/region/) ──
            filter_res, filter_fails = run_filter_tests(browser, base, exp)
            results["filter_tests"] = filter_res
            failures.extend(filter_fails)

            # ── 4) 스크린샷 3장 (360x780, 2x) ──
            SHOTS_DIR.mkdir(parents=True, exist_ok=True)
            shot_ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2)
            sp = shot_ctx.new_page()

            # (1) 홈: 테마 타일·검색/필터·표준 카드
            sp.goto(base + SHOT_HOME_PATH, wait_until="load")
            sp.wait_for_timeout(150)
            sp.evaluate("document.querySelector('[data-finder]').scrollIntoView({block: 'start'})")
            sp.evaluate("window.scrollBy(0, -130)")
            sp.wait_for_timeout(200)
            p1 = SHOTS_DIR / "pre-m360-home-search.png"
            sp.screenshot(path=str(p1))
            results["screenshots"].append(str(p1))

            # (2) 테마 페이지: 무료 파크골프장 (요약·배지·안내 상자·카드)
            sp.goto(base + SHOT_THEME_PATH, wait_until="load")
            sp.wait_for_timeout(150)
            p2 = SHOTS_DIR / "pre-m360-theme-free.png"
            sp.screenshot(path=str(p2))
            results["screenshots"].append(str(p2))

            # (3) 구장 상세: 구장 기본 정보 5항목 + 틀린 정보 알려주기 + 최종 확인일 (경주 2구장 — 주소 병기 포함)
            sp.goto(base + SHOT_COURSE_PATH, wait_until="load")
            sp.wait_for_timeout(150)
            sp.evaluate("document.getElementById('course-info').scrollIntoView({block: 'start'})")
            sp.evaluate("window.scrollBy(0, -112)")
            sp.wait_for_timeout(200)
            p3 = SHOTS_DIR / "pre-m360-course-enriched.png"
            sp.screenshot(path=str(p3))
            results["screenshots"].append(str(p3))

            # (4) 같은 구장 상세: 관련 이용 가이드 링크 + 공식 출처 슬롯
            sp.evaluate("document.getElementById('course-guide-title').scrollIntoView({block: 'start'})")
            sp.evaluate("window.scrollBy(0, -124)")
            sp.wait_for_timeout(200)
            p4 = SHOTS_DIR / "pre-m360-course-guides.png"
            sp.screenshot(path=str(p4))
            results["screenshots"].append(str(p4))

            sp.close()
            shot_ctx.close()
            browser.close()

            # ── 4) 요약 ──
            summary = {
                "max_overflow_px": {name: v["max_overflow_px"] for name, v in results["per_viewport"].items()},
                "max_overflow_page": {name: v["max_overflow_page"] for name, v in results["per_viewport"].items()},
                "min_body_font_px": {name: v["min_body_font_px"] for name, v in results["per_viewport"].items()},
                "min_touch_height_px": {name: v["min_touch_height_px"] for name, v in results["per_viewport"].items()},
                "min_touch_height_page": {name: v["min_touch_height_page"] for name, v in results["per_viewport"].items()},
                "min_touch_height_info": {name: v["min_touch_height_info"] for name, v in results["per_viewport"].items()},
                "min_touch_width_px": {name: v["min_touch_width_px"] for name, v in results["per_viewport"].items()},
                "console_errors": sum(v["console_errors"] for v in results["per_viewport"].values()),
                "page_errors": sum(v["page_errors"] for v in results["per_viewport"].values()),
                "http_ge_400": sum(v["http_ge_400"] for v in results["per_viewport"].values()),
                "request_failed": sum(v["request_failed"] for v in results["per_viewport"].values()),
                "splash_elements": sum(v["splash_elements"] for v in results["per_viewport"].values()),
                "fullscreen_overlays": sum(v["fullscreen_overlays"] for v in results["per_viewport"].values()),
                "h1_not_visible": sum(v["h1_not_visible"] for v in results["per_viewport"].values()),
                "forbidden_word_hits": sum(v["forbidden_word_hits"] for v in results["per_viewport"].values()),
                "robots_violations": sum(v["robots_violations"] for v in results["per_viewport"].values()),
                "robots_expected": "index,follow",
                "back_button_violations": sum(v["back_button_violations"] for v in results["per_viewport"].values()),
                "scroll_restoration_not_manual": sum(v["scroll_restoration_not_manual"] for v in results["per_viewport"].values()),
                "notice_banner_pages": sum(v.get("notice_banner_pages", 0) for v in results["per_viewport"].values()),
                "ext_source_links_total": sum(v.get("ext_source_links_total", 0) for v in results["per_viewport"].values()),
                "tech_token_hits": sum(v["tech_token_hits"] for v in results["per_viewport"].values()),
                "unknown_korean_total": sum(v["unknown_korean_total"] for v in results["per_viewport"].values()),
                "unknown_korean_page_count": sum(v["unknown_korean_page_count"] for v in results["per_viewport"].values()),
                "footer_link_violations": sum(v["footer_link_violations"] for v in results["per_viewport"].values()),
                "footer_mail_violations": sum(v["footer_mail_violations"] for v in results["per_viewport"].values()),
                "extra_checks": sum(v.get("extra_checks", 0) for v in results["per_viewport"].values()),
                "extra_pass": sum(v.get("extra_pass", 0) for v in results["per_viewport"].values()),
                "filter_test_steps": sum(len(x["steps"]) for x in results.get("filter_tests", {}).values()),
                "pages_tested": len(paths),
                "total_checks": len(paths) * len(run_vps),
                "failures": len(failures),
            }
            results["summary"] = summary
            results["failures"] = failures
            expected_notice = len(EXPECTED_NOTICE_SLUGS) * len(run_vps)
            results["notice_banner_check"] = {
                "expected": expected_notice,
                "observed": summary["notice_banner_pages"],
                "ok": summary["notice_banner_pages"] == expected_notice,
            }
            if summary["notice_banner_pages"] != expected_notice:
                failures.append(
                    f"notice banner page count {summary['notice_banner_pages']} != {expected_notice}"
                )
            results["failures"] = failures
            QA_DIR.mkdir(parents=True, exist_ok=True)
            report_name = "qa_report_pre_adsense.json" if full_run else f"qa_pre_adsense_{selected}.json"
            results["viewport_filter"] = selected
            (QA_DIR / report_name).write_text(
                json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )

            print("=== parkgolflink (파크골프링크) PRE-ADSENSE Playwright QA (PG-BENCHMARK-2SITES-PRE-POST-20261231 + PG-H4-PRE-ADSENSE) ===")
            print(f"pages x viewports: {len(paths)} x {len(run_vps)} = {summary['total_checks']} checks (filter={selected})")
            for name, v in results["per_viewport"].items():
                print(
                    f"[{name}] overflow max={v['max_overflow_px']}px"
                    f" | body font min={v['min_body_font_px']}px"
                    f" | touch height min={v['min_touch_height_px']}px"
                    f" | touch width min={v['min_touch_width_px']}px"
                    f" | console err={v['console_errors']} pageerr={v['page_errors']} http>=400={v['http_ge_400']}"
                    f" | splash={v['splash_elements']} overlays={v['fullscreen_overlays']}"
                    f" | forbidden={v['forbidden_word_hits']} robots_bad={v['robots_violations']}"
                    f" | tech_tokens={v['tech_token_hits']} footer_bad={v['footer_link_violations']}/{v['footer_mail_violations']}"
                    f" | 미확인={v['unknown_korean_total']} ({v['unknown_korean_page_count']}p)"
                )
            print("nav tests:", json.dumps(results["nav_tests"], ensure_ascii=False))
            print("screenshots:", results["screenshots"])
            print(f"FAILURES: {len(failures)}")
            for f in failures[:40]:
                print("  -", f)
            print("notice banner check:", json.dumps(results["notice_banner_check"], ensure_ascii=False))
            print(f"ext source links total: {summary['ext_source_links_total']}")
            print(f"visible tech token hits: {summary['tech_token_hits']} | 미확인 total: {summary['unknown_korean_total']} on {summary['unknown_korean_page_count']} page-checks")
            print(f"extra checks (pre-adsense): pass {summary['extra_pass']}/{summary['extra_checks']} | filter test steps: {summary['filter_test_steps']} | filter failures: {len(filter_fails)}")
            print(f"report: {QA_DIR / report_name}")
            return 1 if failures else 0

    finally:
        httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    sys.exit(main())
