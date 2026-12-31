#!/usr/bin/env python3
"""파크골프링크 (ParkGolfLink) — 정적 빌더 (로컬 전용, PG-BENCHMARK-2SITES-PRE-POST-20261231 + PG-H4-PRE-ADSENSE, 2026-12-31).

하는 일
  1. data/regions.json, data/guides.json, data/courses.json 을 읽고 검증한다.
  2. templates/ + assets/ 로 dist/ 를 만든다.
  3. 구장 페이지와 sitemap.xml 에는 status == "VERIFIED" 인 구장만 넣는다.
     NEED_REVIEW / UNVERIFIED 레코드는 어떤 필드도 출력물에 남지 않는다(누수 검사).
  4. 모든 HTML 에 index,follow(공개 색인)와 robots.txt Allow: / + Sitemap 을 넣는다.
  5. 금지어(1음절, U+C2FC)가 프로젝트 어디에도 없는지 검사한다.

실행:  python3 scripts/build.py
"""
from __future__ import annotations

import html
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
TEMPLATES = ROOT / "templates"
ASSETS = ROOT / "assets"
DIST = ROOT / "dist"
QA_DIR = ROOT / "qa"

# 실제 도메인 (GitHub Pages custom domain CNAME 과 같은 값).
# canonical·sitemap URL 은 실제 도메인으로 만들고, 2026-12-31 부터 공개 색인을 허용한다
# (모든 HTML index,follow + robots.txt Allow: / + Sitemap).
SITE_ORIGIN = "https://parkgolflink.kr"
SITE_DOMAIN = "parkgolflink.kr"

# 금지어: 1음절 'ㅅ+ㅏ+ㄴ' (U+C2FC). 이스케이프로만 표기해 소스에도 글자가 남지 않게 한다.
FORBIDDEN_CHAR = "\uc2fc"

EXPECTED_REGIONS = [
    "seoul", "gyeonggi", "incheon", "gangwon", "chungbuk", "chungnam", "daejeon",
    "sejong", "jeonbuk", "jeonnam", "gwangju", "gyeongbuk", "gyeongnam", "daegu",
    "busan", "ulsan", "jeju",
]

EXPECTED_GUIDES = [
    "what-is-parkgolf", "beginner-essentials", "how-to-choose-club", "ball-glove-shoes",
    "basic-rules", "score-calculation", "reservation-methods", "find-free-courses",
    "out-of-town-guide", "join-club", "tournament-guide", "winter-closure",
    "screen-parkgolf", "etiquette-manner", "faq",
]

ALLOWED_STATUS = {"VERIFIED", "NEED_REVIEW", "UNVERIFIED"}
RESERVATION_LABELS = {"예약 필수", "현장 선착순", "온라인 예약", "온라인·현장 혼합", "전화 문의", "미확인"}
NONRESIDENT_LABELS = {"가능", "제한", "제한·불가", "미확인"}
FEE_LABELS = {"무료", "유료", "미확인"}
SUMMARY_KEYS = ("reservation", "nonresident", "fee", "size")

ROBOTS_META = '<meta name="robots" content="index,follow">'
ROBOTS_NOINDEX_META = '<meta name="robots" content="noindex,nofollow">'
NOINDEX_META = '<meta name="robots" content="noindex'
# SNS(KakaoTalk·X 등) 공유 카드 기본 이미지 — assets/og-default.png (1200×630)
OG_IMAGE_PATH = "/assets/og-default.png"
OG_IMAGE_URL = SITE_ORIGIN + OG_IMAGE_PATH
OG_IMAGE_WIDTH, OG_IMAGE_HEIGHT = 1200, 630
OG_IMAGE_ALT = "파크골프링크 — 전국 파크골프장 예약·관외 이용·이용료·홀 수 안내"
OG_REQUIRED = ("og:title", "og:description", "og:image", "og:type", "og:url")
ROBOTS_TXT = "User-agent: *\nAllow: /\nSitemap: https://parkgolflink.kr/sitemap.xml\n"
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TOKEN_RE = re.compile(r"\{\{([A-Z0-9_]+)\}\}")

# PG-AI-COPYFIX-20270101 P0-4 — 모르는 값은 카드·목록에서 숨기고, 상세 4칸 요약처럼
# 자리를 꼭 보여야 하는 곳만 '전화 확인 필요' 한 가지 문구로 통일한다.
UNKNOWN_LABEL = "미확인"
PHONE_CHECK_LABEL = "전화 확인 필요"
PHONE_CHECK_DETAIL = "운영기관에 전화로 문의해 주세요"

# PG-AI-COPYFIX-20270101 — 4칸 요약 라벨·제목과 모르는 값 안내를 사람 말로.
# 2027-01-01 후속 라운드: 홈·지역·테마 목록 카드의 미니칸 라벨도 같은 라벨을 쓴다.
SUMMARY_LABELS = {
    "reservation": "예약",
    "nonresident": "타지역 주민",
    "fee": "이용료",
    "size": "홀 수",
}
UNKNOWN_CELL_DETAIL = {
    "reservation": "예약 방법은 전화로 확인해 주세요",
    "nonresident": "타지역 주민 이용 가능 여부는 전화로 확인해 주세요",
    "fee": "요금은 전화로 확인해 주세요",
    "size": "홀 수는 전화로 확인해 주세요",
}
# 값 라벨만 되풀이하는 요약 상세는 화면에서 뺀다.
RESERVATION_PLAIN_DETAILS = {"온라인 예약제", "온라인·현장 혼합 운영", "현장 선착순 입장", "전화 예약"}

# 공문서투 휴장일 문구를 사람 말로 바꿔 보여 준다(데이터는 그대로). 키는 구장 slug.
CLOSED_NOTE_DISPLAY = {
    "daegu-bullo-parkgolf": "정기 휴장일은 대구광역시의회 연구보고서에 없으니 방문 전 전화로 확인해 주세요",
    "chungnam-seosan-parkgolf": "휴관일 정보가 공유누리 공식 자료에 없으니 방문 전 전화로 확인해 주세요",
    "jeonbuk-iksan-mokcheon-parkgolf": (
        "익산시 조례상 휴관일은 노동절(5월 1일)이고, 매주 월요일 휴장 여부는 전화로 확인해 주세요"
    ),
    "jeonbuk-gunsan-susong-parkgolf": "정기 휴장일 정보가 공식 자료에 없으니 방문 전 전화로 확인해 주세요",
    "gyeongbuk-gumi-parkgolf": "정기 휴장일 정보가 공식 자료에 없으니 방문 전 전화로 확인해 주세요",
    "gyeongnam-jinju-songbaek-parkgolf": (
        "토·일·공휴일과 구장별 휴장일을 뺀 평일 예약 (요일별 휴장일은 전화로 확인해 주세요)"
    ),
    "gangwon-namdaecheon-parkgolf": "휴장일 정보가 공식 시설정보에 없으니 방문 전 전화로 확인해 주세요",
    "gyeonggi-seongjeo-parkgolf": "휴장일 정보가 공식 시설안내에 없으니 방문 전 전화로 확인해 주세요",
    "yangpyeong": "따로 정한 정기 휴장일 없음 (매일 09:00~18:00 운영)",
    "gumi-dongnak": "정기 휴관 없음 (평일·토·일·공휴일 운영)",
    "seoul-seonam-water-reclamation-parkgolf": (
        "매주 월요일, 설·추석 연휴, 동절기(1~3월) 휴장 (개장 4월 1일~12월 31일)"
    ),
    "gyeongnam-miryang-sanoe-parkgolf": (
        "매주 월요일, 설연휴 2일, 추석연휴 2일 (명절 휴무는 여건에 따라 조정·단축될 수 있습니다)"
    ),
}


def summary_item_is_unknown(item: dict) -> bool:
    return item.get("label") == UNKNOWN_LABEL or "확인 필요" in str(item.get("detail", ""))


def has_unknown_marker(text: str) -> bool:
    t = str(text or "")
    return UNKNOWN_LABEL in t or "확인 필요" in t


def clean_parking_text(text: str) -> str:
    """'가능 (…; 요금·면수 미확인)'에서 모르는 꼬리만 떼어 낸다(사실은 그대로)."""
    return re.sub(r"\s*;\s*요금(?:·면수)?\s*미확인\s*\)", ")", str(text or "")).strip()


def is_unknown_or_meta_line(text: str) -> bool:
    t = str(text or "").strip()
    if not t:
        return False
    if "일부 항목은 공식 출처에서 확인되지 않아" in t:
        return True
    return has_unknown_marker(t)


def display_sections(course: dict) -> list:
    """본문 섹션에서 모르는 값('미확인'·'확인 필요') 줄과 내부 메모를 빼고 보여 준다."""
    out = []
    for s in course["sections"]:
        ns = dict(s)
        if s.get("paragraphs") is not None:
            ns["paragraphs"] = [p for p in s["paragraphs"] if not is_unknown_or_meta_line(p)]
        if s.get("bullets") is not None:
            ns["bullets"] = [b for b in s["bullets"] if not is_unknown_or_meta_line(b)]
        if not (ns.get("paragraphs") or ns.get("bullets") or ns.get("tables")):
            continue
        out.append(ns)
    return out

DATA_DATE = "2026-12-31"


def korean_date(iso_date: str) -> str:
    """2026-12-31 → 2026년 12월 31일."""
    y, m, d = iso_date.split("-")
    return f"{int(y)}년 {int(m)}월 {int(d)}일"


MAILTO_TO = "gentlemcw@gmail.com"

# 테마별 구장 모음 (/theme/{slug}/) — 2026-12-31 공식정보 보강 데이터 기준.
THEMES = [
    {
        "slug": "free",
        "key": "free",
        "title": "무료 파크골프장",
        "chip": "무료",
        "desc": "이용료가 무료로 공식 확인된 구장",
        "intro": "이용료가 무료인 파크골프장 {n}곳입니다. 예약 방법, 관외 이용 여부, 홀 수, 주소를 구장마다 정리했습니다.",
    },
    {
        "slug": "non-resident",
        "key": "nonresident",
        "title": "관외 이용 가능 파크골프장",
        "chip": "관외 가능",
        "desc": "관외(타지역) 주민도 이용 가능한 구장",
        "intro": "거주 지역과 상관없이 이용할 수 있는 파크골프장 {n}곳입니다. 구장마다 온라인 예약이나 신분증 확인 같은 조건이 다릅니다.",
    },
    {
        "slug": "online-reservation",
        "key": "online",
        "title": "온라인 예약 가능 파크골프장",
        "chip": "온라인 예약",
        "desc": "온라인 예약·온라인 사전예약을 운영하는 구장",
        "intro": "온라인 예약이나 온라인 사전예약(추첨 포함)으로 접수하는 파크골프장 {n}곳입니다. 회원가입, 관내 주민 한정, 시간대별 인원 제한 같은 조건이 구장마다 다릅니다.",
    },
    {
        "slug": "open-monday",
        "key": "monday",
        "title": "월요일 여는 파크골프장",
        "chip": "월요일 운영",
        "desc": "월요일에 정기 휴장하지 않는 구장",
        "intro": "월요일에 문을 여는 파크골프장 {n}곳입니다. 정기 휴장일이 화요일·수요일이거나 따로 정한 휴장일이 없는 곳입니다. 월요일이 공휴일이면 다음 날 쉬는 구장(서울 월드컵공원 등)이 있고, 겨울이나 잔디 생육기간에는 운영시간이 줄거나 쉴 수 있습니다.",
    },
]

# PG-AI-COPYFIX-20270101 — 테마 타일 설명은 제목을 되풀이하지 않고 사람 말로 쓴다.
# 홈과 /region/ 목록의 테마 타일이 같은 설명을 쓰고, 테마 4페이지는 THEMES.desc 를 쓰지 않는다.
HOME_THEME_DESCS = {
    "free": "돈 내지 않고 칠 수 있는 곳",
    "non-resident": "타지역 주민도 갈 수 있는 곳",
    "online-reservation": "집에서 미리 예약할 수 있는 곳",
    "open-monday": "월요일에도 여는 곳",
}

# PG-AI-COPYFIX-20270101 P0-7 — 월요일 운영 여부가 공지마다 엇갈리는 구장.
# 월요일 운영 7곳 목록과 개수에서 빼고, 별도 '방문 전 전화 확인' 안내로 보여 준다.
MONDAY_PHONE_CHECK_NOTES = {
    "jeju-aradong-parkgolf": (
        "제주도 파크골프장 현황표에는 주간 정기 휴장일이 없지만, 다른 공지에는 화요일 휴장으로 안내되어 있습니다."
    ),
}


class BuildError(Exception):
    pass


def e(value) -> str:
    """HTML 텍스트/속성 이스케이프."""
    return html.escape("" if value is None else str(value), quote=True)


def render(template_name: str, **ctx) -> str:
    text = (TEMPLATES / template_name).read_text(encoding="utf-8")

    def sub(match: re.Match) -> str:
        key = match.group(1)
        if key not in ctx:
            raise BuildError(f"템플릿 {template_name} 에 넘길 값이 없습니다: {{{{{key}}}}}")
        return str(ctx[key])

    return TOKEN_RE.sub(sub, text)


def load_json(name: str) -> dict:
    path = DATA_DIR / name
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise BuildError(f"데이터 파일이 없습니다: {path}") from exc
    except json.JSONDecodeError as exc:
        raise BuildError(f"JSON 문법 오류 {path}: {exc}") from exc


# ───────────────────────────── 검증 ─────────────────────────────

def validate(regions: list, guides: list, courses: list) -> None:
    codes = [r["code"] for r in regions]
    if len(regions) != 17:
        raise BuildError(f"지역은 17개여야 합니다 (현재 {len(regions)}개)")
    if codes != EXPECTED_REGIONS:
        raise BuildError(f"지역 코드 순서/구성이 region17 과 다릅니다: {codes}")
    for r in regions:
        for key in ("code", "name", "short"):
            if not r.get(key):
                raise BuildError(f"지역 레코드에 {key} 가 없습니다: {r}")

    if len(guides) != 15:
        raise BuildError(f"가이드는 15편이어야 합니다 (현재 {len(guides)}편)")
    slugs = [g["slug"] for g in guides]
    if slugs != EXPECTED_GUIDES:
        raise BuildError(f"가이드 slug/순서가 guide15 와 다릅니다: {slugs}")
    for i, g in enumerate(guides, start=1):
        if g.get("order") != i:
            raise BuildError(f"가이드 order 가 연속이 아닙니다: {g['slug']} order={g.get('order')}")
        for key in ("title", "summary"):
            if not g.get(key):
                raise BuildError(f"가이드 {g['slug']} 에 {key} 가 없습니다")
        if not g.get("sections") and not g.get("table") and not g.get("faq"):
            raise BuildError(f"가이드 {g['slug']} 에 본문(섹션·표·FAQ)이 없습니다")
        for s in g.get("sections", []):
            if not s.get("heading") or not (s.get("body") or s.get("paragraphs") or s.get("bullets")):
                raise BuildError(f"가이드 {g['slug']} 에 heading/본문 없는 섹션이 있습니다")
        for f in g.get("faq", []):
            if not f.get("q") or not f.get("a"):
                raise BuildError(f"가이드 {g['slug']} 에 q/a 없는 FAQ 가 있습니다")
        srcs = g.get("official_sources") or []
        if not srcs:
            raise BuildError(f"가이드 {g['slug']} 에 official_sources 가 없습니다")
        for s in srcs:
            if not s.get("label") or not str(s.get("url", "")).startswith("http"):
                raise BuildError(f"가이드 {g['slug']} 의 공식 출처 항목이 잘못됐습니다: {s}")
        if not DATE_RE.match(str(g.get("checked_date", ""))):
            raise BuildError(f"가이드 {g['slug']} 의 checked_date 형식이 잘못됐습니다: {g.get('checked_date')}")
        for rel in g.get("related", []):
            if rel not in EXPECTED_GUIDES:
                raise BuildError(f"가이드 {g['slug']} 의 related 가 없는 slug 입니다: {rel}")

    seen_ids, seen_paths = set(), set()
    for c in courses:
        status = c.get("status")
        if status not in ALLOWED_STATUS:
            raise BuildError(f"구장 레코드 상태가 허용값이 아닙니다: {c.get('id')} status={status}")
        if c.get("region") not in codes:
            raise BuildError(f"구장 {c.get('id')} 의 region 이 없습니다: {c.get('region')}")
        if not SLUG_RE.match(str(c.get("slug", ""))):
            raise BuildError(f"구장 slug 형식이 잘못됐습니다: {c.get('slug')}")
        if c.get("id") in seen_ids:
            raise BuildError(f"구장 id 중복: {c.get('id')}")
        seen_ids.add(c.get("id"))
        path_key = (c["region"], c["slug"])
        if path_key in seen_paths:
            raise BuildError(f"구장 URL 경로 중복: {path_key}")
        seen_paths.add(path_key)

        if status != "VERIFIED":
            # 비공개 레코드는 출력 근거가 될 수 없으므로 필수 필드를 요구하지 않는다.
            # 단, 공개 레코드처럼 보이는 VERIFIED 값이 섞여 들어오지 않는지만 본다.
            continue

        for key in ("name", "verified_at"):
            if not c.get(key):
                raise BuildError(f"VERIFIED 구장 {c['id']} 에 {key} 가 없습니다")
        if not DATE_RE.match(c["verified_at"]):
            raise BuildError(f"VERIFIED 구장 {c['id']} 의 verified_at 형식이 잘못됐습니다")
        if c.get("checked_date") and not DATE_RE.match(str(c["checked_date"])):
            raise BuildError(f"VERIFIED 구장 {c['id']} 의 checked_date 형식이 잘못됐습니다")
        nb = c.get("notice_banner")
        if nb is not None and (not isinstance(nb, str) or not nb.strip()):
            raise BuildError(f"VERIFIED 구장 {c['id']} 의 notice_banner 형식이 잘못됐습니다")
        summary = c.get("summary") or {}
        for key in SUMMARY_KEYS:
            item = summary.get(key)
            if not isinstance(item, dict) or not item.get("label") or not item.get("detail"):
                raise BuildError(f"VERIFIED 구장 {c['id']} 의 summary.{key} 가 불완전합니다")
        if summary["reservation"]["label"] not in RESERVATION_LABELS:
            raise BuildError(f"{c['id']} 예약 라벨이 허용값이 아닙니다: {summary['reservation']['label']}")
        if summary["nonresident"]["label"] not in NONRESIDENT_LABELS:
            raise BuildError(f"{c['id']} 관외 라벨이 허용값이 아닙니다: {summary['nonresident']['label']}")
        if summary["fee"]["label"] not in FEE_LABELS:
            raise BuildError(f"{c['id']} 이용료 라벨이 허용값이 아닙니다: {summary['fee']['label']}")
        sources = c.get("official_sources") or []
        if not sources:
            raise BuildError(f"VERIFIED 구장 {c['id']} 에 official_sources 가 없습니다")
        for s in sources:
            if not s.get("name") or not str(s.get("url", "")).startswith("http"):
                raise BuildError(f"VERIFIED 구장 {c['id']} 의 공식 출처 항목이 잘못됐습니다: {s}")
        if not c.get("sections"):
            raise BuildError(f"VERIFIED 구장 {c['id']} 에 sections 가 없습니다")
        # 2026-12-31 공식정보 보강 필드 검증 (null 은 허용 — 화면에서 깔끔히 숨김)
        if c.get("open_monday") not in (True, False, None):
            raise BuildError(f"VERIFIED 구장 {c['id']} 의 open_monday 값이 잘못됐습니다: {c.get('open_monday')!r}")
        for key in ("address", "phone", "hours", "parking", "closed_note", "source_url"):
            val = c.get(key)
            if val is not None and (not isinstance(val, str) or not val.strip()):
                raise BuildError(f"VERIFIED 구장 {c['id']} 의 {key} 형식이 잘못됐습니다: {val!r}")
        if not c.get("closed_note"):
            raise BuildError(f"VERIFIED 구장 {c['id']} 에 closed_note 가 없습니다")
        if c.get("phone") is None and c.get("phone_detail"):
            raise BuildError(f"VERIFIED 구장 {c['id']} 는 phone 없이 phone_detail 만 있습니다")
        surls = c.get("source_urls")
        if not isinstance(surls, list) or not surls:
            raise BuildError(f"VERIFIED 구장 {c['id']} 에 source_urls 가 없습니다")
        for u in surls:
            if not str(u).startswith("http"):
                raise BuildError(f"VERIFIED 구장 {c['id']} 의 source_urls 항목이 잘못됐습니다: {u}")
        if c.get("source_url") and c["source_url"] not in surls:
            raise BuildError(f"VERIFIED 구장 {c['id']} 의 source_url 이 source_urls 에 없습니다")
        for d in c.get("phone_detail") or []:
            if not isinstance(d, dict) or not d.get("label") or not d.get("value"):
                raise BuildError(f"VERIFIED 구장 {c['id']} 의 phone_detail 항목이 잘못됐습니다: {d}")
        sec_ids = set()
        for s in c["sections"]:
            if not SLUG_RE.match(str(s.get("id", ""))) or not s.get("heading"):
                raise BuildError(f"VERIFIED 구장 {c['id']} 의 섹션 id/heading 이 잘못됐습니다: {s}")
            if s["id"] in sec_ids:
                raise BuildError(f"VERIFIED 구장 {c['id']} 섹션 id 중복: {s['id']}")
            sec_ids.add(s["id"])


# ───────────────────────────── 조각 렌더러 ─────────────────────────────

def paras_to_html(paragraphs) -> str:
    return "\n".join(f"<p>{e(p)}</p>" for p in (paragraphs or []))


def bullets_to_html(bullets) -> str:
    if not bullets:
        return ""
    lis = "\n".join(f"<li>{e(b)}</li>" for b in bullets)
    return f"<ul>\n{lis}\n</ul>"


def tables_to_html(tables) -> str:
    out = []
    for t in tables or []:
        thead_cells = "".join(f'<th scope="col">{e(h)}</th>' for h in t["thead"])
        body_rows = []
        for row in t["rows"]:
            cells = []
            for i, cell in enumerate(row):
                label = t["thead"][i] if i < len(t["thead"]) else ""
                cells.append(f'<td data-label="{e(label)}">{e(cell)}</td>')
            body_rows.append("<tr>" + "".join(cells) + "</tr>")
        out.append(
            '<div class="table-wrap"><table>'
            f'<caption>{e(t["caption"])}</caption>'
            f'<thead><tr>{thead_cells}</tr></thead>'
            f'<tbody>{"".join(body_rows)}</tbody>'
            "</table></div>"
        )
    return "\n".join(out)


def tone_for(key: str, label: str) -> str:
    if label in (UNKNOWN_LABEL, PHONE_CHECK_LABEL):
        return "muted"
    table = {
        ("reservation", "예약 필수"): "info",
        ("reservation", "온라인 예약"): "info",
        ("reservation", "온라인·현장 혼합"): "info",
        ("reservation", "현장 선착순"): "ok",
        ("nonresident", "가능"): "ok",
        ("nonresident", "제한"): "warn",
        ("nonresident", "제한·불가"): "warn",
        ("fee", "무료"): "ok",
        ("fee", "유료"): "warn",
    }
    return table.get((key, label), "info")


def summary_cell_display(course: dict, key: str) -> tuple[str, str, str, str]:
    """4칸 요약 한 칸 — 라벨은 사람 말로, 값 라벨만 되풀이하는 상세는 뺀다."""
    item = course["summary"][key]
    label = SUMMARY_LABELS[key]
    if summary_item_is_unknown(item):
        return label, PHONE_CHECK_LABEL, UNKNOWN_CELL_DETAIL[key], "muted"
    value = str(item["label"]).strip()
    detail = str(item["detail"]).strip()
    if key == "reservation":
        if detail in RESERVATION_PLAIN_DETAILS:
            detail = ""
        elif value == "전화 문의" and detail.startswith("전화문의(") and detail.endswith(")"):
            detail = detail[len("전화문의("):-1]
        elif detail.startswith("혼합(") and detail.endswith(")"):
            detail = detail[len("혼합("):-1]
    elif key == "nonresident":
        detail = detail.replace("관외(타지역) 주민", "타지역 주민").replace("관외(타지역)", "타지역 주민")
        detail = detail.replace(" — 조건은 공식 안내 확인", " · 조건은 공식 안내에서 확인해 주세요")
    elif key == "fee":
        if detail == value:
            detail = ""
        elif detail == f"{value}(사용료 없음)":
            detail = "사용료 없음"
        elif detail == f"{value} 개방":
            detail = ""
    elif key == "size":
        if detail == f"총 {value}":
            detail = ""
    return label, value, detail, tone_for(key, value)


def summary_card_html(course: dict) -> str:
    cells = []
    for key in SUMMARY_KEYS:
        label, value, detail, tone = summary_cell_display(course, key)
        detail_html = f'\n      <dd class="sum-cell__detail">{e(detail)}</dd>' if detail else ""
        cells.append(
            f'    <div class="sum-cell sum-cell--{tone}">\n'
            f'      <dt class="sum-cell__label">{e(label)}</dt>\n'
            f'      <dd class="sum-cell__value">{e(value)}</dd>'
            f"{detail_html}\n"
            "    </div>"
        )
    badge = course.get("discount_badge")
    badge_html = f'<span class="summary-card__discount">{e(badge)}</span>' if badge else ""
    return render(
        "partials/summary_card.html",
        CELLS="\n".join(cells),
        DISCOUNT_BADGE=badge_html,
    )


def source_slot_html(rows: list[tuple[str, str]]) -> str:
    rendered = "\n".join(
        render("partials/source_row.html", DT=e(dt), DD=dd) for dt, dd in rows
    )
    return render("partials/source_slot.html", ROWS=rendered)


def source_links_html(pairs: list[tuple[str, str]]) -> str:
    """공식 출처 외부 링크 — 새 탭 + noopener noreferrer."""
    out = []
    for name, url in pairs:
        out.append(
            f'<a class="source-link" href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(name)} ↗</a>'
            f'<span class="source-url">{e(url)}</span>'
        )
    return "".join(out)


def notice_banner_html(course: dict) -> str:
    text = course.get("notice_banner")
    if not text:
        return ""
    return render("partials/notice_banner.html", TEXT=e(text))


def mini_summary_html(course: dict) -> str:
    """목록 카드의 4칸 미니 요약 — 모르는 항목은 칸 자체를 넣지 않는다(P0-4)."""
    s = course["summary"]
    # 2027-01-01 후속 라운드: 구장 상세 '예약·요금 한눈에' 4칸과 라벨을 통일한다(SUMMARY_LABELS).
    items = ("reservation", "nonresident", "fee", "size")
    cells = []
    for key in items:
        label = SUMMARY_LABELS[key]
        item = s[key]
        if summary_item_is_unknown(item):
            continue
        cells.append(
            '<div class="mini-cell">'
            f'<span class="mini-cell__label">{e(label)}</span>'
            f'<span class="mini-cell__value t-{tone_for(key, item["label"])}">{e(item["label"])}</span>'
            "</div>"
        )
    return "".join(cells)


def theme_flags(course: dict) -> dict:
    """테마별 구장 분류 — 2026-12-31 공식 확인 데이터 기준.

    free         이용료 라벨이 '무료'
    nonresident  관외 이용 라벨이 '가능'
    online       예약 라벨이 온라인 예약/온라인·현장 혼합 이거나 reservation_type 에 '온라인' 포함
    monday       open_monday 가 True (공식 휴장일이 화·수요일이거나 정기 휴장일 없음)
    """
    s = course["summary"]
    rt = str(course.get("reservation_type") or "")
    label = s["reservation"]["label"]
    return {
        "free": s["fee"]["label"] == "무료",
        "nonresident": s["nonresident"]["label"] == "가능",
        "online": any(k in rt for k in ("온라인", "인터넷", "사전예약")) or label in ("온라인 예약", "온라인·현장 혼합"),
        "monday": course.get("open_monday") is True,
    }


def fee_card_line(course: dict) -> str:
    """카드 표준 한 줄: 2026년 12월 31일 확인 · 요금 {요금요약}. 요금을 모르면 요금 부분만 뺀다.

    2027-01-01 후속 라운드: '확인일 2026-12-31' → 페이지 상단 칩과 같은 '2026년 12월 31일 확인'.
    """
    confirmed = f"{korean_date(DATA_DATE)} 확인"
    fee_summary = (course.get("fee_summary") or "").strip()
    if not fee_summary or has_unknown_marker(fee_summary):
        fee_summary = course["summary"]["fee"]["label"]
    if has_unknown_marker(fee_summary):
        return confirmed
    return f"{confirmed} · 요금 {fee_summary}"


def course_search_text(course: dict, region: dict) -> str:
    parts = [course["name"], region["name"], region["short"], course.get("address") or ""]
    return " ".join(p for p in parts if p)


def digits_only(text: str) -> str:
    return re.sub(r"[^0-9+]", "", text or "")


def tel_href(phone: str) -> str | None:
    """대표전화 → tel: 링크용. '054-480-4924~4926' 처럼 범위면 앞 번호만 연결."""
    if not phone:
        return None
    head = re.split(r"[~,]", phone.strip())[0]
    num = digits_only(head)
    if len(num) < 7:
        return None
    return "tel:" + num


def course_cards_html(courses: list, region_by_code: dict) -> str:
    if not courses:
        return ""
    cards = []
    for c in courses:
        region = region_by_code[c["region"]]
        flags = theme_flags(c)
        addr = (c.get("address") or "").strip()
        addr_html = f'  <span class="course-card__addr">{e(addr)}</span>\n' if addr else ""
        line = fee_card_line(c)
        grid = mini_summary_html(c)
        grid_html = f'  <span class="course-card__grid">{grid}</span>\n' if grid else ""
        cards.append(
            f'<a class="course-card" href="/course/{e(c["region"])}/{e(c["slug"])}/" data-course'
            f' data-search="{e(course_search_text(c, region))}"'
            f' data-free="{"1" if flags["free"] else "0"}"'
            f' data-nonresident="{"1" if flags["nonresident"] else "0"}"'
            f' data-online="{"1" if flags["online"] else "0"}"'
            f' data-monday="{"1" if flags["monday"] else "0"}">\n'
            f'  <span class="course-card__top"><span class="course-card__name">{e(c["name"])}</span>'
            f'<span class="course-card__region">{e(region["name"])}</span></span>\n'
            f'  <span class="course-card__meta" title="{e(line)}">{e(line)}</span>\n'
            + addr_html
            + (f'  <span class="course-card__notice">{e(c["notice_banner"])}</span>\n' if c.get("notice_banner") else "")
            + grid_html
            + f'  <span class="course-card__more">자세히 보기 →</span>\n'
            "</a>"
        )
    return '<div class="course-list">\n' + "\n".join(cards) + "\n</div>"


def finder_html(total: int) -> str:
    """홈·지역 목록용 클라이언트 검색 + 조건 필터 (외부 라이브러리 없음)."""
    chips = ['<button type="button" class="chip is-active" data-filter="all" aria-pressed="true">전체</button>']
    for t in THEMES:
        chips.append(
            f'<button type="button" class="chip" data-filter="{e(t["key"])}" aria-pressed="false">{e(t["chip"])}</button>'
        )
    return render(
        "partials/finder.html",
        CHIPS="\n      ".join(chips),
        TOTAL=str(total),
    )


def finder_empty_html() -> str:
    return (
        '<p class="finder-empty" data-finder-empty role="status" hidden>'
        "조건에 맞는 구장이 없습니다. 검색어를 바꾸거나 다른 조건을 눌러 보세요."
        "</p>"
    )


def theme_tiles_html(theme_counts: dict, descs: dict | None = None) -> str:
    rows = []
    for t in THEMES:
        n = theme_counts.get(t["slug"], 0)
        desc = (descs or {}).get(t["slug"], t["desc"])
        rows.append(
            f'<li><a class="theme-tile" href="/theme/{e(t["slug"])}/">'
            f'<span class="theme-tile__title">{e(t["title"])}</span>'
            f'<span class="theme-tile__desc">{e(desc)}</span>'
            f'<span class="theme-tile__count">{n}곳</span></a></li>'
        )
    return '<ul class="theme-grid" aria-label="테마별 구장">\n' + "\n".join(rows) + "\n</ul>"


def guide_rows_html(guides: list, limit: int | None = None) -> str:
    rows = []
    for g in guides[:limit] if limit else guides:
        rows.append(
            f'<li><a class="guide-row" href="/guide/{e(g["slug"])}/">'
            f'<span class="guide-row__num" aria-hidden="true">{g["order"]:02d}</span>'
            f'<span class="guide-row__body"><span class="guide-row__title">{e(g["title"])}</span>'
            f'<span class="guide-row__summary">{e(g["summary"])}</span></span>'
            '<span class="guide-row__arrow" aria-hidden="true">→</span></a></li>'
        )
    return '<ol class="guide-list">\n' + "\n".join(rows) + "\n</ol>"


def region_tiles_html(regions: list, verified_counts: dict) -> str:
    rows = []
    for r in regions:
        n = verified_counts.get(r["code"], 0)
        zero = " is-zero" if not n else ""
        rows.append(
            f'<li><a class="region-tile" href="/region/{e(r["code"])}/" aria-label="{e(r["name"])} · {n}곳">'
            f'<span class="region-tile__short">{e(r["short"])}</span>'
            f'<span class="region-tile__count{zero}">{n}곳</span></a></li>'
        )
    return '<ul class="region-grid" aria-label="지역 목록">\n' + "\n".join(rows) + "\n</ul>"


DETAIL_PUNCT_RE = re.compile(r"[\s·・\-—–~〜,.。()\[\]{}'\"“”‘’…:;/%]+")


def detail_key(text) -> str:
    """중복 판정용 — 공백·문장부호를 빼고 붙여 쓴다."""
    return DETAIL_PUNCT_RE.sub("", str(text or "")).lower()


def detail_payload(line: str) -> str:
    """'라벨 — 값' 형태 불릿에서 값만 뗀다."""
    t = str(line)
    return t.split(" — ", 1)[1] if " — " in t else t


def closed_note_text(course: dict) -> str:
    """화면에 보여 줄 휴장일 문구 — 공문서투만 사람 말로 바꾸고 사실은 그대로."""
    note = (course.get("closed_note") or "").strip()
    return CLOSED_NOTE_DISPLAY.get(course["slug"], note)


# 보고서 투 문장 한 건만 사람 말로 바꿔 보여 준다(사실·숫자는 그대로).
DETAIL_LINE_REWRITES = {
    "지역(구미시 내) 소비 영수증 혜택: 1팀(1~4명) 기준 5만 원 이상 음식·숙박점 카드영수증 또는 현금영수증을 제시하면 사전 예약 없이 입장할 수 있다고 공식 안내에 적혀 있습니다(이용일 전일~당일 영수증).":
    "지역(구미시 내) 소비 영수증 혜택: 1팀(1~4명) 기준 5만 원 이상 음식·숙박점 카드영수증 또는 현금영수증을 내면 사전 예약 없이 입장할 수 있습니다(이용일 전일~당일 영수증).",
}


def is_generic_caution(text: str) -> bool:
    """출처 슬롯 한 줄 안내와 겹치는 상투적 주의 문장·편집 메모."""
    t = str(text or "").strip()
    if t.startswith("요금·예약·휴장일은 운영기관 사정으로") and "최신 안내를 확인하세요" in t:
        return True
    if t.startswith("운영시간·요금·예약 방식은 운영기관 사정으로") and "최신 안내를 확인하세요" in t:
        return True
    if "기준으로 정리했습니다" in t:
        return True
    if "기준입니다" in t and "최종 수정일" in t:
        return True
    return False


def detail_shown_pool(course: dict) -> list[str]:
    """4칸 요약·기본 정보·출처 한 줄에 이미 보이는 내용 — 본문에서 또 쓰지 않는다."""
    s = course["summary"]
    entries = []
    for key in SUMMARY_KEYS:
        if summary_item_is_unknown(s[key]):
            continue
        label, value, detail, _tone = summary_cell_display(course, key)
        entries += [label, value, detail, s[key].get("detail")]
    entries += [
        course.get("address"),
        course.get("hours"),
        clean_parking_text(course.get("parking") or ""),
        closed_note_text(course),
        course.get("notice_banner"),
        course.get("discount_badge"),
        "요금과 예약 방법은 바뀔 수 있습니다. 가기 전에 구장 안내를 확인해 주세요.",
    ]
    out = []
    for item in entries:
        k = detail_key(item)
        if k:
            out.append(k)
    return out


def course_detail_sections(course: dict) -> list[dict]:
    """구장 상세 본문 — 4칸 요약·기본 정보와 겹치는 줄을 걷어 내고 고유 사실만 남긴다.

    * 정기 휴장일·운영시간 섹션은 기본 정보의 쉬는 날·운영시간 줄이 이미 보여 준다.
    * 예약·관외 이용의 '예약 방식 — …' / '관외(타지역) 이용 — …' 불릿은 4칸 요약과 같다.
    * 이용요금 문단·할인 불릿·전화번호 불릿·방문 전 확인 상투 문장도 이미 보이는 내용이다.
    * 구장별 고유 정보(부별 운영시간·요금표·시설·운영수칙·예약 규칙·취소·참고 안내)는 그대로 둔다.
    """
    pool = detail_shown_pool(course)
    address_key = detail_key(course.get("address") or "")
    badge_key = detail_key(course.get("discount_badge") or "")
    phone_digits = []
    for val in [course.get("phone")] + [d.get("value") for d in (course.get("phone_detail") or [])]:
        dg = digits_only(val or "")
        if len(dg) >= 7:
            phone_digits.append(dg)

    kept = []
    for sec in display_sections(course):
        sid, heading = sec.get("id"), sec.get("heading")
        if heading in ("정기 휴장일", "운영시간"):
            continue
        if heading == "이용요일·운영시간·휴장일":
            # 당정근린공원처럼 이용요일·부별 시간·휴장일이 한 묶음인 고유 일정표는 통째로 둔다.
            kept.append({
                "id": sid,
                "heading": heading,
                "paragraphs": list(sec.get("paragraphs") or []),
                "bullets": list(sec.get("bullets") or []),
                "tables": list(sec.get("tables") or []),
            })
            continue
        paragraphs = [DETAIL_LINE_REWRITES.get(p, p) for p in (sec.get("paragraphs") or []) if not is_generic_caution(p)]
        bullets = list(sec.get("bullets") or [])
        tables = list(sec.get("tables") or [])

        new_bullets = []
        for b in bullets:
            payload = detail_payload(b)
            if b.startswith("예약 방식 — ") or b.startswith("관외(타지역) 이용 — "):
                continue
            if badge_key and detail_key(payload) == badge_key:
                continue
            dg = digits_only(b)
            if len(dg) >= 7 and any(pd in dg or dg in pd for pd in phone_digits):
                continue
            if sid == "facility" and b.startswith("홀 수 — "):
                continue
            pkey = detail_key(payload)
            if sid == "facility":
                if pkey and address_key and pkey in address_key:
                    continue
            else:
                if pkey and any(pkey == pe or (len(pkey) >= 4 and pkey in pe) for pe in pool):
                    continue
                if pkey and any(pkey in detail_key(p) for p in paragraphs):
                    continue
            new_bullets.append(b)

        new_paragraphs = []
        for p in paragraphs:
            pkey = detail_key(p)
            if any(pkey == pe or (len(pkey) >= 4 and pkey in pe) for pe in pool):
                continue
            new_paragraphs.append(p)

        if not (new_paragraphs or new_bullets or tables):
            continue
        kept.append({
            "id": sid,
            "heading": heading,
            "paragraphs": new_paragraphs,
            "bullets": new_bullets,
            "tables": tables,
        })
    return kept


def course_detail_html(course: dict) -> str:
    sections = course_detail_sections(course)
    if not sections:
        return ""
    blocks = []
    for s in sections:
        parts = [f'<section class="detail-block" id="{e(s["id"])}">', f'<h2>{e(s["heading"])}</h2>']
        if s.get("paragraphs"):
            parts.append(paras_to_html(s["paragraphs"]))
        if s.get("bullets"):
            parts.append(bullets_to_html(s["bullets"]))
        if s.get("tables"):
            parts.append(tables_to_html(s["tables"]))
        parts.append("</section>")
        blocks.append("\n".join(parts))
    return '<div class="detail">\n' + "\n".join(blocks) + "\n</div>"


def extra_source_links_html(urls: list[str]) -> str:
    """source_urls 중 official_sources 에 없는 추가 공식 페이지 — 도메인 라벨 링크."""
    out = []
    for url in urls:
        host = urlparse(url).netloc
        if host.startswith("www."):
            host = host[4:]
        out.append(
            f'<a class="source-link" href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(host)} ↗</a>'
            f'<span class="source-url">{e(url)}</span>'
        )
    return "".join(out)


def course_info_html(course: dict) -> str:
    """구장 상세 — 공식 확인 기본 정보 5항목(주소·대표전화·운영시간·주차·휴장일/월요일 운영).

    null(미확인) 항목은 줄 자체를 넣지 않는다.
    """
    rows: list[str] = []

    address = (course.get("address") or "").strip()
    if address:
        main, note = address, ""
        if " — " in address:
            main, note = address.split(" — ", 1)
        dd = e(main)
        if note:
            dd += f'<span class="info-note">{e(note)}</span>'
        rows.append(f'<div class="info-row"><dt>주소</dt><dd>{dd}</dd></div>')

    phone = (course.get("phone") or "").strip()
    if phone:
        href = tel_href(phone)
        main_tel = (
            f'<a class="info-tel" href="{e(href)}"><span class="info-tel__num">{e(phone)}</span></a>'
            if href else f'<span class="info-tel__num">{e(phone)}</span>'
        )
        extras = []
        for d in course.get("phone_detail") or []:
            val = str(d.get("value", "")).strip()
            if not val or digits_only(val) == digits_only(phone):
                continue
            h = tel_href(val)
            val_html = (
                f'<a class="info-tel" href="{e(h)}"><span class="info-tel__num">{e(val)}</span></a>'
                if h else f'<span class="info-tel__num">{e(val)}</span>'
            )
            extras.append(
                f'<span class="info-tel-item"><span class="info-tel-item__label">· {e(d.get("label"))}</span> {val_html}</span>'
            )
        dd = main_tel
        if extras:
            dd += '\n<span class="info-tel-list">' + "\n".join(extras) + "</span>"
        rows.append(f'<div class="info-row"><dt>대표전화</dt><dd>{dd}</dd></div>')

    hours = (course.get("hours") or "").strip()
    if hours:
        rows.append(f'<div class="info-row"><dt>운영시간</dt><dd>{e(hours)}</dd></div>')

    parking = clean_parking_text(course.get("parking") or "")
    if parking:
        rows.append(f'<div class="info-row"><dt>주차</dt><dd>{e(parking)}</dd></div>')

    closed_note = closed_note_text(course)
    if closed_note:
        monday = course.get("open_monday")
        if monday is True:
            badge = ' <span class="info-badge info-badge--ok">월요일 운영</span>'
        elif monday is False and "월요일" not in closed_note:
            # 휴장일 줄에 이미 '매주 월요일'이 있으면 배지로 또 쓰지 않는다.
            badge = ' <span class="info-badge info-badge--off">월요일 휴장</span>'
        else:
            badge = ""
        rows.append(
            f'<div class="info-row"><dt>쉬는 날</dt><dd>{e(closed_note)}{badge}</dd></div>'
        )

    name = course["name"]
    # 제목: [파크골프링크 정보수정] {구장명} — 공백은 %20, 구장명은 URL 인코딩
    mailto = f"mailto:{MAILTO_TO}?subject=%5B파크골프링크%20정보수정%5D%20{quote(name, safe='')}"
    return render(
        "partials/course_info.html",
        ROWS="\n".join(rows),
        MAILTO_HREF=e(mailto),
    )


def course_guides_html(course: dict, guide_by_slug: dict) -> str:
    """구장 상세 — 관련 이용 가이드 2~3개 (예약·관외·무료/입문)."""
    flags = theme_flags(course)
    slugs = ["reservation-methods", "out-of-town-guide"]
    slugs.append("find-free-courses" if flags["free"] else "beginner-essentials")
    items = "\n".join(
        f'    <li><a href="/guide/{e(slug)}/">{e(guide_by_slug[slug]["title"])}</a></li>'
        for slug in slugs
        if slug in guide_by_slug
    )
    return (
        '<section class="section" aria-labelledby="course-guide-title">\n'
        '  <div class="section__head">\n'
        '    <h2 class="section__title" id="course-guide-title">관련 이용 가이드</h2>\n'
        '  </div>\n'
        f'  <ul class="related-links">\n{items}\n  </ul>\n'
        "</section>"
    )


def theme_guide_links_html(guide_by_slug: dict) -> str:
    slugs = ["reservation-methods", "out-of-town-guide", "find-free-courses"]
    items = "\n".join(
        f'    <li><a href="/guide/{e(s)}/">{e(guide_by_slug[s]["title"])}</a></li>'
        for s in slugs
        if s in guide_by_slug
    )
    return f'<ul class="related-links">\n{items}\n  </ul>'


def note_box_html(label: str, body_html: str, tone: str = "") -> str:
    cls = "note-box" + (f" note-box--{tone}" if tone else "")
    return (
        f'<div class="{cls}" role="note">\n'
        f'  <p class="note-box__label">{e(label)}</p>\n'
        f"  {body_html}\n"
        "</div>"
    )


def theme_notes_html(slug: str, t_courses: list, guide_by_slug: dict, verified: list) -> str:
    """테마 페이지 안내 상자 — 꼭 알아야 할 사실과 예외만 한 번씩, 이용자 말로 적는다."""
    blocks: list[str] = []
    if slug == "free":
        # 무료 시범 운영 기간이 정해진 구장 (당정근린공원)
        body = (
            "<p>당정근린공원 파크골프장(하남)은 2027년 2월 28일까지 무료 시범 운영합니다. "
            "정식 운영은 2027년 5월 1일 예정입니다.</p>"
        )
        blocks.append(note_box_html("무료 시범 운영", body, "info"))
    elif slug == "open-monday":
        # 1) 공지가 엇갈려 월요일 운영이 확정되지 않은 구장 — 전화 확인 안내
        phone_lis = []
        for c in verified:
            note = MONDAY_PHONE_CHECK_NOTES.get(c["slug"])
            if not note:
                continue
            phone = (c.get("phone") or "").strip()
            phone_txt = (
                f" 월요일에 가려면 {phone}로 전화해 확인해 주세요."
                if phone
                else " 월요일에 가려면 운영기관에 전화해 확인해 주세요."
            )
            phone_lis.append(
                f'    <li><a class="inline-link" href="/course/{e(c["region"])}/{e(c["slug"])}/">{e(c["name"])}</a> — {e(note)}{e(phone_txt)}</li>'
            )
        if phone_lis:
            body = '<ul class="note-box__list">\n' + "\n".join(phone_lis) + "\n  </ul>"
            blocks.append(note_box_html("방문 전 전화 확인", body, "warn"))
        # 2) 월요일 일부만 쉬는 구장 (파주 심학산·성남시)
        partial = [
            c for c in verified
            if c.get("open_monday") is None
            and "월요일" in (c.get("closed_note") or "")
            and "일부" in (c.get("closed_note") or "")
        ]
        if partial:
            lis = []
            for c in partial:
                lis.append(
                    f'    <li><a class="inline-link" href="/course/{e(c["region"])}/{e(c["slug"])}/">{e(c["name"])}</a> — {e(c["closed_note"])}</li>'
                )
            cnt_txt = "두 곳" if len(partial) == 2 else f"{len(partial)}곳"
            body = (
                '<ul class="note-box__list">\n' + "\n".join(lis) + "\n  </ul>\n"
                f"  <p>이 {cnt_txt}은 매주 월요일이 아니라 일부 구장이나 일부 주에만 쉽습니다.</p>"
            )
            blocks.append(note_box_html("월요일 일부만 쉬는 곳", body, ""))
    return "\n".join(blocks)


def guide_table_html(table: dict) -> str:
    headers = table["headers"]
    thead = "".join(f'<th scope="col">{e(h)}</th>' for h in headers)
    body_rows = []
    for row in table["rows"]:
        cells = []
        for i, cell in enumerate(row):
            label = headers[i] if i < len(headers) else ""
            cells.append(f'<td data-label="{e(label)}">{e(cell)}</td>')
        body_rows.append("<tr>" + "".join(cells) + "</tr>")
    return (
        '<div class="table-wrap"><table>'
        f'<thead><tr>{thead}</tr></thead>'
        f'<tbody>{"".join(body_rows)}</tbody>'
        "</table></div>"
    )


def guide_faq_answer_html(text: str) -> str:
    """FAQ 답변 이스케이프 + 문의하기 링크 토큰만 허용."""
    out = e(text)
    return out.replace(
        "{{CONTACT_LINK}}",
        '<a class="inline-link" href="/contact.html">문의하기</a>',
    )


def guide_body_html(guide: dict) -> str:
    blocks = []
    i = 0
    if guide.get("table"):
        i += 1
        table_title = guide.get("table_title") or "표로 보기"
        blocks.append(
            f'<section class="guide-sec" id="sec-{i}">\n<h2>{e(table_title)}</h2>\n'
            f'{guide_table_html(guide["table"])}\n</section>'
        )
    for s in guide.get("sections", []):
        i += 1
        parts = [f'<section class="guide-sec" id="sec-{i}">', f"<h2>{e(s['heading'])}</h2>"]
        if s.get("body"):
            parts.append(f'<p>{e(s["body"])}</p>')
        if s.get("paragraphs"):
            parts.append(paras_to_html(s["paragraphs"]))
        if s.get("bullets"):
            parts.append(bullets_to_html(s["bullets"]))
        parts.append("</section>")
        blocks.append("\n".join(parts))
    if guide.get("faq"):
        i += 1
        if len(guide["faq"]) == 1:
            # 질문이 하나뿐이면 제목을 '자주 묻는 질문' 대신 그 질문으로 바꾼다.
            f = guide["faq"][0]
            blocks.append(
                f'<section class="guide-sec" id="faq">\n<h2>{e(f["q"])}</h2>\n'
                f'<p>{guide_faq_answer_html(f["a"])}</p>\n</section>'
            )
        else:
            items = []
            for f in guide["faq"]:
                items.append(
                    '<div class="faq-item">'
                    f'<h3 class="faq-q"><span class="faq-mark" aria-hidden="true">Q</span><span>{e(f["q"])}</span></h3>'
                    f'<p class="faq-a"><span class="faq-mark faq-mark--a" aria-hidden="true">A</span><span>{guide_faq_answer_html(f["a"])}</span></p>'
                    "</div>"
                )
            blocks.append(
                '<section class="guide-sec" id="faq">\n<h2>자주 묻는 질문</h2>\n'
                '<div class="faq-list">\n' + "\n".join(items) + "\n</div>\n</section>"
            )
    return "\n".join(blocks)


def header_html(active: str, back_parent: str | None) -> str:
    back = ""
    if back_parent is not None:
        back = render("partials/back_button.html", PARENT=e(back_parent))

    def cur(name: str) -> str:
        return ' aria-current="page"' if active == name else ""

    return render(
        "partials/header.html",
        BACK_BUTTON=back,
        NAV_HOME_CURRENT=cur("home"),
        NAV_REGION_CURRENT=cur("region"),
        NAV_GUIDE_CURRENT=cur("guide"),
        NAV_ABOUT_CURRENT=cur("about"),
    )


# ───────────────────────────── 빌드 ─────────────────────────────

class Builder:
    def __init__(self):
        self.written: list[str] = []
        self.sitemap_paths: list[str] = []
        self.extra_pages: list[str] = []

    def write_page(self, path: str, *, title: str, description: str, content: str,
                   active: str = "", back_parent: str | None = "/", extra_scripts: str = "",
                   og_type: str = "website") -> None:
        segs = [s for s in path.split("/") if s]
        depth = len(segs) if path.endswith("/") else max(len(segs) - 1, 0)
        root = "../" * depth
        doc = render(
            "base.html",
            ROBOTS_CONTENT="index,follow",
            TITLE=e(title),
            DESCRIPTION=e(description),
            CANONICAL=e(SITE_ORIGIN + path),
            OG_TYPE=e(og_type),
            OG_IMAGE=e(OG_IMAGE_URL),
            OG_IMAGE_ALT=e(OG_IMAGE_ALT),
            ROOT=root,
            HEADER=header_html(active, back_parent),
            CONTENT=content,
            FOOTER=render("partials/footer.html"),
            EXTRA_SCRIPTS=extra_scripts,
        )
        assert ROBOTS_META in doc, f"index,follow 메타 누락: {path}"
        assert NOINDEX_META not in doc, f"noindex 메타가 남아 있습니다: {path}"
        rel = path.lstrip("/")
        out = DIST / rel
        if path.endswith("/"):
            out = out / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(doc, encoding="utf-8")
        self.written.append(path)
        self.sitemap_paths.append(path)

    def write_404(self, *, title: str, description: str, content: str) -> None:
        """루트 404.html — GitHub Pages 가 없는 경로에 대해 그대로 내보내는 페이지.
        사이트 어느 깊이의 없는 주소에서도 에셋·링크가 열리도록 ROOT="/" 절대 경로를 쓴다.
        sitemap.xml 에 넣지 않고, 이 페이지만 noindex,nofollow 로 둔다."""
        doc = render(
            "base.html",
            ROBOTS_CONTENT="noindex,nofollow",
            TITLE=e(title),
            DESCRIPTION=e(description),
            CANONICAL=e(SITE_ORIGIN + "/404.html"),
            OG_TYPE="website",
            OG_IMAGE=e(OG_IMAGE_URL),
            OG_IMAGE_ALT=e(OG_IMAGE_ALT),
            ROOT="/",
            HEADER=header_html("", "/"),
            CONTENT=content,
            FOOTER=render("partials/footer.html"),
            EXTRA_SCRIPTS="",
        )
        assert ROBOTS_NOINDEX_META in doc, "404.html 에 noindex,nofollow 메타가 없습니다"
        assert ROBOTS_META not in doc, "404.html 에 index,follow 메타가 들어 있으면 안 됩니다"
        (DIST / "404.html").write_text(doc, encoding="utf-8")
        self.extra_pages = ["404.html"]


def scan_forbidden(base: Path) -> list[tuple[str, int]]:
    hits = []
    binary_ext = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".woff", ".woff2", ".pdf", ".zip", ".pyc"}
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        if ".git" in path.parts:
            continue
        if path.suffix.lower() in binary_ext:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        count = text.count(FORBIDDEN_CHAR)
        if count:
            hits.append((str(path.relative_to(base)), count))
    return hits


def leak_needles(excluded: list[dict]) -> list[str]:
    needles: set[str] = set()
    for c in excluded:
        for key in ("name", "id", "slug", "address", "note"):
            val = c.get(key)
            if val:
                needles.add(str(val))
        needles.add(f'/course/{c["region"]}/{c["slug"]}')
    return sorted(needles)


def leak_scan(excluded: list[dict]) -> list[tuple[str, str]]:
    needles = leak_needles(excluded)
    hits = []
    for path in sorted(DIST.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".html", ".xml", ".txt", ".json", ".css", ".js", ".svg"}:
            continue
        text = path.read_text(encoding="utf-8")
        for needle in needles:
            if needle and needle in text:
                hits.append((str(path.relative_to(DIST)), needle))
    return hits


def build() -> dict:
    regions_doc = load_json("regions.json")
    guides_doc = load_json("guides.json")
    courses_doc = load_json("courses.json")

    regions = regions_doc["regions"]
    guides = guides_doc["guides"]
    courses = courses_doc["courses"]

    validate(regions, guides, courses)

    region_by_code = {r["code"]: r for r in regions}
    verified = [c for c in courses if c["status"] == "VERIFIED"]
    excluded = [c for c in courses if c["status"] != "VERIFIED"]
    verified_by_region: dict[str, list] = {r["code"]: [] for r in regions}
    for c in verified:
        verified_by_region[c["region"]].append(c)
    verified_counts = {code: len(items) for code, items in verified_by_region.items()}

    theme_groups: dict[str, list] = {}
    for t in THEMES:
        theme_groups[t["slug"]] = [c for c in verified if theme_flags(c)[t["key"]]]
    theme_counts = {t["slug"]: len(theme_groups[t["slug"]]) for t in THEMES}
    guide_by_slug = {g["slug"]: g for g in guides}

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    shutil.copytree(ASSETS, DIST / "assets")

    b = Builder()
    counts = {"policy5": 0, "region17": 0, "region_index": 0, "guide15": 0, "guide_index": 0, "course": 0, "theme4": 0}

    # ── policy5 ──
    b.write_page(
        "/",
        title="파크골프링크 — 지역별 파크골프장 4칸 요약",

        description="전국 17개 시·도 파크골프장의 예약·관외 이용·이용료·홀 수를 공식 출처로 확인해 4칸 요약으로 정리합니다.",
        active="home",
        back_parent=None,
        content=render(
            "pages/home.html",
            DATA_DATE=e(DATA_DATE),
            STAT_COURSES=str(len(verified)),
            STAT_REGIONS=str(len(regions)),
            STAT_GUIDES=str(len(guides)),
            THEME_TILES=theme_tiles_html(theme_counts, HOME_THEME_DESCS),
            COURSE_FINDER=finder_html(len(verified)),
            VERIFIED_COURSES=course_cards_html(verified, region_by_code),
            FINDER_EMPTY=finder_empty_html(),
            REGION_TILES=region_tiles_html(regions, verified_counts),
            GUIDE_ROWS=guide_rows_html(guides, limit=6),
        ),
        extra_scripts='\n<script src="assets/filter.js" defer></script>',
    )
    counts["policy5"] += 1

    policy_pages = [
        ("/about.html", "소개 — 파크골프링크",
         "파크골프링크가 어떤 정보를 어떤 기준으로 정리하는지, 하지 않는 일과 정보 수정 방법을 소개합니다.", "pages/about.html", "about"),
        ("/contact.html", "문의하기 — 파크골프링크",
         "구장 정보 수정 요청, 새 구장 제보, 문의 이메일을 안내합니다.", "pages/contact.html", ""),
        ("/privacy.html", "개인정보처리방침 — 파크골프링크",
         "파크골프링크(ParkGolfLink)의 개인정보처리방침입니다.", "pages/privacy.html", ""),
        ("/terms.html", "이용약관·운영기준 — 파크골프링크",
         "파크골프링크(ParkGolfLink)의 이용약관과 정보 운영 기준입니다.", "pages/terms.html", ""),
    ]
    for path, title, desc, tpl, active in policy_pages:
        page_ctx = {"VERIFIED_COUNT": str(len(verified))} if tpl == "pages/about.html" else {}
        b.write_page(path, title=title, description=desc, content=render(tpl, **page_ctx), active=active, back_parent="/")
        counts["policy5"] += 1

    # ── region17 (+ index) ──
    b.write_page(
        "/region/",
        title="지역별 파크골프장 — 전국 17개 시·도 | 파크골프링크",
        description=f"전국 {len(regions)}개 시·도 파크골프장 {len(verified)}곳을 지역별로 정리했습니다. 지역 이름이나 구장명·지역 검색과 조건으로 원하는 구장을 찾아보세요.",
        active="region",
        back_parent="/",
        content=render(
            "pages/region_index.html",
            REGION_COUNT=str(len(regions)),
            VERIFIED_COUNT=str(len(verified)),
            CONFIRMED_LINE=e(f"{korean_date(DATA_DATE)} 확인"),
            REGION_TILES=region_tiles_html(regions, verified_counts),
            THEME_TILES=theme_tiles_html(theme_counts, HOME_THEME_DESCS),
            COURSE_FINDER=finder_html(len(verified)),
            VERIFIED_COURSES=course_cards_html(verified, region_by_code),
            FINDER_EMPTY=finder_empty_html(),
        ),
        extra_scripts='\n<script src="../assets/filter.js" defer></script>',
    )
    counts["region_index"] += 1

    for idx, r in enumerate(regions):
        code = r["code"]
        region_courses = verified_by_region[code]
        region_label = e(f'{r["short"]} 파크골프장 목록')
        if region_courses:
            course_block = (
                f'<section class="section" aria-label="{region_label}">\n'
                f"{course_cards_html(region_courses, region_by_code)}\n"
                "</section>"
            )
        else:
            course_block = (
                f'<section class="section" aria-label="{region_label}">\n'
                '<div class="empty-state">\n'
                '  <p class="empty-state__title">아직 등록된 구장이 없습니다</p>\n'
                f'  <p class="empty-state__body">{e(r["name"])}의 파크골프장 정보는 준비되는 대로 이 페이지에 올리겠습니다.</p>\n'
                '  <div class="empty-state__actions">\n'
                '    <a class="btn btn--sm" href="/guide/find-free-courses/">무료 구장 찾는 법</a>\n'
                '    <a class="btn btn--sm btn--ghost" href="/guide/out-of-town-guide/">관외 이용 주의점</a>\n'
                "  </div>\n"
                "</div>\n"
                "</section>"
            )

        if region_courses:
            source_rows = [
                ("공식 출처", "각 구장 페이지의 공식 출처 링크"),
                ("최종 확인일", DATA_DATE),
            ]
        else:
            source_rows = [
                ("공식 출처", "등록된 구장 없음"),
                ("최종 확인일", DATA_DATE),
            ]

        pager_links = []
        if idx > 0:
            prev = regions[idx - 1]
            pager_links.append(
                f'<a href="/region/{e(prev["code"])}/"><span class="pager__dir">← 이전 지역</span>'
                f'<span class="pager__name">{e(prev["name"])}</span></a>'
            )
        if idx < len(regions) - 1:
            nxt = regions[idx + 1]
            pager_links.append(
                f'<a class="is-next" href="/region/{e(nxt["code"])}/"><span class="pager__dir">다음 지역 →</span>'
                f'<span class="pager__name">{e(nxt["name"])}</span></a>'
            )
        pager = (
            '<nav class="pager" aria-label="지역 이동">\n' + "\n".join(pager_links) + "\n</nav>"
            if pager_links else ""
        )

        b.write_page(
            f"/region/{code}/",
            title=f"{r['name']} 파크골프장 — 지역별 구장 정보 | 파크골프링크",
            description=f"{r['name']}에 있는 파크골프장 {len(region_courses)}곳입니다. 예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다.",
            active="region",
            back_parent="/region/",
            content=render(
                "pages/region.html",
                REGION_NAME=e(r["name"]),
                REGION_SHORT=e(r["short"]),
                REGION_LEAD=e(
                    f"{r['short']}에 있는 파크골프장 {len(region_courses)}곳입니다. 예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다."
                ),
                CONFIRMED_LINE=e(f"{korean_date(DATA_DATE)} 확인"),
                COURSE_BLOCK=course_block,
                SOURCE_SLOT=source_slot_html(source_rows),
                PAGER=pager,
            ),
        )
        counts["region17"] += 1

    # ── guide15 (+ index) ──
    b.write_page(
        "/guide/",
        title="파크골프 이용 가이드 15편 | 파크골프링크",
        description="파크골프를 처음 시작할 때 궁금한 준비물, 기본 규칙, 점수 계산, 예약 방법, 관외 이용, 겨울철 휴장을 15편에 담은 이용 가이드.",
        active="guide",
        back_parent="/",
        content=render(
            "pages/guide_index.html",
            GUIDE_COUNT=str(len(guides)),
            DATA_DATE=e("2026-12-31"),
            GUIDE_ROWS=guide_rows_html(guides),
        ),
    )
    counts["guide_index"] += 1

    guide_by_slug = {g["slug"]: g for g in guides}
    for idx, g in enumerate(guides):
        related_html = "\n".join(
            f'    <li><a href="/guide/{e(slug)}/">{e(guide_by_slug[slug]["title"])}</a></li>'
            for slug in g.get("related", [])
            if slug in guide_by_slug
        )
        pager_links = []
        if idx > 0:
            prev = guides[idx - 1]
            pager_links.append(
                f'<a href="/guide/{e(prev["slug"])}/"><span class="pager__dir">← 이전 가이드</span>'
                f'<span class="pager__name">{e(prev["title"])}</span></a>'
            )
        if idx < len(guides) - 1:
            nxt = guides[idx + 1]
            pager_links.append(
                f'<a class="is-next" href="/guide/{e(nxt["slug"])}/"><span class="pager__dir">다음 가이드 →</span>'
                f'<span class="pager__name">{e(nxt["title"])}</span></a>'
            )
        pager = (
            '<nav class="pager" aria-label="가이드 이동">\n' + "\n".join(pager_links) + "\n</nav>"
            if pager_links else ""
        )
        guide_source_rows = [
            ("공식 출처", source_links_html([(s["label"], s["url"]) for s in g["official_sources"]])),
            ("최종 확인일", e(f'{g["checked_date"]} (공식 출처 대조 확인)')),
        ]
        b.write_page(
            f"/guide/{g['slug']}/",
            title=f"{g['title']} — 파크골프 가이드 | 파크골프링크",
            description=g["summary"],
            active="guide",
            back_parent="/guide/",
            content=render(
                "pages/guide.html",
                GUIDE_TITLE=e(g["title"]),
                GUIDE_SUMMARY=e(g["summary"]),
                GUIDE_NUM=str(g["order"]),
                GUIDE_TOTAL=str(len(guides)),
                CHECKED_DATE=e(g["checked_date"]),
                GUIDE_BODY=guide_body_html(g),
                SOURCE_SLOT=source_slot_html(guide_source_rows),
                RELATED=related_html,
                PAGER=pager,
            ),
            og_type="article",
        )
        counts["guide15"] += 1

    # ── course (VERIFIED only) ──
    for c in verified:
        r = region_by_code[c["region"]]
        source_links = source_links_html([(s["name"], s["url"]) for s in c["official_sources"]])
        official_urls = {s["url"] for s in c["official_sources"]}
        extra_urls = [u for u in c.get("source_urls") or [] if u not in official_urls]
        updated_dates = [s.get("page_updated") for s in c["official_sources"] if s.get("page_updated")]
        verified_text = c["verified_at"]
        if updated_dates:
            verified_text += f' · 공식 페이지 최신 수정일 {", ".join(updated_dates)}'
        course_source_rows = [("공식 출처", source_links)]
        if extra_urls:
            course_source_rows.append((f"추가 확인 출처 {len(extra_urls)}곳", extra_source_links_html(extra_urls)))
        course_source_rows.append(("최종 확인일", e(verified_text)))
        lead_line = (c.get("address") or "").strip()
        if not lead_line:
            lead_line = f'{r["name"]}에 있는 {c["name"]}입니다.'
        operator_chip = f'<span class="meta-chip">운영기관 {e(c["operator"])}</span>' if c.get("operator") else ""
        b.write_page(
            f"/course/{c['region']}/{c['slug']}/",
            title=f"{c['name']} — 예약·요금·홀 수 한눈에 | 파크골프링크",
            description=(
                f"{c['name']} ({r['name']})의 주소·대표전화·운영시간·주차·쉬는 날과 "
                "예약·타지역 주민 이용·이용료·홀 수를 정리했습니다."
            ),
            active="region",
            back_parent=f"/region/{c['region']}/",
            content=render(
                "pages/course.html",
                REGION_CODE=e(c["region"]),
                REGION_NAME=e(r["name"]),
                REGION_SHORT=e(r["short"]),
                COURSE_NAME=e(c["name"]),
                LEAD_LINE=e(lead_line),
                OPERATOR_CHIP=operator_chip,
                CONFIRMED_LINE=e(f'{korean_date(c["verified_at"])} 확인'),
                NOTICE_BANNER=notice_banner_html(c),
                SUMMARY_CARD=summary_card_html(c),
                INFO_CARD=course_info_html(c),
                DETAIL_BODY=course_detail_html(c),
                SOURCE_SLOT=source_slot_html(course_source_rows),
                RELATED_GUIDES=course_guides_html(c, guide_by_slug),
            ),
            og_type="article",
        )
        counts["course"] += 1

    # ── theme4 (/theme/{free,non-resident,online-reservation,open-monday}/) ──
    for t in THEMES:
        slug = t["slug"]
        t_courses = theme_groups[slug]
        n = len(t_courses)
        intro = t["intro"].format(n=n)
        notes_html = theme_notes_html(slug, t_courses, guide_by_slug, verified)
        theme_notes = f'<div class="theme-notes">\n{notes_html}\n</div>' if notes_html else ""
        theme_source_rows = [
            ("공식 출처", "각 구장 페이지의 공식 출처 링크"),
            ("최종 확인일", DATA_DATE),
        ]
        theme_label = e(f'{t["title"]} 목록')
        if t_courses:
            theme_course_block = (
                f'<section class="section" aria-label="{theme_label}">\n'
                f"{course_cards_html(t_courses, region_by_code)}\n"
                "</section>"
            )
        else:
            theme_course_block = (
                f'<section class="section" aria-label="{theme_label}">\n'
                '  <div class="empty-state"><p class="empty-state__title">아직 등록된 구장이 없습니다</p>'
                '<p class="empty-state__body">준비되는 대로 이 페이지에 올리겠습니다.</p></div>\n'
                "</section>"
            )
        b.write_page(
            f"/theme/{slug}/",
            title=f"{t['title']} {n}곳 — 테마별 구장 | 파크골프링크",
            description=intro,
            active="region",
            back_parent="/",
            content=render(
                "pages/theme.html",
                THEME_TITLE=e(t["title"]),
                THEME_INTRO=e(intro),
                CONFIRMED_LINE=e(f"{korean_date(DATA_DATE)} 확인"),
                THEME_NOTES=theme_notes,
                COURSE_BLOCK=theme_course_block,
                SOURCE_SLOT=source_slot_html(theme_source_rows),
                GUIDE_LINKS=theme_guide_links_html(guide_by_slug),
            ),
        )
        counts["theme4"] += 1

    # ── 404.html (사이트맵 제외 · 이 페이지만 noindex,nofollow) ──
    b.write_404(
        title="페이지를 찾을 수 없습니다 — 파크골프링크",
        description="찾으시는 페이지가 없거나 주소가 바뀌었습니다. 홈으로 가기와 구장 찾기 버튼으로 이동해 주세요.",
        content=render("pages/404.html"),
    )

    # ── GitHub Pages 설정 파일: CNAME / .nojekyll / robots.txt / sitemap.xml ──
    (DIST / "CNAME").write_text(SITE_DOMAIN + "\n", encoding="utf-8")
    (DIST / ".nojekyll").write_text("", encoding="utf-8")
    if (ROOT / "google86024c57f47f9ef7.html").exists():
        (DIST / "google86024c57f47f9ef7.html").write_text((ROOT / "google86024c57f47f9ef7.html").read_text(encoding="utf-8"), encoding="utf-8")
    (DIST / "robots.txt").write_text(ROBOTS_TXT, encoding="utf-8")

    sm = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path in b.sitemap_paths:
        sm.append(
            f"  <url><loc>{e(SITE_ORIGIN + path)}</loc><lastmod>2026-12-31</lastmod></url>"
        )
    sm.append("</urlset>")
    (DIST / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")

    # ── 안전 검사 ──
    leak_hits = leak_scan(excluded)
    if leak_hits:
        raise BuildError(f"NEED_REVIEW/UNVERIFIED 레코드가 출력물에 누수됐습니다: {leak_hits[:10]}")

    html_files = sorted(
        f for f in DIST.rglob("*.html")
        if not f.name.startswith("google") and f.name != "404.html"
    )
    missing_index = []
    noindex_left = []
    missing_og = []
    og_counts = {key: 0 for key in OG_REQUIRED}
    for p in html_files:
        text = p.read_text(encoding="utf-8")
        if ROBOTS_META not in text:
            missing_index.append(str(p.relative_to(DIST)))
        if NOINDEX_META in text:
            noindex_left.append(str(p.relative_to(DIST)))
        for key in OG_REQUIRED:
            if f'property="{key}"' in text:
                og_counts[key] += 1
            else:
                missing_og.append(f"{p.relative_to(DIST)}:{key}")
    if missing_index:
        raise BuildError(f"index,follow 메타가 없는 HTML: {missing_index}")
    if noindex_left:
        raise BuildError(f"noindex 메타가 남은 HTML: {noindex_left}")
    if missing_og:
        raise BuildError(f"OG 메타가 빠진 HTML: {missing_og[:10]}")
    if (DIST / "robots.txt").read_text(encoding="utf-8") != ROBOTS_TXT:
        raise BuildError("dist/robots.txt 가 공개 색인 설정과 다릅니다")

    # ── 404.html 검사: 존재 · noindex,nofollow · sitemap 제외 · 버튼 2개 ──
    page_404 = DIST / "404.html"
    if not page_404.exists():
        raise BuildError("dist/404.html 이 없습니다")
    t404 = page_404.read_text(encoding="utf-8")
    if ROBOTS_NOINDEX_META not in t404 or ROBOTS_META in t404:
        raise BuildError("404.html 의 robots 메타가 noindex,nofollow 가 아닙니다")
    if "/404.html" in (DIST / "sitemap.xml").read_text(encoding="utf-8"):
        raise BuildError("404.html 이 sitemap.xml 에 들어 있습니다")
    if 'href="/"' not in t404 or 'href="/region/"' not in t404:
        raise BuildError("404.html 에 홈/구장 찾기 버튼 링크가 없습니다")
    if f'property="og:image" content="{e(OG_IMAGE_URL)}"' not in t404:
        raise BuildError("404.html 에 og:image 가 없습니다")

    # ── og-default.png 검사: 존재 · PNG 서명 · 1200×630 ──
    og_png = DIST / "assets" / "og-default.png"
    if not og_png.exists():
        raise BuildError("dist/assets/og-default.png 이 없습니다")
    head = og_png.read_bytes()[:24]
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise BuildError("og-default.png 가 PNG 가 아닙니다")
    png_w = int.from_bytes(head[16:20], "big")
    png_h = int.from_bytes(head[20:24], "big")
    if (png_w, png_h) != (OG_IMAGE_WIDTH, OG_IMAGE_HEIGHT):
        raise BuildError(f"og-default.png 크기가 {png_w}x{png_h} 입니다 (1200x630 이어야 함)")

    forbidden_dist = scan_forbidden(DIST)
    if forbidden_dist:
        raise BuildError(f"dist 에 금지어가 있습니다: {forbidden_dist[:10]}")
    forbidden_all = scan_forbidden(ROOT)
    if forbidden_all:
        raise BuildError(f"프로젝트에 금지어가 있습니다: {forbidden_all[:10]}")

    # 페이지 수 기대값 검증
    assert counts["policy5"] == 5, counts
    assert counts["region17"] == 17, counts
    assert counts["region_index"] == 1, counts
    assert counts["guide15"] == 15, counts
    assert counts["guide_index"] == 1, counts
    assert counts["course"] == len(verified), counts
    assert counts["theme4"] == len(THEMES) == 4, counts
    assert len(html_files) == 5 + 1 + 17 + 1 + 15 + len(verified) + 4, len(html_files)
    assert len(b.sitemap_paths) == len(html_files), (len(b.sitemap_paths), len(html_files))

    if (DIST / "CNAME").read_text(encoding="utf-8") != SITE_DOMAIN + "\n":
        raise BuildError("dist/CNAME 이 도메인과 다릅니다")
    if not (DIST / ".nojekyll").exists():
        raise BuildError("dist/.nojekyll 이 없습니다")

    report = {
        "site_origin": SITE_ORIGIN,
        "site_domain": SITE_DOMAIN,
        "data_date": "2026-12-31",
        "counts": counts,
        "courses_total": len(courses),
        "courses_verified": len(verified),
        "courses_excluded": len(excluded),
        "excluded_statuses": sorted({c["status"] for c in excluded}),
        "excluded_leaked": len(leak_hits),
        "html_files": len(html_files),
        "sitemap_urls": len(b.sitemap_paths),
        "robots_txt": ROBOTS_TXT.rstrip("\n"),
        "robots_meta": "index,follow",
        "index_follow_ok": len(html_files) - len(missing_index),
        "noindex_meta_count": len(noindex_left),
        "index_meta_missing": len(missing_index),
        "forbidden_word_hits_dist": len(forbidden_dist),
        "forbidden_word_hits_project": len(forbidden_all),
        "og": {
            "required": list(OG_REQUIRED),
            "pages_with_all_og": sum(1 for _ in html_files) - len({x.split(":")[0] for x in missing_og}),
            "counts": og_counts,
            "og_image": OG_IMAGE_PATH,
            "og_image_url": OG_IMAGE_URL,
            "og_image_size": [png_w, png_h],
            "og_image_bytes": og_png.stat().st_size,
        },
        "page_404": {
            "path": "404.html",
            "robots_meta": "noindex,nofollow",
            "in_sitemap": False,
            "buttons": ["홈으로 가기 -> /", "구장 찾기 -> /region/"],
        },
        "notice_banners": len([c for c in verified if c.get("notice_banner")]),
        "notice_banner_slugs": [c["slug"] for c in verified if c.get("notice_banner")],
        "discount_badges": len([c for c in verified if c.get("discount_badge")]),
        "guides_verified": len([g for g in guides if g.get("status") == "VERIFIED"]),
        "themes": {t["slug"]: theme_counts[t["slug"]] for t in THEMES},
        "theme_paths": [f"/theme/{t['slug']}/" for t in THEMES],
        "theme_slugs": {t["slug"]: [c["slug"] for c in theme_groups[t["slug"]]] for t in THEMES},
        "region_counts": verified_counts,
        "enriched_fields_filled": {
            key: sum(1 for c in verified if c.get(key) not in (None, "", []))
            for key in ("address", "phone", "phone_detail", "hours", "parking", "open_monday", "closed_note", "source_urls")
        },
        "courses_by_batch": {
            "verified17": len([c for c in verified if str(c.get("batch", "")).startswith("H2-verified17")]),
            "phase1_verified": len([c for c in verified if c.get("batch") == "phase1-verified"]),
            "h4_candidate50": len([c for c in verified if str(c.get("batch", "")).startswith("H4-")]),
        },
        "sitemap_paths": b.sitemap_paths,
    }
    QA_DIR.mkdir(parents=True, exist_ok=True)
    (QA_DIR / "build_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print("=== parkgolflink (파크골프링크) build (PG-BENCHMARK-2SITES-PRE-POST-20261231 + PG-H4-PRE-ADSENSE, 2026-12-31) ===")
    print(f"policy5: {counts['policy5']}")
    print(f"region17: {counts['region17']} (+ index {counts['region_index']})")
    print(f"guide15: {counts['guide15']} (+ index {counts['guide_index']})")
    print(f"course: {counts['course']} VERIFIED / {len(excluded)} excluded (leaked {len(leak_hits)})")
    print(f"theme4: {counts['theme4']} → " + ", ".join(f"/theme/{t['slug']}/ {theme_counts[t['slug']]}곳" for t in THEMES))
    print(f"html files: {len(html_files)} / sitemap urls: {len(b.sitemap_paths)}")
    print("robots.txt: Allow: / + Sitemap: https://parkgolflink.kr/sitemap.xml")
    print(f"index,follow meta on all html: {len(html_files) - len(missing_index)}/{len(html_files)} (missing {len(missing_index)}, noindex left {len(noindex_left)})")
    print(f"og tags on all html: {og_counts['og:title']}/{len(html_files)} (og:title/og:description/og:image/og:type/og:url), og:image {OG_IMAGE_PATH} {png_w}x{png_h}")
    print("404.html: present, robots noindex,nofollow, not in sitemap (extra page, html count 93 unchanged)")
    print(f"forbidden word hits: dist={len(forbidden_dist)} project={len(forbidden_all)}")
    print(f"notice banners: {report['notice_banners']} / discount badges: {report['discount_badges']}")
    print(f"guides verified: {report['guides_verified']}/{len(guides)}")
    print("build OK")
    return report


def main() -> int:
    try:
        build()
    except BuildError as exc:
        print(f"BUILD ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
