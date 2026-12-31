#!/usr/bin/env python3
"""PG-H4 후보 병합 (2026-12-31).

입력
  - /workspace/downloads/parkgolf_h4_20261231/courses_50_candidates.json
    (보리가 공식 출처로 확인해 넘긴 VERIFIED_CANDIDATE 50건 + excluded_need_review 21건)
  - data/courses.json (기존 VERIFIED 19건 + NEED_REVIEW 자리표시자 4건)

하는 일
  1. 기존 VERIFIED 19건과 겹치는 후보 19건은 기존 레코드(영구 URL·slug·notice_banner·
     discount_badge·checked_date)를 유지하고, 기존에 비어 있던(null/없음) 필드 중
     후보가 공식 출처로 확인한 값만 채운다(양평·구미 동락).
  2. 겹치지 않는 새 후보 31건만 VERIFIED 레코드로 추가한다.
     - UNKNOWN / null 문자열은 화면에 절대 나가지 않게 '미확인' / '확인 필요'로 정리.
     - excluded_need_review 21건은 가져오지 않는다.
  3. 결과를 data/courses.json 에 다시 쓴다(멱등: 이미 병합된 slug 는 건너뜀).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COURSES_PATH = ROOT / "data" / "courses.json"
CAND_PATH = Path("/workspace/downloads/parkgolf_h4_20261231/courses_50_candidates.json")

BATCH = "H4-candidate-50"
VERIFIED_AT = "2026-12-31"
VERIFIED_METHOD = "PG-H4 후보 병합 (2026-12-31 공식 출처 확인본)"

UNKNOWN_TOKENS = {"UNKNOWN", "NULL", "NONE", "N/A", ""}

# 새 구장(겹치지 않는 31건)의 후보 예약 유형 → 4칸 요약 라벨(허용값) + 상세 문구.
# 라벨은 build.py RESERVATION_LABELS 허용값 중에서만 고른다.
RES_LABEL_BY_TEXT = {
    "온라인": ("온라인 예약", "온라인 예약제"),
    "선착순": ("현장 선착순", "현장 선착순 입장"),
    "혼합": ("온라인·현장 혼합", "온라인·현장 혼합 운영"),
}

# 후보가 직접 적은 관외 이용 조건(공식 출처 문구를 그대로 줄인 것만 적는다).
OUT_NOTE = {
    "seoul-seonam-water-reclamation-parkgolf": "대상 제한 없음",
    "gyeonggi-yongin-giheung-lake-parkgolf": "용인시민 외 온라인 예약",
    "gyeonggi-paju-simhaksan-parkgolf": "관외자 전화 예약",
    "incheon-cheongna-parkgolf": "온라인 예약은 인천시민 한정",
    "jeonnam-suncheon-oeseo-parkgolf": "외서만 예약 가능",
    "gyeongbuk-gumi-parkgolf": "관외자 사전 예약제(구미시 통합예약포털)",
    "gyeongnam-jinju-songbaek-parkgolf": "관외이용자 인터넷 예약 · 1인당 5,000원",
    "gyeongnam-gimhae-hallim-sulmoe-parkgolf": "타시군 주민 온라인 추첨 예약",
    "seoul-dongjak-parkgolf": "이용 1주 전 월~화는 동작구민 3명 이상 팀 우선, 수요일 09:00부터 누구나 예약 가능",
    "gangwon-donghae-mureung-parkgolf": "외부 이용자는 사전에 관리자와 협의 후 이용",
    "daejeon-yudeungcheon-parkgolf": "관외자는 이용일 4주 전~2일 전 사전예약(일 40명, 2부제)",
    "jeonbuk-jeongeup-sintaein-parkgolf": "관외 이용자만 이용 예정 1일 전까지 예약",
    "gyeongbuk-gyeongju-parkgolf-2": "경주시민 외는 인터넷 예약 후 현장 카드결제",
    "gyeongnam-miryang-sanoe-parkgolf": "타지역 이용자는 일 60명 이내 사전예약(전월 넷째주 금요일 09:00부터, 당일예약 불가)",
    "daegu-dalseong-jincheoncheon-parkgolf": "달성군민 외 출생연도 끝자리 기준 홀짝제",
}

# 명시적인 이용 제한이 후보 자료에 적힌 구장만 안내띠(notice_banner)를 단다.
# 문구는 후보의 reservation_type·fee_summary·note 에 있는 표현만 사용한다.
NOTICE_BANNER = {
    "gyeonggi-yongin-giheung-lake-parkgolf": "용인시민은 현장 선착순, 용인시민 외는 온라인 예약",
    "incheon-cheongna-parkgolf": "현장 50% 선착순 · 온라인 50%는 인천시민 한정 · 1차 온라인 100%",
    "daegu-gangbyeon-parkgolf": "출생연도 기준 홀짝 4부제 운영 · 신분증 지참 (예약 불필요)",
    "jeonnam-suncheon-oeseo-parkgolf": "2027년 1월 5일 개장 · 2월까지 무료, 3월부터 유료 전환",
    "gyeongbuk-gumi-parkgolf": "관외자 사전 예약제(구미시 통합예약포털)",
    "gyeongnam-jinju-songbaek-parkgolf": "진주시민은 예약 없이 이용 · 관외이용자는 인터넷 예약(1인 5,000원)",
    "gyeongnam-gimhae-hallim-sulmoe-parkgolf": "김해시민은 예약 없이 이용 · 타시군 주민은 온라인 추첨 예약",
    "gyeonggi-dangjeong-parkgolf": "2026년 12월 31일까지 무료 시범 운영",
    "seoul-dongjak-parkgolf": "이용 1주 전 월~화는 동작구민 3명 이상 팀 우선, 수요일 09:00부터 누구나 예약 가능",
    "gyeonggi-siheung-huimang-park-parkgolf": "통합예약 서비스 회원가입자만 접수 가능 · 각 부별 선착순 80명 입장",
    "gangwon-donghae-mureung-parkgolf": "외부 이용자는 사전에 관리자와 협의 후 이용",
    "daejeon-yudeungcheon-parkgolf": "대전시민은 선착순 입장 · 관외자는 이용일 4주 전~2일 전 사전예약(일 40명, 2부제)",
    "jeonbuk-jeongeup-sintaein-parkgolf": "정읍시민은 예약 없이 이용 · 관외 이용자만 이용 예정 1일 전까지 예약",
    "gyeongbuk-gyeongju-parkgolf-2": "연회원·일일 이용 고객은 현장 선착순 · 경주시민 외는 인터넷 예약 후 현장 카드결제",
    "gyeongnam-miryang-sanoe-parkgolf": "타지역 이용자는 일 60명 이내 사전예약(전월 넷째주 금요일 09:00부터, 당일예약 불가)",
    "daegu-dalseong-jincheoncheon-parkgolf": "달성군민 외 출생연도 끝자리 기준 홀짝제 운영",
}


def is_unknown(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and value.strip().upper() in UNKNOWN_TOKENS:
        return True
    return False


def clean(value, fallback: str) -> str:
    if is_unknown(value):
        return fallback
    return str(value).strip()


def reservation_summary(raw):
    """후보 reservation_type → (label, detail, 표시문구)."""
    if is_unknown(raw):
        return "미확인", "예약 방식 확인 필요", "미확인"
    text = str(raw).strip()
    if text in RES_LABEL_BY_TEXT:
        label, detail = RES_LABEL_BY_TEXT[text]
        return label, detail, text
    if text.startswith("혼합("):
        return "온라인·현장 혼합", text, text
    if text.startswith("예약 불필요"):
        return "현장 선착순", text, text
    if text.startswith("전화"):
        return "전화 문의", text, text
    # 그 밖의 서술형(온라인 예약제·사전예약·현장 사용신청 등)은 온라인 성격으로 묶는다.
    return "온라인 예약", text, text


def nonresident_summary(raw, slug):
    note = OUT_NOTE.get(slug)
    if is_unknown(raw):
        return "미확인", "관외(타지역) 이용 가능 여부 확인 필요", "미확인"
    text = str(raw).strip()
    if text == "가능":
        detail = "관외(타지역) 주민 이용 가능" + (f" · {note}" if note else "")
        return "가능", detail, "가능" + (f" · {note}" if note else "")
    if text == "제한":
        detail = f"관외(타지역) 이용 제한 · {note}" if note else "관외(타지역) 이용 제한 — 조건은 공식 안내 확인"
        return "제한", detail, "제한" + (f" · {note}" if note else "")
    # 후보에 '제한·불가' 등 다른 값이 있으면 그대로 라벨로 쓴다.
    detail = f"관외(타지역) 이용 {text}" + (f" · {note}" if note else "")
    return text, detail, text + (f" · {note}" if note else "")


def fee_summary(raw):
    if is_unknown(raw):
        return "미확인", "이용요금 확인 필요", "확인 필요"
    text = str(raw).strip()
    if text.startswith("무료"):
        return "무료", text, text
    return "유료", text, text


def size_summary(holes):
    if is_unknown(holes):
        return "미확인", "홀 수 확인 필요", None
    n = int(holes)
    return f"{n}홀", f"총 {n}홀", n


def build_new_course(cand: dict) -> dict:
    slug = cand["course_slug"]
    res_label, res_detail, res_display = reservation_summary(cand.get("reservation_type"))
    out_label, out_detail, out_display = nonresident_summary(cand.get("out_of_town_access"), slug)
    fee_label, fee_detail, fee_display = fee_summary(cand.get("fee_summary"))
    size_label, size_detail, holes = size_summary(cand.get("holes"))

    badge_raw = cand.get("senior_discount_badge")
    if is_unknown(badge_raw):
        badge_text, discount_badge = "미확인", None
    elif str(badge_raw).strip() == "무료":
        badge_text, discount_badge = "무료", None
    elif slug == "gyeongbuk-gyeongju-parkgolf-2":
        # 후보 표기 '50%할인' → 요금 문구(국가유공자·장애인·65세 이상 등 50% 감면) 그대로 배지 문구로.
        badge_text, discount_badge = "50%할인", "65세 이상 등 50% 감면"
    else:
        badge_text, discount_badge = str(badge_raw).strip(), str(badge_raw).strip()

    closed_unknown = is_unknown(cand.get("closed_days"))
    closed_days = "확인 필요" if closed_unknown else str(cand["closed_days"]).strip()
    closed_para = (
        "확인 필요 (공식 출처에 정기 휴장일이 명시되지 않음)"
        if closed_unknown
        else closed_days
    )

    fee_text = fee_detail if fee_label != "미확인" else "확인 필요 (공식 출처에 이용요금이 명시되지 않음)"
    size_text = "확인 필요 (공식 출처에 홀 수가 명시되지 않음)" if holes is None else f"총 {holes}홀"

    reservation_type = clean(cand.get("reservation_type"), "미확인")
    out_of_town_access = clean(cand.get("out_of_town_access"), "미확인")
    fee_summary_text = clean(cand.get("fee_summary"), "확인 필요")
    closed_days_top = closed_days

    unknown_fields = cand.get("unknown_fields") or []

    sections = [
        {"id": "hours", "heading": "정기 휴장일", "paragraphs": [closed_para]},
        {
            "id": "reservation",
            "heading": "예약·관외 이용",
            "bullets": [
                f"예약 방식 — {res_display}",
                f"관외(타지역) 이용 — {out_display}",
            ],
        },
        {"id": "fees", "heading": "이용요금", "paragraphs": [fee_text]},
        {
            "id": "facility",
            "heading": "시설·규모",
            "bullets": [f"홀 수 — {size_text}"],
        },
        {
            "id": "before-visit",
            "heading": "방문 전 확인",
            "paragraphs": [
                "요금·예약·휴장일은 운영기관 사정으로 바뀔 수 있습니다. 방문 전 아래 공식 출처에서 최신 안내를 확인하세요.",
            ]
            + (
                ["일부 항목은 공식 출처에서 확인되지 않아 '확인 필요' 또는 '미확인'으로 표시했습니다."]
                if unknown_fields
                else []
            ),
        },
    ]
    if discount_badge:
        sections[2]["bullets"] = [f"할인 — {discount_badge}"]

    official_url = str(cand["official_url"]).strip()
    assert official_url.startswith("http"), official_url
    sources = [{"name": "공식 안내 페이지", "url": official_url, "page_updated": None}]
    for url in cand.get("evidence_urls") or []:
        url = str(url).strip()
        if url and url != official_url and url.startswith("http"):
            sources.append({"name": "추가 근거 자료", "url": url, "page_updated": None})

    return {
        "id": slug,
        "status": "VERIFIED",
        "batch": BATCH,
        "source_batch": cand.get("source_batch"),
        "region": cand["region_id"],
        "slug": slug,
        "name": cand["course_name"],
        "summary": {
            "reservation": {"label": res_label, "detail": res_detail},
            "nonresident": {"label": out_label, "detail": out_detail},
            "fee": {"label": fee_label, "detail": fee_detail},
            "size": {"label": size_label, "detail": size_detail},
        },
        "discount_badge": discount_badge,
        "senior_discount_badge_raw": badge_text,
        "notice_banner": NOTICE_BANNER.get(slug),
        "reservation_type": reservation_type,
        "out_of_town_access": out_of_town_access,
        "holes": holes,
        "fee_summary": fee_summary_text,
        "closed_days": closed_days_top,
        "checked_date": cand["checked_date"],
        "verified_at": VERIFIED_AT,
        "verified_method": VERIFIED_METHOD,
        "official_sources": sources,
        "sections": sections,
    }


def enrich_existing(course: dict, cand: dict) -> list[str]:
    """기존 레코드의 비어 있던 필드만 후보의 확인된 값으로 채운다(영구 필드 보존)."""
    filled = []
    slug = course["slug"]
    if course.get("holes") is None and not is_unknown(cand.get("holes")):
        course["holes"] = int(cand["holes"])
        filled.append("holes")
    for key, cand_key in (
        ("reservation_type", "reservation_type"),
        ("out_of_town_access", "out_of_town_access"),
        ("fee_summary", "fee_summary"),
        ("closed_days", "closed_days"),
    ):
        cur = course.get(key)
        new = cand.get(cand_key)
        if (key not in course or is_unknown(cur)) and not is_unknown(new):
            course[key] = str(new).strip()
            filled.append(key)
    # senior_discount_badge_raw 는 표시용 배지가 아니라 원문 보관용. 비어 있고 후보가 확인한 경우만.
    badge = cand.get("senior_discount_badge")
    if ("senior_discount_badge_raw" not in course or is_unknown(course.get("senior_discount_badge_raw"))) and not is_unknown(badge):
        course["senior_discount_badge_raw"] = str(badge).strip()
        filled.append("senior_discount_badge_raw")
    # notice_banner / discount_badge / checked_date 는 절대 건드리지 않는다.
    return filled


def main() -> None:
    cand_doc = json.loads(CAND_PATH.read_text(encoding="utf-8"))
    courses_doc = json.loads(COURSES_PATH.read_text(encoding="utf-8"))
    candidates = cand_doc["courses"]
    assert len(candidates) == 50, len(candidates)

    existing = courses_doc["courses"]
    by_slug = {c["slug"]: c for c in existing}

    added, enriched, skipped = [], {}, []
    for cand in candidates:
        slug = cand["course_slug"]
        rec = by_slug.get(slug)
        if rec is not None and rec.get("status") == "VERIFIED":
            changes = enrich_existing(rec, cand)
            if changes:
                enriched[slug] = changes
            skipped.append(slug)
            continue
        if rec is not None:
            raise SystemExit(f"slug collision with non-VERIFIED record: {slug}")
        new = build_new_course(cand)
        existing.append(new)
        by_slug[slug] = new
        added.append(slug)

    courses_doc["batch"] = "PG-H4-VERIFIED50-20261231"
    courses_doc["note"] = (
        "단일 진실 원천(Single Source of Truth). build.py는 status === VERIFIED 인 레코드만 "
        "dist/course/ 와 sitemap.xml 에 출력한다. NEED_REVIEW / UNVERIFIED 레코드는 어떤 필드도 "
        "출력물에 남지 않는다. H4: 기존 검증 19곳 유지 + PG-H4 후보 50건 중 겹치지 않는 31곳 추가 "
        "= VERIFIED 50곳. 후보의 excluded_need_review 21건은 가져오지 않았다."
    )

    COURSES_PATH.write_text(
        json.dumps(courses_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    verified = [c for c in existing if c["status"] == "VERIFIED"]
    print(f"candidates: {len(candidates)} | overlapped(skipped): {len(skipped)} | added: {len(added)}")
    print(f"enriched(existing): {json.dumps(enriched, ensure_ascii=False)}")
    print(f"VERIFIED total: {len(verified)} | total records: {len(existing)}")
    regions = {}
    for c in verified:
        regions[c["region"]] = regions.get(c["region"], 0) + 1
    print("verified by region:", json.dumps(dict(sorted(regions.items())), ensure_ascii=False))


if __name__ == "__main__":
    main()
