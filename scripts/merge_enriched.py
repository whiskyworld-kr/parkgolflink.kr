#!/usr/bin/env python3
"""PG-H4 공식정보 보강 병합 (PG-BENCHMARK-2SITES-PRE-POST-20261231 / PG-H4-PRE-ADSENSE).

몽이(김효원 님 비서)가 공식 출처로 검증한 50곳 enriched JSON을 data/courses.json 의
VERIFIED 50곳 레코드에 병합한다.

  - 기존 필드·순서·slug·name·summary·sections 는 그대로 둔다.
  - 아래 보강 필드만 추가(또는 교체)한다.
      address, phone, phone_detail, hours, parking, open_monday, closed_note,
      source_url, source_urls  (+ checked_date 는 2026-12-31 유지)
  - 3곳(충북 도립·양평·구미 동락)의 기존 label 형 phone 은 phone_detail 로 옮기고
    phone 은 enriched 의 대표 문자열로 교체한다.

실행:  python3 scripts/merge_enriched.py [enriched.json]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COURSES = ROOT / "data" / "courses.json"
DEFAULT_ENRICHED = Path(
    "/workspace/memory/clones/bb81decc-kimhyowon58/pickle/2026-12-31-1852/received/"
    "0-parkgolflink_verified50_enriched.json"
)
FORBIDDEN_CHAR = "\uc2fc"
ENRICH_KEYS = (
    "address",
    "phone",
    "phone_detail",
    "hours",
    "parking",
    "open_monday",
    "closed_note",
    "source_url",
    "source_urls",
)
CHECKED_DATE = "2026-12-31"


def main() -> int:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ENRICHED
    doc = json.loads(COURSES.read_text(encoding="utf-8"))
    enriched = json.loads(src.read_text(encoding="utf-8"))
    enc = enriched["courses"]

    courses = doc["courses"]
    by_slug = {c["slug"]: c for c in courses if c.get("status") == "VERIFIED"}

    missing = [c["slug"] for c in enc if c["slug"] not in by_slug]
    if missing:
        raise SystemExit(f"enriched slug not found in VERIFIED courses: {missing}")
    if len(enc) != 50 or len(by_slug) != 50:
        raise SystemExit(f"count mismatch enriched={len(enc)} verified={len(by_slug)}")

    merged = 0
    for e in enc:
        c = by_slug[e["slug"]]
        if e.get("checked_date") != CHECKED_DATE:
            raise SystemExit(f"checked_date unexpected for {e['slug']}: {e.get('checked_date')}")
        for key in ENRICH_KEYS:
            if key not in e:
                continue
            val = e[key]
            if key == "phone_detail" and not val:
                c.pop("phone_detail", None)
                continue
            c[key] = val
        c["checked_date"] = CHECKED_DATE
        merged += 1

    doc["version"] = CHECKED_DATE
    doc["enriched_at"] = CHECKED_DATE
    doc["enriched_batch"] = "PG-BENCHMARK-2SITES-PRE-POST-20261231+PG-H4-PRE-ADSENSE"
    doc["note"] = (
        doc.get("note", "").rstrip()
        + " 2026-12-31 보강: 50곳 전부에 공식 출처로 확인한 주소·대표전화·운영시간·주차·"
        "월요일 운영 여부·휴장일 근거·출처 URL(source_urls)을 병합했다(몽이 검증본)."
    )

    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if FORBIDDEN_CHAR in text:
        raise SystemExit("forbidden word found in merged JSON")
    COURSES.write_text(text, encoding="utf-8")

    stats = {k: sum(1 for c in enc if c.get(k) not in (None, "", [])) for k in ENRICH_KEYS}
    print(f"merged {merged} VERIFIED courses from {src.name}")
    for k in ENRICH_KEYS:
        print(f"  {k}: {stats[k]}/50")
    tf = sum(1 for c in enc if c.get("open_monday") is True)
    ff = sum(1 for c in enc if c.get("open_monday") is False)
    nf = sum(1 for c in enc if c.get("open_monday") is None)
    print(f"  open_monday true={tf} false={ff} null={nf}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
