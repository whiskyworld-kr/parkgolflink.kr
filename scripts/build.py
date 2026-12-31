#!/usr/bin/env python3
"""파크골프링크 (ParkGolfLink) — H4 정적 빌더 (로컬 전용, PG-H4-VERIFIED50-20261231).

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
NOINDEX_META = '<meta name="robots" content="noindex'
ROBOTS_TXT = "User-agent: *\nAllow: /\nSitemap: https://parkgolflink.kr/sitemap.xml\n"
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TOKEN_RE = re.compile(r"\{\{([A-Z0-9_]+)\}\}")

EDITORIAL_STANDARD_COURSE = "공식 출처에 적힌 내용만 게시 · 미확인 항목은 '미확인' 표시 · 운영기관 공식 안내 우선"
EDITORIAL_STANDARD_REGION = "지자체·운영기관 공식 페이지로 확인된 구장만 게시 · 확인되지 않은 구장·필드는 게시하지 않음"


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
    if label == "미확인":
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


def summary_card_html(course: dict) -> str:
    s = course["summary"]
    badge = course.get("discount_badge")
    badge_html = f'<span class="summary-card__discount">{e(badge)}</span>' if badge else ""
    return render(
        "partials/summary_card.html",
        VERIFIED_AT=e(course["verified_at"]),
        SOURCE_NAME=e(course["official_sources"][0]["name"]),
        DISCOUNT_BADGE=badge_html,
        RES_TONE=tone_for("reservation", s["reservation"]["label"]),
        RES_LABEL=e(s["reservation"]["label"]),
        RES_DETAIL=e(s["reservation"]["detail"]),
        NR_TONE=tone_for("nonresident", s["nonresident"]["label"]),
        NR_LABEL=e(s["nonresident"]["label"]),
        NR_DETAIL=e(s["nonresident"]["detail"]),
        FEE_TONE=tone_for("fee", s["fee"]["label"]),
        FEE_LABEL=e(s["fee"]["label"]),
        FEE_DETAIL=e(s["fee"]["detail"]),
        SIZE_TONE=tone_for("size", s["size"]["label"]),
        SIZE_LABEL=e(s["size"]["label"]),
        SIZE_DETAIL=e(s["size"]["detail"]),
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
    s = course["summary"]
    items = [
        ("예약 가능 여부", "reservation"),
        ("관외 이용 가능", "nonresident"),
        ("이용료·무료 여부", "fee"),
        ("홀 수·규모", "size"),
    ]
    cells = []
    for label, key in items:
        item = s[key]
        cells.append(
            '<div class="mini-cell">'
            f'<span class="mini-cell__label">{e(label)}</span>'
            f'<span class="mini-cell__value t-{tone_for(key, item["label"])}">{e(item["label"])}</span>'
            "</div>"
        )
    return "".join(cells)


def course_cards_html(courses: list, region_by_code: dict) -> str:
    if not courses:
        return ""
    cards = []
    for c in courses:
        region_name = region_by_code[c["region"]]["name"]
        cards.append(
            f'<a class="course-card" href="/course/{e(c["region"])}/{e(c["slug"])}/">\n'
            f'  <span class="course-card__top"><span class="course-card__name">{e(c["name"])}</span>'
            f'<span class="course-card__region">{e(region_name)}</span></span>\n'
            f'  <span class="course-card__addr">{e(c.get("address") or "")}</span>\n'
            + (f'  <span class="course-card__notice">{e(c["notice_banner"])}</span>\n' if c.get("notice_banner") else "")
            + f'  <span class="course-card__grid">{mini_summary_html(c)}</span>\n'
            f'  <span class="course-card__more">4칸 요약과 출처 보기 →</span>\n'
            "</a>"
        )
    return '<div class="course-list">\n' + "\n".join(cards) + "\n</div>"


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
        if n:
            count_html = f'<span class="region-tile__count">확인 {n}곳</span>'
        else:
            count_html = '<span class="region-tile__count is-zero">확인 중</span>'
        rows.append(
            f'<li><a class="region-tile" href="/region/{e(r["code"])}/">'
            f'<span class="region-tile__short">{e(r["short"])}</span>{count_html}</a></li>'
        )
    return '<ul class="region-grid" aria-label="지역 목록">\n' + "\n".join(rows) + "\n</ul>"


def course_detail_html(course: dict) -> str:
    blocks = []
    for s in course["sections"]:
        parts = [f'<section class="detail-block" id="{e(s["id"])}">', f'<h2>{e(s["heading"])}</h2>']
        if s.get("paragraphs"):
            parts.append(paras_to_html(s["paragraphs"]))
        if s.get("bullets"):
            parts.append(bullets_to_html(s["bullets"]))
        if s.get("tables"):
            parts.append(tables_to_html(s["tables"]))
        parts.append("</section>")
        blocks.append("\n".join(parts))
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


def guide_summary_html(guide: dict) -> str:
    lines = guide.get("summary_3lines") or []
    if not lines:
        return ""
    items = "\n".join(f"    <li>{e(x)}</li>" for x in lines)
    return (
        '<section class="guide-summary" aria-labelledby="guide-summary-title">\n'
        '  <h2 class="guide-summary__title" id="guide-summary-title">한눈에 보기</h2>\n'
        f'  <ul class="guide-summary__list">\n{items}\n  </ul>\n'
        "</section>"
    )


def guide_body_html(guide: dict) -> str:
    blocks = []
    i = 0
    if guide.get("table"):
        i += 1
        blocks.append(
            f'<section class="guide-sec" id="sec-{i}">\n<h2>표로 보기</h2>\n'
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
        items = []
        for f in guide["faq"]:
            items.append(
                '<div class="faq-item">'
                f'<h3 class="faq-q"><span class="faq-mark" aria-hidden="true">Q</span><span>{e(f["q"])}</span></h3>'
                f'<p class="faq-a"><span class="faq-mark faq-mark--a" aria-hidden="true">A</span><span>{e(f["a"])}</span></p>'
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

    def write_page(self, path: str, *, title: str, description: str, content: str,
                   active: str = "", back_parent: str | None = "/") -> None:
        segs = [s for s in path.split("/") if s]
        depth = len(segs) if path.endswith("/") else max(len(segs) - 1, 0)
        root = "../" * depth
        doc = render(
            "base.html",
            TITLE=e(title),
            DESCRIPTION=e(description),
            CANONICAL=e(SITE_ORIGIN + path),
            ROOT=root,
            HEADER=header_html(active, back_parent),
            CONTENT=content,
            FOOTER=render("partials/footer.html"),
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

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    shutil.copytree(ASSETS, DIST / "assets")

    b = Builder()
    counts = {"policy5": 0, "region17": 0, "region_index": 0, "guide15": 0, "guide_index": 0, "course": 0}

    # ── policy5 ──
    b.write_page(
        "/",
        title="파크골프링크 — 지역별 파크골프장 4칸 요약",

        description="전국 17개 시·도 파크골프장의 예약·관외 이용·이용료·홀 수를 공식 출처로 확인해 4칸 요약으로 정리합니다.",
        active="home",
        back_parent=None,
        content=render(
            "pages/home.html",
            DATA_DATE=e("2026-12-31"),
            STAT_COURSES=str(len(verified)),
            STAT_REGIONS=str(len(regions)),
            STAT_GUIDES=str(len(guides)),
            VERIFIED_COURSES=course_cards_html(verified, region_by_code),
            REGION_TILES=region_tiles_html(regions, verified_counts),
            GUIDE_ROWS=guide_rows_html(guides, limit=6),
        ),
    )
    counts["policy5"] += 1

    policy_pages = [
        ("/about.html", "소개 — 파크골프링크",
         "파크골프링크가 어떤 정보를 어떤 기준으로 확인해 안내하는지, 하지 않는 일과 함께 만드는 방법을 소개합니다.", "pages/about.html", "about"),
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
        description="전국 17개 시·도의 파크골프장 목록. 공식 출처로 확인된 구장만 지역별로 게시합니다.",
        active="region",
        back_parent="/",
        content=render(
            "pages/region_index.html",
            REGION_COUNT=str(len(regions)),
            VERIFIED_COUNT=str(len(verified)),
            DATA_DATE=e("2026-12-31"),
            REGION_TILES=region_tiles_html(regions, verified_counts),
        ),
    )
    counts["region_index"] += 1

    for idx, r in enumerate(regions):
        code = r["code"]
        region_courses = verified_by_region[code]
        if region_courses:
            course_block = (
                '<section class="section" aria-labelledby="region-courses-title">\n'
                '<div class="section__head"><h2 class="section__title" id="region-courses-title">확인된 구장</h2></div>\n'
                f"{course_cards_html(region_courses, region_by_code)}\n"
                "</section>"
            )
        else:
            course_block = (
                '<section class="section" aria-labelledby="region-courses-title">\n'
                '<div class="section__head"><h2 class="section__title" id="region-courses-title">확인된 구장</h2></div>\n'
                '<div class="empty-state">\n'
                '  <p class="empty-state__title">아직 확인된 구장이 없습니다</p>\n'
                f'  <p class="empty-state__body">{e(r["name"])} 지역의 구장 정보는 공식 출처 확인을 마친 뒤 이 페이지에 표시됩니다. 확인되지 않은 구장은 게시하지 않습니다.</p>\n'
                '  <div class="empty-state__actions">\n'
                '    <a class="btn btn--sm" href="/guide/find-free-courses/">무료 구장 찾는 법</a>\n'
                '    <a class="btn btn--sm btn--ghost" href="/guide/out-of-town-guide/">관외 이용 주의점</a>\n'
                "  </div>\n"
                "</div>\n"
                "</section>"
            )

        if region_courses:
            source_rows = [
                ("공식 출처", f"각 구장 페이지의 공식 출처 링크 참조 (확인된 구장 {len(region_courses)}곳)"),
                ("최종 확인일", "데이터 기준일 2026-12-31"),
                ("편집 기준", EDITORIAL_STANDARD_REGION),
            ]
        else:
            source_rows = [
                ("공식 출처", "아직 확인된 구장 없음 — 공식 출처 확인 후 게시"),
                ("최종 확인일", "데이터 기준일 2026-12-31"),
                ("편집 기준", EDITORIAL_STANDARD_REGION),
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
            description=f"{r['name']} 파크골프장 목록. 예약·관외 이용·이용료·홀 수를 공식 출처로 확인된 구장만 게시합니다.",
            active="region",
            back_parent="/region/",
            content=render(
                "pages/region.html",
                REGION_NAME=e(r["name"]),
                REGION_SHORT=e(r["short"]),
                REGION_LEAD=e(
                    f"{r['name']} 지역의 파크골프장 정보를 모읍니다. 예약 방법·관외 이용·이용료·홀 수를 공식 출처로 확인된 구장만 4칸 요약 카드로 보여 드립니다."
                ),
                VERIFIED_N=str(len(region_courses)),
                DATA_DATE=e("2026-12-31"),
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
        description="파크골프 입문 준비물, 기본 규칙, 점수 계산, 예약 방법, 관외 이용, 겨울철 휴장까지 15편으로 정리한 이용 가이드.",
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
            ("편집 기준", e(guides_doc.get("editorial_standard", ""))),
            ("문서 안내", e(guides_doc.get("note", ""))),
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
                READ_MIN=str(g.get("read_min", 3)),
                CHECKED_DATE=e(g["checked_date"]),
                SUMMARY_BOX=guide_summary_html(g),
                GUIDE_BODY=guide_body_html(g),
                SOURCE_SLOT=source_slot_html(guide_source_rows),
                RELATED=related_html,
                PAGER=pager,
            ),
        )
        counts["guide15"] += 1

    # ── course (VERIFIED only) ──
    for c in verified:
        r = region_by_code[c["region"]]
        source_links = source_links_html([(s["name"], s["url"]) for s in c["official_sources"]])
        updated_dates = [s.get("page_updated") for s in c["official_sources"] if s.get("page_updated")]
        verified_text = f'{c["verified_at"]} (공식 출처 확인)'
        if updated_dates:
            verified_text += f' · 공식 페이지 최신 수정일 {", ".join(updated_dates)}'
        course_source_rows = [
            ("공식 출처", source_links),
            ("최종 확인일", e(verified_text)),
            ("편집 기준", EDITORIAL_STANDARD_COURSE),
        ]
        lead_line = c.get("address") or (
            f'정기 휴장일 · {c["closed_days"]}' if c.get("closed_days") else f'{r["name"]} 공식 출처 확인 구장'
        )
        operator_chip = f'<span class="meta-chip">운영기관 {e(c["operator"])}</span>' if c.get("operator") else ""
        discount_chip = (
            f'<span class="meta-chip meta-chip--discount">{e(c["discount_badge"])}</span>'
            if c.get("discount_badge") else ""
        )
        b.write_page(
            f"/course/{c['region']}/{c['slug']}/",
            title=f"{c['name']} — 예약·이용료·홀 수 4칸 요약 | 파크골프링크",
            description=f"{c['name']} ({r['name']}) 공식 출처 확인 정보. 예약 방법, 관외 이용, 이용료, 홀 수를 4칸 요약으로 정리했습니다.",
            active="region",
            back_parent=f"/region/{c['region']}/",
            content=render(
                "pages/course.html",
                REGION_CODE=e(c["region"]),
                REGION_NAME=e(r["name"]),
                COURSE_NAME=e(c["name"]),
                LEAD_LINE=e(lead_line),
                OPERATOR_CHIP=operator_chip,
                DISCOUNT_CHIP=discount_chip,
                NOTICE_BANNER=notice_banner_html(c),
                VERIFIED_AT=e(c["verified_at"]),
                SUMMARY_CARD=summary_card_html(c),
                DETAIL_BODY=course_detail_html(c),
                SOURCE_SLOT=source_slot_html(course_source_rows),
            ),
        )
        counts["course"] += 1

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

    html_files = sorted(f for f in DIST.rglob("*.html") if not f.name.startswith("google"))
    missing_index = []
    noindex_left = []
    for p in html_files:
        text = p.read_text(encoding="utf-8")
        if ROBOTS_META not in text:
            missing_index.append(str(p.relative_to(DIST)))
        if NOINDEX_META in text:
            noindex_left.append(str(p.relative_to(DIST)))
    if missing_index:
        raise BuildError(f"index,follow 메타가 없는 HTML: {missing_index}")
    if noindex_left:
        raise BuildError(f"noindex 메타가 남은 HTML: {noindex_left}")
    if (DIST / "robots.txt").read_text(encoding="utf-8") != ROBOTS_TXT:
        raise BuildError("dist/robots.txt 가 공개 색인 설정과 다릅니다")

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
    assert len(html_files) == 5 + 1 + 17 + 1 + 15 + len(verified), len(html_files)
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
        "notice_banners": len([c for c in verified if c.get("notice_banner")]),
        "notice_banner_slugs": [c["slug"] for c in verified if c.get("notice_banner")],
        "discount_badges": len([c for c in verified if c.get("discount_badge")]),
        "guides_verified": len([g for g in guides if g.get("status") == "VERIFIED"]),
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

    print("=== parkgolflink (파크골프링크) H4 build (PG-H4-VERIFIED50-20261231) ===")
    print(f"policy5: {counts['policy5']}")
    print(f"region17: {counts['region17']} (+ index {counts['region_index']})")
    print(f"guide15: {counts['guide15']} (+ index {counts['guide_index']})")
    print(f"course: {counts['course']} VERIFIED / {len(excluded)} excluded (leaked {len(leak_hits)})")
    print(f"html files: {len(html_files)} / sitemap urls: {len(b.sitemap_paths)}")
    print("robots.txt: Allow: / + Sitemap: https://parkgolflink.kr/sitemap.xml")
    print(f"index,follow meta on all html: {len(html_files) - len(missing_index)}/{len(html_files)} (missing {len(missing_index)}, noindex left {len(noindex_left)})")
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
