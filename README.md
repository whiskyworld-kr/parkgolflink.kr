# 파크골프링크 (약칭 파골링) — H2 검증 빌드

전국 17개 시·도의 파크골프장 정보를 지역별로 찾아보고, **예약 · 타지역 주민 · 이용료 · 홀 수**를 4칸 요약 카드로 먼저 보여 주는 정적 사이트입니다. 사이트 이름은 **파크골프링크**(약칭 **파골링**)입니다.

- 작업 ID: `PG-BENCHMARK-2SITES-PRE-POST-20261231` + `PG-H4-PRE-ADSENSE` (H4 `PG-H4-VERIFIED50-20261231` 위에 2026-12-31 추가 배치)
- 기준 커밋: `4efcac8` (PG-REDESIGN-V2-PARKGOLFLINK-20261231) 위에 H2 빌드
- 데이터 기준일 / 최종 확인일: `2026-12-31`
- 상태: **GitHub Pages 공개 운영(색인 허용, 2026-12-31 전환)**. 공개 저장소 `whiskyworld-kr/parkgolflink.kr`(저장소 이름에 점 포함)의 `gh-pages` 브랜치로 배포하고 custom domain `parkgolflink.kr`(CNAME)을 연결했다. HTTPS 인증서 승인(Let's Encrypt, ~2027-03-31). 모든 HTML `<meta name="robots" content="index,follow">` 93/93 + `robots.txt` `Allow: /` · `Sitemap: https://parkgolflink.kr/sitemap.xml`. DNS: A 185.199.108~111.153 · `www` CNAME `whiskyworld-kr.github.io`.

## ⚠️ 가드레일

1. 이 저장소는 **완전히 독립된 폴더**(`/workspace/parkgolf-db/`)이며 다른 사이트 저장소·배포 폴더(특히 위스키월드 `/workspace/work_deploy_ww`, `work_ww_*`, `whiskyworld-kr`의 다른 저장소)를 건드리지 않는다. (원격은 `whiskyworld-kr/parkgolflink.kr` 하나만)
2. 모든 HTML 에 `<meta name="robots" content="index,follow">`(공개 색인, 2026-12-31 ON), `dist/robots.txt` 는 `Allow: /` + `Sitemap: https://parkgolflink.kr/sitemap.xml`. `noindex` 메타는 0건이어야 한다.
3. **구장 정보는 공식 출처로 확인된 `status: "VERIFIED"` 레코드만 게시**한다. `NEED_REVIEW` / `UNVERIFIED` 레코드는 어떤 필드도 출력물(`dist/`, `sitemap.xml`)에 남지 않으며, 빌드가 누수 검사를 한다.
4. 확인되지 않은 전화번호·요금·예약 정책을 지어내지 않는다. 확인 못 한 칸은 `미확인`으로 표시한다.
5. 금지어: 1음절 `ㅅ+ㅏ+ㄴ`(U+C2FC). UI 문구·데이터·주석·산출물 어디에도 쓰지 않는다. 빌드가 프로젝트 전체를 검사한다.
6. `SITE_ORIGIN` = `https://parkgolflink.kr`, `dist/CNAME` = `parkgolflink.kr` (빌드가 매번 생성), `dist/.nojekyll` 생성. 색인은 2026-12-31부터 공개(index,follow · robots Allow).

## H2 반영 요약

| 항목 | 결과 |
| --- | --- |
| 구장 `VERIFIED` | **19곳** = `verified17.json` 17곳(H2 마스터) + 기존 Phase 1 검증 2곳(양평·구미 동락, 비겹침) |
| 겹침 정리 | 충북 도립파크골프장 1건 겹침 → `verified17` slug(`chungbuk-provincial-parkgolf`)로 통합, 기존 공식 요금표·주소·전화·섹션 상세는 일치 확인 후 유지 |
| 가이드 | **15/15 VERIFIED** — `guide15.json` 15편 그대로 반영(3줄 요약·표·섹션·FAQ·공식 출처 링크·최종 확인일 2026-12-31) |
| `notice_banner` 안내띠 | 5곳(송도·서면 춘천·천안 유관순·나주 남평·창원 대산면) — 구장 상세 상단 안내띠 + 카드 목록 표시 |
| `senior_discount_badge` | 6곳(할인 문구가 있는 곳만) — 4칸 요약 카드 헤더 배지 |
| `NEED_REVIEW` 자리표시자 4건 | 데이터에 유지, 출력 누수 0 |
| 금지어 | 가져온 `guide15.json` 원문에 2건(제목 1·본문 1) → `고가의`로 치환해 0건. 아래 '금지어 치환 기록' 참고 |
| HTML / sitemap | **58개 / 58개** |

### 금지어 치환 기록 (guide15.json 원문 2건)

| 위치 | 원문 | 치환 |
| --- | --- | --- |
| `guide15.json` 191행 (guide `how-to-choose-club` 섹션 heading) | [금지 1음절] 채보다 내 힘에 맞는 무게가 중요합니다 | 고가의 채보다 내 힘에 맞는 무게가 중요합니다 |
| `guide15.json` 257행 (guide `ball-glove-shoes` 섹션 body) | [금지 1음절] 전용 장갑이 아니어도 … | 고가의 전용 장갑이 아니어도 … |

금지 1음절은 형용사 '비○○'의 활용형으로, 제목·본문 각 1건씩 총 2건이었다(이 README 에는 해당 글자를 쓰지 않는다). `verified17.json` 원문에는 금지어 0건. 그 밖에 `guide15.json` FAQ 답변의 문의 경로 표기를 실제 페이지에 맞춰 `/contact/` → `/contact.html` 로 1건 고쳤다.

## H4 반영 요약 (PG-H4-VERIFIED50-20261231, 2026-12-31)

- 보리(뮤즈)가 공식 출처로 확인해 넘긴 `courses_50_candidates.json` **VERIFIED_CANDIDATE 50건**을 병합: 기존 `VERIFIED` 19곳은 영구 URL·slug 그대로 유지하고, 겹치지 않는 **신규 31곳**만 추가 → **VERIFIED 50곳**.
- 겹침 19곳: 이름·slug·공식 URL 모두 기존 19곳과 동일했다. 기존 레코드의 `notice_banner`·`discount_badge`·`checked_date` 는 그대로 두고, 비어 있던 필드만 후보의 확인값으로 보강(양평: `holes` 81·`reservation_type`·`out_of_town_access`·`fee_summary` / 구미 동락: `holes` 36·`reservation_type`·`out_of_town_access`·`fee_summary`·`closed_days`·`senior_discount_badge_raw`).
- 후보의 `excluded_need_review` 21건은 가져오지 않았다. 중복·근접 중복(정규화 이름) 0건.
- 후보가 `UNKNOWN`·`null`로 표시한 항목은 화면에 절대 노출하지 않고 **`미확인` / `확인 필요`**로만 표시한다(`senior_discount_badge_raw` 원문의 `UNKNOWN`도 `미확인`으로 정리). 원문에 없던 사실은 지어내지 않았다.
- 후보에서 명시적 이용 제한이 확인된 16곳에 `notice_banner` 추가 → 안내띠 보유 구장 **21곳**(기존 5 + 신규 16). `discount_badge` 는 7곳(기존 6 + 경주 2구장 1).
- 정책 페이지 정리: `contact.html` 에 문의 이메일(`gentlemcw@gmail.com`)·문의 유형·처리 기준 시간 보강, `terms.html`·`about.html`·`privacy.html` 의 내부·영문 기술 용어(`VERIFIED`·`NEED_REVIEW`·`index, follow`·`sitemap.xml`·`sessionStorage` 등)를 사용자용 한글로 치환(HTML `<meta name="robots" content="index,follow">` 태그는 유지), 푸터에 문의 이메일·독립 운영·저작권 2줄 추가.
- 빌드: **HTML 89개 = sitemap 89개** = 정책 5 + 지역 목록 1 + 지역 17 + 가이드 목록 1 + 가이드 15 + 구장 50. `index,follow` 89/89, `noindex` 0, 금지어 0, 비공개 레코드 누수 0.

## 문의·소개·약관 카피 반영 (PG-PAGES-CONTACT-ABOUT-TERMS-20261231, 2026-12-31)

- 보리(뮤즈)가 확정한 시니어용 한국어 원고 `/workspace/downloads/parkgolf_policy_copy_20261231/policy_copy.json` 을 `templates/pages/about.html` · `templates/pages/contact.html` · `templates/pages/terms.html` 에 그대로 반영했다(제목·인트로·섹션·목록·문단·하단 안내 문구).
- `contact.html`: 첫 화면 안에 `문의 이메일` 카드(큰 글자 `gentlemcw@gmail.com` + 높이 50px `이메일 보내기` mailto 버튼 + `[파크골프링크 문의]` 제목 안내)를 두고, 아래에 보내 주실 내용·답변 안내·개인정보 안내를 정리했다.
- `about.html`: `파크골프링크 소개` — 무엇을 알려 드리는지, 정보를 확인하는 기준, 하지 않는 일, 함께 더 정확하게 만들기. `terms.html`: `이용약관·운영기준` 제1조~제6조.
- 빌드 메타: `contact.html` 제목 `문의하기 — 파크골프링크`, 소개·문의 설명 문구 갱신. 정책 3페이지에 `{{CONTACT_EMAIL}}` 0건, `VERIFIED`·`NEED_REVIEW`·`UNVERIFIED`·`UNKNOWN`·`index,follow`·`sitemap.xml`·`robots.txt`·`null` 보이는 글자 0건, 금지어 0건.
- QA: `scripts/qa_policy.py` — 3페이지 × 3뷰포트(360/390/1280) = 9건 실패 0(overflow 0px, body 17px, 터치 44px+, console error 0). 360 뷰포트에서 문의 이메일 버튼(50px) 첫 화면 안 노출 확인. 리포트 `qa/qa_report_policy_20261231.json`, 스크린샷 `/workspace/downloads/parkgolf_policy_copy_20261231/policy-m360-contact.png` · `policy-m360-about.png` · `policy-m360-terms.png`.
- 전체 회귀: `scripts/qa_h4.py` 재실행 89페이지 × 3뷰포트 = 267건 실패 0(보이는 글자 기술토큰 0, 금지어 0, 터치 44px, 푸터 링크 4 + 문의 이메일 1).

## PRE-ADSENSE 반영 요약 (PG-BENCHMARK-2SITES-PRE-POST-20261231 + PG-H4-PRE-ADSENSE, 2026-12-31)

- **공식정보 보강 병합** (`scripts/merge_enriched.py`): 몽이(김효원 님 비서)가 공식 출처로 검증한 50곳 enriched JSON을 VERIFIED 50곳 레코드에 병합. 기존 필드·slug·영구 URL은 그대로, `address`(46) · `phone`(47) · `phone_detail`(28) · `hours`(41) · `parking`(22) · `open_monday`(true 8 / false 31 / null 11) · `closed_note`(50) · `source_url`(50) · `source_urls`(50) 추가. 기존 label형 phone 3곳(충북 도립·양평·구미 동락)은 `phone_detail` 로 보존했다.
- **테마 구장 4페이지** (신규, sitemap 등재): `/theme/free/` 무료 15곳 · `/theme/non-resident/` 관외 가능 12곳 · `/theme/online-reservation/` 온라인 예약 34곳 · `/theme/open-monday/` 월요일 운영 8곳. 각 페이지에 요약·구장 수 배지·안내 상자·`최종 확인일: 2026-12-31`·`/region/`·`/guide/` 링크. open-monday는 제주 아라동 주의 상자 + 월요일 일부만 쉬는 구장(파주 심학산·성남시) 별도 안내. 홈·`/region/` 상단 “테마별로 찾기” 타일에서 연결.
- **구장 카드 표준화**: 홈·지역·테마의 모든 카드에 `확인일 2026-12-31 · 요금 {요금요약}` 한 줄(넘침은 말줄임, 전문은 title). 주소가 있는 구장만 주소 줄 표시.
- **지역 구장 수**: `/region/` 17개 타일(예: 서울 `5곳`)과 각 `/region/{code}/` 머리말(`서울 · 5곳`)에 표시.
- **구장 상세 50곳 보강**: `구장 기본 정보` 카드에 주소 · 대표전화(tel: 링크 44px+) · 운영시간 · 주차 · 휴장일·월요일 운영 배지(월요일 운영/휴장/확인 필요)를 표시하고 null 항목은 줄을 넣지 않음. `phone_detail` 라벨 번호는 각각 tel: 링크, 경주 2구장은 주소 병기(충효동 7-1 / 석장동 1175-11)를 작은 주석으로 표시. `틀린 정보 알려주기`(mailto:gentlemcw@gmail.com?subject=%5B파크골프링크%20정보수정%5D%20{구장명}, 46px+) · `관련 이용 가이드` 3링크(예약 방법 · 관외 이용 · 무료 구장/초보 준비물) · `최종 확인일: 2026-12-31` · `source_urls`의 추가 공식 페이지(도메인 라벨 링크) 추가.
- **검색 + 조건 필터** (`assets/filter.js`, 외부 라이브러리 0): 홈·`/region/`에 검색창(placeholder `구장명·지역 검색`, 48px) + 칩 5개(전체 / 무료 / 관외 가능 / 온라인 예약 / 월요일 운영, 44px+) + `표시 N곳` 실시간 카운트 + 0곳 빈 상태 안내. 360px overflow 0.
- **빌드**: **HTML 93개 = sitemap 93개** = 정책 5 + 지역 목록 1 + 지역 17 + 가이드 목록 1 + 가이드 15 + 구장 50 + 테마 4. `index,follow` 93/93, `noindex` 0, 금지어 0, 비공개 레코드 누수 0. `about.html`·`contact.html`·`terms.html`·`privacy.html`, 2줄 푸터, Google·Naver 인증 파일/메타, `CNAME`, `.nojekyll`, `robots.txt` 유지.
- **QA** (`scripts/qa_pre_adsense.py`): 93페이지 × 3뷰포트(360/390/1280) = **279건 실패 0** + 배치 전용 검사 279/279 PASS + 검색·필터 인터랙티브 22단계(홈·`/region/` 360px) 실패 0. overflow 0px, body 17px, 터치 44px+, console/page/HTTP 오류 0, 금지어 0, 보이는 글자 기술토큰 0. `scripts/qa_policy.py` 재실행 9/9 실패 0.
- **스크린샷** (360×780, 2x): `/workspace/downloads/parkgolf_preapproval_20261231/pre-m360-home-search.png` · `pre-m360-theme-free.png` · `pre-m360-course-enriched.png`(경주 2구장) · `pre-m360-course-guides.png`.
- **배포·라이브 검증**: `main` `580716d` · `gh-pages` `b426434`(dist subtree split) · GitHub Pages build `status: built`. `sitemap.xml` 93 URL 전수(?cb= 캐시 버스터): HTTP 200 **93/93**, `index,follow` **93/93**, `noindex` 0, 금지어 0, 보이는 글자 기술토큰 0(`UNKNOWN`·`UNVERIFIED`·`NEED_REVIEW`·`VERIFIED_CANDIDATE`·`null`·`index,follow`·`sitemap.xml`·`robots.txt`). 테마 4페이지(배지·최종 확인일·`/region/`·`/guide/`·카드 수) PASS, 구장 스팟(경주 2구장 주소 병기·tel·수정 mailto·관련 가이드 / 천안 유관순 tel·주차·월요일 운영 배지) PASS, `google86024c57f47f9ef7.html` 200 · Naver 메타 유지 · `robots.txt` Allow+Sitemap · `CNAME` · 에셋 5종(`filter.js` 포함) 200. 라이브 Playwright 스팟(360/1280 × 9경로 = 18검사): overflow 0px · body 17px · 카드 메타 누락 0 · 검색 `천안` → `표시 1곳` · 칩 `월요일 운영` → `표시 8곳` · console error 0. 리포트 `qa/live_verify_pre_adsense_20261231.json` · `qa/live_playwright_spot_pre_adsense_20261231.json`.

### H4 지역별 VERIFIED 50곳

| 지역 | 곳 | 구장 (기존/H4 신규) |
| --- | --- | --- |
| 서울특별시 | 5 | 월드컵공원 파크골프장 (기존), 잠실파크골프장 (기존), 서남물재생센터 파크골프장 (신규), 중랑천 제1파크골프장 (신규), 동작파크골프장 (신규) |
| 경기도 | 7 | 양평파크골프장 (기존), 기흥호수공원 파크골프장 (신규), 심학산 파크골프장 (신규), 성저파크골프장 (신규), 성남시파크골프장 (신규), 당정근린공원 파크골프장 (신규), 시흥 희망공원 파크골프장 (신규) |
| 인천광역시 | 2 | 송도파크골프장 (기존), 청라파크골프장(공촌유수지 체육시설) (신규) |
| 강원특별자치도 | 5 | 서면 춘천파크골프장 (기존), 강릉파크골프장 (신규), 남대천파크골프장 (신규), 산천어 파크골프장 (신규), 동해무릉파크골프장 (신규) |
| 충청북도 | 1 | 충청북도 도립파크골프장 (기존) |
| 충청남도 | 3 | 천안 유관순파크골프장 (기존), 이순신파크골프장 (신규), 서산파크골프장 (신규) |
| 대전광역시 | 3 | 갑천 파크골프장 1구장 (기존), 갑천 파크골프장 2구장 (기존), 유등천 파크골프장 (신규) |
| 세종특별자치시 | 1 | 금강파크골프장 (기존) |
| 전북특별자치도 | 3 | 목천지구 파크골프장 (신규), 수송체육공원 파크골프장 (신규), 정읍 신태인파크골프장 (신규) |
| 전라남도 | 2 | 나주 남평 파크골프장 (기존), 외서 파크골프장 (신규) |
| 광주광역시 | 1 | 승촌파크골프장 (기존) |
| 경상북도 | 5 | 포항 곡강파크골프장 (기존), 경주파크골프장 1구장 (기존), 동락파크골프장 (기존), 구미파크골프장 (신규), 경주파크골프장 2구장 (신규) |
| 경상남도 | 4 | 창원 대산면 파크골프장 (기존), 송백지구 파크골프장 (신규), 한림술뫼파크골프장 (신규), 밀양 산외파크골프장 (신규) |
| 대구광역시 | 3 | 불로파크골프장 (신규), 강변파크골프장 (신규), 대구 달성 진천천 파크골프장 (신규) |
| 부산광역시 | 3 | 대저생태공원 파크골프장 (기존), 화명생태공원 파크골프장 (기존), 삼락생태공원 파크골프장 (기존) |
| 울산광역시 | 1 | 울산대공원 파크골프장 (신규) |
| 제주특별자치도 | 1 | 아라동파크골프장 (신규) |

- 안내띠(`notice_banner`) 21곳: 송도파크골프장, 서면 춘천파크골프장, 천안 유관순파크골프장, 나주 남평 파크골프장, 창원 대산면 파크골프장, 기흥호수공원 파크골프장, 청라파크골프장(공촌유수지 체육시설), 강변파크골프장, 외서 파크골프장, 구미파크골프장, 송백지구 파크골프장, 한림술뫼파크골프장, 당정근린공원 파크골프장, 동작파크골프장, 시흥 희망공원 파크골프장, 동해무릉파크골프장, 유등천 파크골프장, 정읍 신태인파크골프장, 경주파크골프장 2구장, 밀양 산외파크골프장, 대구 달성 진천천 파크골프장
- 할인 배지(`discount_badge`) 7곳: 월드컵공원 파크골프장 — 65세 이상 50% 할인; 송도파크골프장 — 65세 이상 시민 50% 할인; 승촌파크골프장 — 관내 할인; 금강파크골프장 — 65세 이상 50% 할인; 충청북도 도립파크골프장 — 65세 이상 50% 할인; 천안 유관순파크골프장 — 65세 이상 50% 할인; 경주파크골프장 2구장 — 65세 이상 등 50% 감면
- `전화 문의` 라벨을 예약 가능 여부 허용값에 추가(서산·순천 외서 — 후보의 '전화문의'·'전화 예약' 표기 반영).

## 디렉터리 구조

```
parkgolf-db/
├─ data/                     # 단일 진실 원천(Single Source of Truth)
│  ├─ regions.json           # 17개 시·도
│  ├─ guides.json            # 이용 가이드 15편 (VERIFIED · guide15.json 정규화)
│  └─ courses.json           # 구장 레코드 (VERIFIED 50건 + NEED_REVIEW 4건)
├─ templates/
│  ├─ base.html              # 공통 셸 (index,follow, tokens.css, style.css, nav.js)
│  ├─ partials/              # header · back_button · footer · summary_card · notice_banner · source_slot · source_row
│  └─ pages/                 # home, about, contact, privacy, terms, region_index, region,
│                            # guide_index, guide, course, 404
├─ assets/
│  ├─ tokens.css             # 디자인 토큰 (화이트·헤어라인 색계, 글자·간격·44px 터치 기준)
│  ├─ style.css              # 공통 스타일 (화이트 캔버스, 2×2 4칸 요약 타일, 안내띠, 반응형 표)
│  ├─ nav.js                 # 전역 뒤로가기 도우미 (sessionStorage 스택 + 스크롤 복원)
│  ├─ og-default.png         # SNS 공유 기본 이미지 (1200×630, ADDON)
│  └─ favicon.svg
├─ scripts/
│  ├─ build.py               # 정적 생성기 (VERIFIED만 컴파일 + 누수·금지어 검사)
│  ├─ merge_h4.py            # PG-H4 후보 50건 → courses.json 병합(겹침 19 유지·신규 31 추가)
│  ├─ qa_playwright.py       # (H2) 로컬 서빙 + Playwright QA 기록
│  ├─ qa_h4.py               # (H4) Playwright QA 267건 + 보이는 글자 기술토큰·푸터 검사 + 스크린샷
│  ├─ make_og_image.py       # (ADDON) assets/og-default.png 생성 (Pillow, 1200×630)
│  ├─ audit_external_links.py # (ADDON) 외부 URL 전수 상태 점검 → qa/external_link_audit_20261231.json
│  ├─ qa_addon.py            # (ADDON) 93페이지 × 2뷰포트 + 404 Playwright QA
│  └─ verify_live_addon.py   # (ADDON) 라이브 93 URL·OG·404·고정파일 검증 + 최종 감사 JSON
├─ qa/
│  ├─ build_report.json      # 빌드 결과 리포트
│  ├─ external_link_audit_20261231.json # (ADDON) 외부 링크 84개 상태 점검
│  ├─ qa_report_addon_20261231.json     # (ADDON) 로컬 Playwright QA 186건 + 404
│  ├─ live_verify_addon_20261231.json   # (ADDON) 라이브 검증 결과
│  ├─ qa_report.json         # (H2) Playwright QA 리포트
│  ├─ qa_report_h4.json      # (H4) Playwright QA 리포트 (89×3=267건)
│  ├─ build_stdout.txt       # 빌드 로그
│  └─ qa_stdout.txt          # QA 로그
├─ dist/                     # 빌드 산출물 (로컬 서빙 대상)
└─ README.md
```

## 실행 방법

```bash
cd /workspace/parkgolf-db

# 1) 빌드 (dist/ 재생성 + 검사)
python3 scripts/build.py

# 2) 로컬 서빙 (127.0.0.1 전용)
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
#    → http://127.0.0.1:8000/

# 3) Playwright QA (임의 로컬 포트로 직접 서빙, 외부 노출 없음)
python3 scripts/qa_playwright.py
python3 scripts/qa_pre_adsense.py   # PRE-ADSENSE 전체 QA (93페이지 × 3뷰포트 + 검색·필터 + 스크린샷)
```

> QA 스크립트는 이 환경의 chromium-headless-shell 이 필요로 하는 공유 라이브러리를 찾도록 `LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu` 를 실행 전에 스스로 설정한다.

## URL 구조 (영구 라우팅)

| 구분 | 수 | 경로 |
| --- | --- | --- |
| 정책 `policy5` | 5 | `/` · `/about.html` · `/contact.html` · `/privacy.html` · `/terms.html` |
| 지역 `region17` | 17 + 목록 | `/region/` · `/region/{code}/` (seoul, gyeonggi, incheon, gangwon, chungbuk, chungnam, daejeon, sejong, jeonbuk, jeonnam, gwangju, gyeongbuk, gyeongnam, daegu, busan, ulsan, jeju) |
| 가이드 `guide15` | 15 + 목록 | `/guide/` · `/guide/{slug}/` — what-is-parkgolf, beginner-essentials, how-to-choose-club, ball-glove-shoes, basic-rules, score-calculation, reservation-methods, find-free-courses, out-of-town-guide, join-club, tournament-guide, winter-closure, screen-parkgolf, etiquette-manner, faq |
| 구장 `course` | VERIFIED 50 | `/course/{region}/{slug}/` |
| 테마 `theme4` | 4 | `/theme/free/` · `/theme/non-resident/` · `/theme/online-reservation/` · `/theme/open-monday/` |

빌드 산출물: HTML **93개** = 정책 5 + 지역 목록 1 + 지역 17 + 가이드 목록 1 + 가이드 15 + 구장 50 + 테마 4. `sitemap.xml` URL 93개(동일 목록).

## 구장 데이터와 VERIFIED 규칙

`data/courses.json` 의 각 레코드는 `status` 를 가진다.

| status | 의미 | 출력 |
| --- | --- | --- |
| `VERIFIED` | 공식 출처를 직접 열람·대조해 검증한 구장 | `dist/course/...` + `sitemap.xml` |
| `NEED_REVIEW` | 검토 대기 / 자리표시자 | **출력 안 함** (어떤 필드도 남지 않음) |
| `UNVERIFIED` | 미확인 | **출력 안 함** |

빌드 시 검사하는 것:

- `VERIFIED` 레코드 필수값: `name`, `verified_at(YYYY-MM-DD)`, `summary` 4칸(reservation / nonresident / fee / size 각각 label·detail), `official_sources`(이름 + http URL), `sections`(id·heading). `address`·`operator`는 있는 레코드만 표시(verified17 레코드는 공식 출처에 해당 정보가 없어 생략).
- 선택 필드: `notice_banner`(문자열 또는 null), `discount_badge`, `checked_date`, `reservation_type`, `out_of_town_access`, `holes`, `fee_summary`, `closed_days`.
- 4칸 라벨 허용값
  - 예약 가능 여부: `예약 필수` / `온라인 예약` / `온라인·현장 혼합` / `현장 선착순` / `전화 문의` / `미확인`
  - 관외 이용 가능: `가능` / `제한` / `제한·불가` / `미확인`
  - 이용료·무료 여부: `무료` / `유료` / `미확인`
  - 홀 수·규모: 값 문자열(예: `81홀`) 또는 `미확인`
- 가이드 레코드 필수값: `order`(1~15 연속), `slug`(`guide15` 순서와 일치), `title`, `summary`, `checked_date`, `official_sources`(label + http URL), 본문(섹션·표·FAQ 중 하나 이상), `related`.
- 비공개 레코드의 이름·id·slug·주소·note 문자열이 `dist/` 어디에도 없어야 한다(누수 0건이면 통과).
- 모든 HTML 에 `index,follow` 메타가 있어야 하고 `noindex` 메타는 0건이어야 한다.
- 프로젝트 전체에 금지어 0건이어야 한다.

### 현재 VERIFIED 구장 50곳 (최종 확인일 2026-12-31)

- 전체 목록·4칸 요약·공식 출처 URL 은 `data/courses.json` 과 각 구장 페이지(`/course/{region}/{slug}/`)·지역 페이지(`/region/{code}/`)에서 확인한다. H4 병합 내역은 위 "H4 반영 요약" 참고.
- `verified17.json` 레코드는 `evidence_urls` 가 있으면 "추가 근거 자료"로 함께 표시하고, H4 신규 레코드도 후보의 `evidence_urls`(공식 URL 외)를 "추가 근거 자료"로 표시한다.
- `senior_discount_badge` 가 `UNKNOWN`·`무료`인 경우 배지로 표시하지 않고, 요금 문구에 할인 표현이 있는 7곳만 4칸 요약 카드 헤더에 배지로 표시한다.
- 확인 못 한 칸은 `미확인`(라벨)과 `확인 필요`(상세·본문)로 표시한다.

### 제외된 레코드 (NEED_REVIEW, 4건)

`seoul/placeholder-a`, `incheon/placeholder-b`, `busan/placeholder-c`, `jeju/placeholder-d` — 실제 구장이 아닌 **배제 검증용 자리표시자**다. 빌드가 이 문자열들의 누수를 0건으로 확인한다.

### 가이드 15편 상태

15편 모두 `VERIFIED` (2026-12-31 공식 출처 대조 확인). 각 페이지 구성:

- 한눈에 보기 3줄 요약
- 표로 보기 (guide15 `table`) → 섹션 → 자주 묻는 질문(FAQ)
- 출처 슬롯: 공식 출처 외부 링크(`target="_blank" rel="noopener noreferrer"`), 최종 확인일 `2026-12-31`, 편집 기준, 문서 안내(협회 규정 PDF 세부 조항 번호는 원문 직접 대조 전이므로 단정 표기하지 않음·제휴 링크 없음)

## 안내띠 (`notice_banner`) 렌더링

- 구장 상세: 히어로 아래·4칸 요약 카드 위에 인라인 배너(`.notice-banner`) — `#FFFBEB` 배경, `#FDE68A` 1px 보더, `border-radius: 10px`, 왼쪽 `#D97706` 점(8px), 라벨 `꼭 확인하세요`(13px/800) + 본문 15.5px/600 `#78350F`. 인터랙티브 요소 없음.
- 구장 카드(홈·지역 목록): 안내가 있는 구장은 카드 안에 같은 톤의 한 줄 안내 박스(`.course-card__notice`, 14px).
- `notice_banner` 가 `null` 인 구장은 아무것도 렌더링하지 않는다. 현재 21곳(H2 기존 5곳 + H4 신규 16곳), 전체 목록은 위 "H4 지역별 VERIFIED 50곳" 참고.

## 디자인 토큰 요약 (`assets/tokens.css`) — v2 화이트·헤어라인 리디자인

- **캔버스**: 순수 `#FFFFFF`, 보조 서피스 `#F7F8FA` / `#F2F4F7` / 타일 `#F9FAFB`, 헤어라인 보더 `#E5E7EB` · `#EEF0F3`.
- **텍스트**: 본문 잉크 `#111827`, 보조 `#4B5563`, 뮤트 `#6B7280`.
- **포인트 컬러**: 깊은 포레스트 `#0F3D2E` 를 아이브로우·출처 링크·카운트 배지에만 아껴서 사용. 활성 탭·기본 버튼은 `#111827`.
- **상태 톤(ok/info/warn/muted)**: 4칸 요약 타일의 7px 점(dot) 색으로만 구분(`#12B76A`, `#2563EB`, `#F79009`, `#9CA3AF`), 값은 잉크색.
- **본문 글자**: `17px`, 줄간격 `1.65`, 자간 `-0.01em`. 보조 문구 15px·13.5px, 표 16px.
- **헤더**: 상단바 56px(뒤로가기 알약 + 워드마크 `파크골프링크`) + 가로 스크롤 알약 탭 스트립(활성 = `#111827` 흰 글자, 비활성 = `#F3F4F6`).
- **터치 대상**: 모든 버튼·내비 링크·칩·타일·뒤로가기·출처 링크 `min-height/min-width: 44px`. (본문 속 인라인 링크 `.inline-link` 와 건너뛰기 링크만 예외)
- **4칸 요약 카드**: 모바일 2×2 그리드(`.summary-grid`), `#F9FAFB` 타일 + 헤어라인 보더 14px 라운드. 라벨 14px 뮤트 + 상태 점, 값 21px(데스크톱 22px) 잉크, 상세 14px 뮤트.
- **스플래시 없음**: 첫 응답 HTML 에 본문이 그대로 들어 있고, 고정 전체 화면 오버레이·스플래시 요소가 없다.
- **가로 넘침 0**: 360px 에서 표는 카드형으로 쌓이고(`data-label`), 긴 URL 은 `overflow-wrap:anywhere`.
- **뒤로가기 버튼**: 홈을 제외한 모든 페이지 헤더에 고정(sticky header)으로 제공.

## 뒤로가기 도우미 (`assets/nav.js`)

- `history.scrollRestoration = 'manual'` 로 브라우저 스크롤 복원을 끄고 직접 복원한다.
- `sessionStorage` 키 `pg_back_stack_v1` 에 방문 경로·스크롤 위치를 스택(최대 40개)으로 쌓는다.
- `[data-back]` 버튼을 누르면 현재 페이지를 스택에서 빼고, 이전 항목이 있으면 그리로 이동하며 `pg_back_restore_v1` 로 스크롤 위치를 넘겨 복원한다.
- 스택이 비어 있으면 버튼의 `data-parent`(부모 경로, 최종 `/`)로 이동한다.

## QA 결과 (2026-12-31, H4, 로컬 127.0.0.1)

- 대상: `sitemap.xml` 의 전체 **89개** 경로 × 3 뷰포트(360×780, 390×844, 1280×800) = **267건 검사, 실패 0건** (`scripts/qa_h4.py`)
- 가로 넘침 최대: **0px** (세 뷰포트 모두)
- 본문 글자 최소: **17px**
- 인터랙티브 터치 대상 최소 높이/너비: **44px / 44px** (푸터 문의 이메일 링크 포함)
- console error **0**, pageerror **0**, HTTP ≥ 400 **0**, requestfailed **0**
- 스플래시 요소 **0**, 전체 화면 오버레이 **0**, h1 미표시 **0**
- 금지어 **0건**, robots 메타(index,follow) 위반 **0**, 뒤로가기 버튼 개수 위반 **0**, `scrollRestoration != manual` **0**
- 보이는 글자 기술 토큰(`UNKNOWN` / `UNVERIFIED` / `NEED_REVIEW` / `VERIFIED_CANDIDATE` / `null`) **0건** (267 page-checks)
- 푸터 필수 링크 4개·문의 이메일(`mailto:gentlemcw@gmail.com`) 유지 위반 **0**
- 안내띠 렌더링: **63건** = 21개 구장 페이지 × 3 뷰포트 (기대값 일치, `data/courses.json` 에서 자동 계산)
- 구장·가이드 상세 페이지 공식 출처 외부 링크(`target=_blank rel=noopener noreferrer`) 누락 **0** (3뷰포트 합계 288개 링크)
- 뒤로가기 스택 체인: `/course/gyeonggi/yangpyeong/ → /region/gyeonggi/ → /region/ → /` ✅
- 빈 스택 부모 폴백: `/region/seoul/` 에서 뒤로가기 → `/region/` ✅
- 스크롤 복원: 가이드 목록 스크롤 400px → 상세 → 뒤로가기 → 400px 복원 ✅
- `미확인` 표시는 의도된 정직 표기: 로컬 dist 보이는 글자 기준 80개 페이지 275건(뷰포트당) — 상세는 라이브 전수 스캔 결과 참고.

상세 수치: `qa/qa_report_h4.json`, `qa/build_report.json`

### 스크린샷 (360×780, 2x, H4)

- `/workspace/downloads/parkgolf_h4_20261231/h4-m360-home.png` — 홈 (확인된 구장 50)
- `/workspace/downloads/parkgolf_h4_20261231/h4-m360-region-seoul.png` — 서울특별시 지역 페이지 (신규 3곳 포함 5곳)
- `/workspace/downloads/parkgolf_h4_20261231/h4-m360-new-course.png` — H4 신규 구장 상세: 강원 화천 산천어 파크골프장 (확인 못 한 칸 `미확인` 표시)
- `/workspace/downloads/parkgolf_h4_20261231/h4-m360-contact.png` — 보강된 문의 페이지 (문의 이메일·유형·처리 기준 시간)

### 라이브 검증 (2026-12-31, H4, `https://parkgolflink.kr/`)

- 배포: `main` `cc637a8` · `gh-pages` `942f990`(dist subtree split) · GitHub Pages build `status: built`(commit `942f990`)
- `sitemap.xml` HTTP 200 · URL **89개 전수**: HTTP 200 **89/89**, `<meta name="robots" content="index,follow">` **89/89**, `noindex` **0**, 금지어(1음절) **0**
- `google86024c57f47f9ef7.html` HTTP 200 · `/` Naver 메타 태그(`cf4bddd1b76cc050431feb8ba6c700106ee00766`) 유지 · `robots.txt` HTTP 200(`Allow: /` + `Sitemap: https://parkgolflink.kr/sitemap.xml`) · `CNAME` = `parkgolflink.kr` · 주요 에셋 200
- 보이는 글자 전수 스캔(89 URL): `UNKNOWN` **0** · `UNVERIFIED` **0** · `NEED_REVIEW` **0** · `VERIFIED_CANDIDATE` **0** · `null` **0**
- 의도된 한글 표기: `미확인` **275건 / 80 URL**(구장 상세 50곳 177건, 홈 43건, 지역 11곳 35건, 가이드 15편 15건, 소개 3건, 문의 1건, 약관 1건) · `확인 필요` **90건 / 20 URL**(확인 못 한 항목이 있는 신규 구장 20곳의 상세 페이지)
- 라이브 Playwright 스팟 검사: 대표 13경로(홈·서울/경기 지역·문의·약관·소개·개인정보·신규 구장 6곳) × 3뷰포트 = **39건, 0건 실패** (overflow 0px · 17px · 44px · 기술토큰 0 · 푸터 링크 4 + 문의 이메일 1 · console error 0)
- 상세: `qa/live_verify_h4_20261231.json`, `qa/live_playwright_spot_h4_20261231.json`, 스캔 리포트 `/workspace/downloads/parkgolf_h4_20261231/live_scan_report_h4_20261231.md`

## ADDON 반영 요약 (PG-H4-ADDON-20261231, 2026-12-31) — 애드센스 신청 전 최종 위생 점검

- **OG 공유 태그**: `templates/base.html` 에 `og:type` · `og:site_name` · `og:locale` · `og:title` · `og:description` · `og:url`(= canonical) · `og:image`(`https://parkgolflink.kr/assets/og-default.png`, 1200×630) · `og:image:width/height/type/alt` 와 `twitter:card=summary_large_image` 를 넣어 **sitemap 93페이지 전부**에 적용했다(구장·가이드 상세 `og:type=article`, 나머지 `website`). `404.html` 에도 같은 OG 태그가 들어간다.
- **기본 공유 이미지 `/assets/og-default.png`**: 흰 바탕 + 깊은 포레스트(`#0f3d2e`) 브랜드, 헤더와 같은 깃발·공 마크, 큰 한글 문구(파크골프링크 · 전국 파크골프장, 네 칸으로 먼저 봅니다 · 예약 방법 / 관외 이용 / 이용료 / 홀 수 타일 · parkgolflink.kr). 외부 의존성 없이 `scripts/make_og_image.py`(Pillow + 로컬 Noto Sans CJK KR, 2배 렌더 후 LANCZOS 축소)로 생성한 **1200×630 PNG(114,755 bytes)**. `assets/` 에 두어 빌드가 `dist/assets/` 로 복사한다.
- **한글 `404.html`**: `templates/pages/404.html` — 같은 헤더·푸터, 큰 `404` 배지 + `페이지를 찾을 수 없습니다` h1 + 짧은 안내, 높이 56px 버튼 2개 `홈으로 가기`(→ `/`) · `구장 찾기`(→ `/region/`). 어느 깊이의 없는 주소에서도 에셋이 열리도록 절대 경로(`/assets/...`)를 쓴다. **`404.html` 만 `noindex,nofollow`**, sitemap 93 URL 에는 넣지 않는다(빌드가 확인). 나머지 93페이지는 `index,follow` 유지.
- **외부 링크 전수 감사** (`scripts/audit_external_links.py` → `qa/external_link_audit_20261231.json`): 93페이지(+404)에서 타 도메인 외부 URL **84개(62개 호스트)** 추출, 브라우저 User-Agent 로 하나씩(호스트별 간격 유지) 요청 → **HTTP 200 74개**, **연결 시간 초과 10개**(감사 환경에서 응답 없음 — 404·깨짐 아님), **404 로 확인된 외부 링크 0개**. HEAD 를 404/405 로 거부하는 서버(`law.go.kr` 익산시 조례)는 GET 200 으로 확인했고, TLS 체인이 불완전한 기관 사이트 4개(`djsiseol.or.kr` 2 · `gn.go.kr` 1 · `yeyak.gys.or.kr` 1)는 curl 로 200 확인. `http://` 리소스(이미지·스크립트·스타일시트) **0개** — 혼합 콘텐츠 없음. `http://` 앵커 링크 1개(김해 한림술뫼 공식 안내, timeout 으로 https 대체 확인 불가)는 데이터 원문 그대로 두고 기록만 했다. 끊긴 외부 URL 이 없어 URL 수정은 하지 않았다.
  - 시간 초과 10개 호스트: `gimhae.go.kr`(2) · `busan.go.kr`(3) · `incheon.go.kr`(1) · `jinju.go.kr`(1) · `sccouncil.go.kr`(1) · `parkgolf.cauc.or.kr`(1) · `psf.kr`(1).
- **Playwright 전수 점검** (`scripts/qa_addon.py` → `qa/qa_report_addon_20261231.json`): sitemap 93페이지 × 2뷰포트(360×780, 1280×800) = **186건 실패 0**. console error 0 · pageerror 0 · HTTP ≥400 0 · requestfailed 0 · 혼합 콘텐츠 0 · 가로 넘침 0px · body 17px · 금지어 0 · OG 누락/불일치 0. `<img>` 태그는 93페이지 모두 0개(그래픽은 인라인 SVG) → 깨진 이미지 0 · alt 누락 0. 404 로컬 점검(없는 경로 2개 × 2뷰포트): HTTP 404 · 한글 h1 · 버튼 높이 56px · `noindex,nofollow` · 에셋 200 · JS 오류 0(브라우저가 404 문서 자체에 남기는 "status of 404" 콘솔 안내만 예상대로 1건, 분리 기록).
- **배포·라이브 검증** (`scripts/verify_live_addon.py` → `qa/live_verify_addon_20261231.json`): `main` `9dd6d13` · `gh-pages` `72d5f3f`(dist subtree split, 부모 `b426434`) · Pages build `status: built`(commit `72d5f3f`). sitemap 93 URL 전수 HTTP 200 **93/93** · `index,follow` **93/93** · OG 5종 **93/93** · 금지어 0. `/assets/og-default.png` HTTP 200 `image/png` 1200×630. `/no-such-page-check/` HTTP **404** + 한글 404.html(`noindex,nofollow`, 버튼 2개 56px, 절대 경로 에셋 200). `robots.txt`·`sitemap.xml`·`google86024c57f47f9ef7.html`(sha256 일치)·Naver 메타·`CNAME` 무변경. 라이브 Playwright 360px 3페이지(홈·구장·404): console 0 · pageerror 0 · overflow 0px.
- **최종 감사 JSON**: `/workspace/downloads/parkgolf_addon_20261231/pg_h4_addon_audit_20261231.json`, 스크린샷: `addon-m360-home.png` · `addon-m360-course.png`(경주파크골프장 2구장) · `addon-m360-404.png`.
- **고정 파일**: `about.html`·`contact.html`·`terms.html`·`privacy.html` 의 `<main>`·푸터 해시 무변경(바뀐 것은 `base.html` 의 OG/twitter 메타 추가뿐). `robots.txt`·`sitemap.xml`(93 URL 동일)·`google86024c57f47f9ef7.html`·Naver 메타·`dist/CNAME`·`dist/.nojekyll` 무변경. WhiskyWorld 저장소·폴더는 건드리지 않았다.

## AI 문구 정리 P0-1~P0-4 반영 (PG-AI-COPYFIX-20270101, 2027-01-01)

`/workspace/downloads/parkgolf_copyfix_20270101/ai_copyfix.json` 의 **P0-1~P0-4 만** 공통 템플릿·빌드에 반영했다. P0-5~P0-8, 가이드 제목·본문, URL·slug, `sitemap.xml`(93 URL), `robots.txt`, `404.html`, `og-default.png`, Google/Naver 확인 파일·메타, 정책 5페이지 본문은 손대지 않았다.

- **P0-1 (가이드 15편 문서 안내 삭제)**: `scripts/build.py` 가 `guides.json` 의 `note` 행을 출력하지 않게 하고, `data/guides.json` 의 `note`·`editorial_standard` 필드를 지웠다. 가이드 15편에서 '문서 안내'(협회 규정 PDF 세부 조항…쿠팡파트너스·외부 제휴 링크 없음) 행 삭제, 0건.
- **P0-2 (편집 기준 박스 → 한 줄)**: `source-slot` 의 '편집 기준' 행(가이드 15 · 구장 50 · 지역 17 · 테마 4 = **86페이지**)과 4종 편집 기준 문구를 모두 지우고, 제목을 `공식 출처 · 최종 확인일` 로 바꾸고, 같은 자리에 한 줄 `요금과 예약 방법은 바뀔 수 있습니다. 가기 전에 구장 안내를 확인해 주세요.` 를 넣었다(`templates/partials/source_slot.html`, `.source-note`). 86/86페이지 1회씩.
- **P0-3 (홈 문장 교체)**: 홈 첫 화면 리드를 `가기 전에 꼭 알아야 할 예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다.` 로 교체. PG-H4-COPYFIX 가 지목한 나머지 3문장도 '미확인' 설명 없이 교체 — 범례 설명 → `모든 구장 페이지 맨 위에 같은 네 칸이 있습니다. 공식 안내에서 확인한 내용부터 먼저 보여드립니다.`, 정보 기준 안내 → `공식 출처 우선 · 최종 확인일 표시 · 운영기관 공식 안내가 항상 우선합니다.`(+소개·약관 링크), 하단 기준 문장 → `공식 출처에서 확인한 구장 정보를 게시합니다. 데이터 기준일 2026-12-31.` 4칸 범례의 '미확인' 선택지 4곳은 `전화 확인 필요` 로 바꿨다.
- **P0-4 ('미확인'·'확인 필요' 숨김·통일)**: `data/courses.json` 원본·VERIFIED 사실 데이터는 수정하지 않고 렌더 단계에서 처리했다.
  - 목록 카드(홈·`/region/`·지역 17·테마 4): 모르는 칸은 카드에서 숨김 — 미니 칸 **135칸**(20개 구장) 제거.
  - 구장 상세 4칸 요약: 모르는 칸 35칸(예약 9 · 관외 13 · 요금 7 · 홀 수 6)은 `전화 확인 필요`(상세 `운영기관에 전화로 문의해 주세요`, 점선 muted 톤)로 통일.
  - 상세 본문: 모르는 값 불릿 28줄·문단 18개·내부 메모 문단 20개 삭제(내용이 빈 섹션 32개는 통째로 제외).
  - 기본 정보: `월요일 운영 확인 필요` 배지 11곳 숨김, 주차 문구의 `; 요금·면수 미확인` 꼬리 8곳 정리, 카드 한 줄의 `요금 확인 필요` 7곳은 `확인일 2026-12-31` 만, 주소 없는 구장의 `정기 휴장일 · 확인 필요` 리드 2곳은 지역·공식 출처 문구로 대체.
- **QA**: `scripts/qa_h4.py` 로컬 전수 **93페이지 × 3뷰포트 = 279/279 PASS** (overflow 0px · body 17px · touch 44px · console 0 · 금지어 0 · 보이는 글자 '미확인' 0). `scripts/qa_copyfix_p0.py` → `qa/copyfix_p0_local.json` **PASS**: P0-1 옛 문구 0 · P0-2 옛 문구 0, 한 줄 안내 86/86p · P0-3 새 문장 true, 홈 옛 '미확인' 설명 0 · P0-4 '미확인' 0, '확인 필요' 39건 전부 `전화 확인 필요`(그 외 0) · 금지어 0 · 기술 토큰 0 · 대표 18경로 × 3뷰포트 실패 0.
- **배포·라이브 검증** (`scripts/verify_live_copyfix_p0.py` → `qa/live_verify_copyfix_p0_20270101.json`): `main` `0e19697` · `gh-pages` `2d24b37` · Pages build `status: built`(commit `2d24b37`). `sitemap.xml` 93 URL 전수 HTTP **200 93/93** · `index,follow` **93/93** · 금지어 0 · 기술 토큰 0 · 보이는 글자 '미확인' **0** · '확인 필요' **39건 전부 `전화 확인 필요`**(21페이지: 홈 4 + 구장 상세 35) · P0-1/P0-2 옛 문구 0 · 한 줄 안내 86/86p. 캐시 버스터(`?cb=`) 확인: 홈(P0-3 새 문장 4칸 범례 `전화 확인 필요`), `/guide/what-is-parkgolf/`(문서 안내 0·편집 기준 0·한 줄 안내 1), `/course/jeju/jeju-aradong-parkgolf/`(전화 확인 필요 3·한 줄 안내 1) 모두 200. 라이브 Playwright 360px 3페이지: console 0 · pageerror 0 · HTTP ≥400 0 · overflow 0px · h1 표시 · '미확인' 0.
- **스크린샷(라이브 360px)**: `/workspace/downloads/parkgolf_copyfix_20270101/p0-m360-home.png` · `p0-m360-guide.png` · `p0-m360-course.png` (전체 페이지본 `p0-m360-{home,guide,course}-full.png` 동봉).

## AI 문구 정리 P0-5~P0-8 반영 (PG-AI-COPYFIX-20270101, 2027-01-01)

`/workspace/downloads/parkgolf_copyfix_20270101/ai_copyfix.json` 의 **P0-5~P0-8 만** 반영했다. 직전 커밋의 P0-1~P0-4, URL·slug, `robots.txt`, `sitemap.xml`(93 URL), `404.html`, `og-default.png`, 정책 5페이지, Google/Naver 확인 파일·메타, 위스키월드·구글 시트는 손대지 않았다. 바뀐 파일: `data/guides.json`, `data/courses.json`, `scripts/build.py`, `scripts/qa_copyfix_p058.py`(+ `dist/`).

- **P0-5 (`/guide/etiquette-manner/`)**: 제목 `파크골프 매너 10가지: 처음 가도 눈치 안 보는 법` → **`파크골프 매너 5가지: 처음 가도 눈치 안 보는 법`**. 본문 표는 5행(안전 확인·정숙 유지·속도 조절·잔디 보호·서로 배려)이고 공식 출처(협회 규정 목록)가 매너 10가지를 열거하지 않아, 출처 없는 항목을 지어내 늘리지 않고 제목을 표·요약 개수(5)에 맞췄다. 보이는 글자 `매너 10가지` **0건**.
- **P0-6 (`/theme/free/` 당정근린공원 파크골프장 — 2027-01-01 기준 조회)**: 하남도시공사 대관안내(`https://www.huic.co.kr/www/contents.do?key=130`)에서 이용요일 화·목·토, `매주 월요일 정기 휴장`, `3월~4월 잔디 생육기간 휴장`을 직접 확인했다. 무료 시범 운영 기간은 **2027년 2월 28일까지 연장**, 정식 운영은 **2027년 5월 1일 예정**이라는 운영사항 변경 공지 내용이 2차 출처 여러 곳(make2t 2026-12-21, pgc.kr, parkgolf24 2026-12-29 업데이트, 경인일보 2026-10-20 “임시운영 기간인 내년 2월 중순까지 운영한 후 5월 정식개장”)에서 일치했다(1차 변경 공지 원문은 직접 열지 못함). 2027-01-01 현재는 무료 시범 운영 중이므로 **무료 목록 유지** — 요금 표현을 `무료 시범 운영 (2027년 2월 28일까지)`, 안내띠 `2027년 2월 28일까지 무료 시범 운영`, 이용요금 문단 `정식 운영은 2027년 5월 1일 예정이며, 정식 운영 요금은 운영기관에 전화로 확인해 주세요`로 정리하고 기본정보 휴장일을 `매주 월요일 정기 휴장, 3월~4월 잔디 생육기간 휴장`(월요일 휴장 배지, `open_monday=false`)으로 바로잡았다. 공식 출처에 하남도시공사 대관안내 추가. `2026년 12월 31일까지` **0건**. 무료 구장 **15곳** 유지·일관: 홈 타일 `15곳`, `/theme/free/` `총 15곳`·카드 15장·안내문 새 기간, 홈·`/region/` 필터 `data-free="1"` 15개(`무료` 칩 → `표시 15곳`).
- **P0-7 (`/theme/open-monday/` 아라동파크골프장)**: `open_monday` True → null. 확인된 월요일 운영은 **8곳 → 7곳**(천안 유관순·창원 대산면·양평·동락·기흥호수공원·강릉·산천어). 홈 타일 `7곳`, 테마 배지 `총 7곳`, 제목 `월요일 정상 운영으로 확인된 구장 7곳`, 카드 7장, 홈·`/region/` 필터 `data-monday="1"` 7개(`월요일 운영` 칩 → `표시 7곳`). 아라동은 확인된 목록에서 빼고 페이지 상단 **`방문 전 전화 확인 — 확인된 목록에서 제외`** 상자에 이유(제주도 파크골프장 현황표엔 주간 정기 휴장일이 없지만 다른 공지는 화요일 휴장)와 전화 `064-746-1774`로 분리했다. 상세 휴장일 문구도 “현황표와 일부 공지가 달라 방문 전 전화로 확인해 주세요”로 정리. 정기 휴장일이 없어 월요일 운영을 확인하지 못한 구장 수는 부분 휴장(심학산·성남시)과 전화 확인(아라동)을 빼고 **8곳**으로 정확히 표기.
- **P0-8 (`winter-closure`·`reservation-methods`·`join-club`)**:
  - `reservation-methods`: 출처 라벨 `파크골프링크 검증 완료 구장 공식 예약 안내 (서울·부산·세종 등)` 삭제 → 실제 문서에 맞는 `서울특별시 — 월드컵공원 제2파크골프장 개장 안내 (온라인 예약)`로 교체하고 부산광역시 대저생태공원·세종특별자치시 금강파크골프장 공식 안내 추가(3개). `전국 … 4가지로 나뉩니다` → `공공 … 4가지 방식으로 나뉩니다`, `많습니다`·`접수 시작 직후 마감`·`당일 번호표 배부`·`통화량 많음` 등 출처가 없는 단정을 낮췄고, FAQ 서울 예시는 월드컵공원·잠실 모두 온라인 예약(구장 데이터·서울시 자료)으로 맞췄다.
  - `winter-closure`: 유일한 출처가 서울 실내운동 가이드(스크린 파크골프)여서 동절기·3~4월 휴장·표의 구장 예시를 뒷받침하지 못했다. 요약을 `파크골프장마다 동절기나 봄철 잔디 생육기에 휴장하는 기간이 달라, 방문 전 운영기관 공지를 확인해야 합니다`로 낮추고 `일부 5월 초`·`남부 지역 일부나 인조잔디 구장`·`…경우가 많습니다` 등 단정을 제거했다. 표의 실제 예시(인천 송도 1월 초~3월 말, 서울 잠실 12~3월, 대전 갑천·천안 유관순·경주 1구장 3~4월)는 해당 구장 공식 안내 5건을 출처로 보강해 뒷받침(총 6개).
  - `join-club`: 협회 파크골프 소개 외에 `시·도협회 안내`(`https://www.kpga7330.com/association/regional`)를 출처로 추가. `1~2회 게스트`·`클럽이 많아`·`많은 지역 파크골프장` 등 출처 없는 단정을 삭제·완화하고 지역 협회·구장 안내판 문의로 안내.
  - 3편 모두 내부 검수 언어(`검증 완료`) **0건**.
- **보리 관찰(아라동 상세 `관련 이용 가이드` 아래가 비어 보임)**: 로컬·라이브 HTML 모두 제목 아래 3개 링크가 정상 렌더되고, 로컬 360px Playwright에서 328×52px 링크 3개가 보였다(제목과 링크가 다음 화면으로 걸쳐 잘려 보인 캡처 착시). 코드·CSS 결함이 아니어서 수정하지 않았고, 라이브 360px 캡처 `p058-m360-aradong-related.png`로 확인한다.
- **QA**: `scripts/qa_h4.py` 로컬 전수 **93페이지 × 3뷰포트 = 279/279 PASS** (overflow 0px · body 17px · touch 44px · console 0 · 금지어 0 · `미확인` 0). `scripts/qa_copyfix_p058.py` → `qa/copyfix_p058_local.json` **PASS**: P0-5 표 5행·옛 제목 0 · P0-6 무료 15곳·새 기간·옛 기간 0·당정 huic 출처 · P0-7 월요일 7곳·아라동 카드 0·전화 안내·data-monday 7 · P0-8 `검증 완료` 0·출처 3/6/2·옛 표현 0 · 공통 `미확인` 0·`확인 필요`는 `전화 확인 필요`만·금지어 0·기술 토큰 0 · 필터 칩 `전체 50 / 무료 15 / 월요일 운영 7` · 아라동 관련 가이드 3링크 렌더.
- **배포·라이브 검증** (`scripts/verify_live_copyfix_p058.py` → `qa/live_verify_copyfix_p058_20270101.json`): `main` `e0efbde` · `gh-pages` `e82e5f7`(dist 동기화, 부모 `2d24b37`) · GitHub Pages build `status: built`(commit `e82e5f7`). `sitemap.xml` 93 URL 전수(`?cb=`): HTTP **200 93/93** · `index,follow` **93/93** · 금지어 0 · 보이는 글자 `미확인` **0** · `확인 필요` **39건 전부 `전화 확인 필요`**(21페이지) · `검증 완료` 0 · `2026년 12월 31일까지` 0 · `매너 10가지` 0. 핵심 9경로(홈·매너·무료 테마·월요일 테마·`winter-closure`·`reservation-methods`·`join-club`·아라동 상세·당정 상세) 모두 200 PASS — 홈 테마 타일 무료 15곳/월요일 7곳·`data-free="1"` 15·`data-monday="1"` 7·라이브 필터 칩 `전체 50 / 무료 15 / 월요일 운영 7`, 매너 제목 5가지·표 5행, 무료 테마 카드 15장(당정 새 기간), 월요일 테마 카드 7장·아라동 카드 0·전화 확인 상자(064-746-1774)·미확인 8곳 주석, 가이드 공식 출처 6/3/2, 당정 새 요금·huic 출처·`월요일 휴장` 배지, 아라동 상세 전화 확인 3칸. 라이브 Playwright 360×780(2x): overflow 0px · console 0 · pageerror 0 · HTTP ≥400 0 · h1 표시 · `미확인` 0. 아라동 상세 `관련 이용 가이드`는 라이브에서도 제목과 링크 3개(각 328×52px, 모두 화면 안)가 정상 렌더 — 빈 영역이 아니다.
- **스크린샷(라이브 360px, 2x)**: `/workspace/downloads/parkgolf_copyfix_p05_8_20270101/p058-m360-etiquette.png` · `p058-m360-theme-free.png` · `p058-m360-theme-monday.png` · `p058-m360-aradong-related.png`.

## AI 문구 정리 — 가이드 15편 제목·본문 자연화 (PG-AI-COPYFIX-20270101, 2027-01-01)

`/workspace/downloads/parkgolf_copyfix_20270101/ai_copyfix.json` 의 `guide_titles`·`guide_bodies`·`template_fixes` 중 가이드 해당분만 반영했다. 바뀐 파일: `data/guides.json`, `scripts/build.py`, `templates/pages/guide.html`, `templates/pages/guide_index.html`, `scripts/verify_live_copyfix_guides.py`(+ `dist/` 가이드 16·구장 50의 관련 가이드 링크·홈·테마 4). URL·slug·`official_sources`·`related`·`checked_date` 와 `sitemap.xml`(93 URL)·`robots.txt`·정책 5페이지·`404.html`·에셋·Google/Naver 확인 파일은 그대로다.

### 가이드 15편 제목 변경 (전 → 후)

| # | slug | 전 | 후 |
| --- | --- | --- | --- |
| 1 | `what-is-parkgolf` | 파크골프란? 일반 골프와 다른 점 한눈에 정리 | 파크골프, 일반 골프와 뭐가 다를까요? |
| 2 | `beginner-essentials` | 파크골프 초보 준비물 총정리 (필수·선택 구분) | 파크골프 처음 갈 때 준비물, 뭘 챙겨야 할까요? |
| 3 | `how-to-choose-club` | 파크골프채 고르는 법: 길이·무게·가격대별 기준 | 내 키와 힘에 맞는 파크골프채, 어떻게 고를까요? |
| 4 | `ball-glove-shoes` | 파크골프 공·장갑·신발 선택 기준과 주의사항 | 파크골프 공·장갑·신발, 아무거나 써도 될까요? |
| 5 | `basic-rules` | 파크골프 기본 규칙 쉽게 이해하기 (초보 필수) | 벌타는 무조건 2타일까요? 파크골프 기본 규칙 |
| 6 | `score-calculation` | 파크골프 점수 계산법과 스코어카드 보는 법 | 파크골프 점수는 어떻게 셀까요? 스코어카드 보는 법 |
| 7 | `reservation-methods` | 파크골프장 예약 방법 4가지 총정리 (선착순·온라인) | 파크골프장 예약 방법 4가지, 어떻게 다를까요? |
| 8 | `find-free-courses` | 무료 파크골프장 찾는 법과 이용 시 확인 사항 | 무료 파크골프장, 어디서 찾을 수 있을까요? |
| 9 | `out-of-town-guide` | 파크골프장 관외(타지역) 이용 가능 기준과 주의점 | 다른 지역 파크골프장도 갈 수 있을까요? |
| 10 | `join-club` | 파크골프 동호회 가입 방법과 초보 첫 방문 팁 | 파크골프 동호회, 처음엔 어떻게 들어갈까요? |
| 11 | `tournament-guide` | 파크골프 대회 참가 방법·자격·준비 절차 | 파크골프 대회, 일반 동호인도 나갈 수 있을까요? |
| 12 | `winter-closure` | 겨울철 파크골프장 휴장 기간과 잔디 보호 안내 | 겨울철 파크골프장, 언제 쉬고 언제 열까요? |
| 13 | `screen-parkgolf` | 스크린 파크골프란? 일반 구장과 비용·규칙 차이 | 스크린 파크골프, 야외 구장과 뭐가 다를까요? |
| 14 | `etiquette-manner` | 파크골프 매너 5가지: 처음 가도 눈치 안 보는 법 | 처음 가도 눈치 안 보려면? 파크골프 매너 5가지 |
| 15 | `faq` | 파크골프 자주 묻는 질문 (예약·할인·준비물·규칙) | 만 65세면 파크골프 무료일까요? 자주 묻는 질문 |

`meta title`·`og:title`·`twitter:title`·`h1`·브레드크럼·목록 카드·홈 카드·이어서 보기·전후 이동·구장/테마의 관련 가이드 링크까지 모두 `guides.json` 의 `title` 을 그대로 불러와 일관 반영된다.

### 가이드 본문 15편 교정

- **`what-is`**: `장비 1세트`·`운동량과 재미를 함께 챙길 수 있습니다`·`본인 키와 힘에 맞는` → 사람 말투로 다시 쓰고, 비용은 구장 데이터에 맞춰 `무료부터 1만 원 안팎`으로 정리.
- **`beginner`**: `식수` → `물 한 병`, 대여료 숫자(`1,000~3,000원 수준`) 삭제 — 협회 규정 출처는 복장·신발 기준뿐이라 대여료는 `구장마다 다르니 예약할 때 물어보라`로 출처를 구분.
- **`club`/`ball`**: 공식 출처가 아닌 채 가격대 표(`20~30만 원대` 등)를 지우고 `가격은 매장마다 다르다`는 문단으로 교체(표도 제거). `사계절 마른 잔디가 많은 겨울·봄` 충돌 문장은 `여름철 초록 잔디 → 흰색·노란색 / 마르는 늦가을·겨울 → 주황·빨강·형광색`으로 수정. 장갑 제목을 `장갑은 꼭 맞는 스포츠 장갑이면 됩니다`로 내용과 맞춤.
- **`rules`/`score`**: 벌타 2타 반복을 줄이고(도입·첫 섹션·위험 상황 설명에만), `드롭`(손에 쥔 공을 떨어뜨려 놓기)·`플레이스`(정해진 자리에 바로 놓기)를 풀어 씀. `적을수록 앞섭니다`·`준수한 편` 삭제.
- **`reservation`/`find-free`/`out-of-town`/`join`**: 내부 용어(`배지`·`카드`) 제거, 근거 없는 `2027년 유료 전환`·`동호인 몰림` 단정 삭제, 지역사랑상품권 환급은 보도자료 문투(`지역 상권과 연계`)를 빼고 나주 남평·정읍 신태인 예로 사실만 표기(구장 데이터 일치), 관외 요금 차이는 배수 단정 대신 `구장마다 다름`으로.
- **`tournament`/`winter`/`screen`/`etiquette`/`faq`**: `로컬룰 숙지`→`대회 규정 읽기`, `동절기`·`영업일`→`겨울철`·`여는 날`(공식 출처 라벨 `인천시설공단 — 송도파크골프장 안내(동절기 휴장)` 은 P0-8 출처라 그대로), `구현 방식`→`시설에서 쓰는 스크린 시스템`, `가장 사랑받는 한 마디`→`첫 방문엔 먼저 인사 한마디`, `/contact.html` 원시 경로→`문의하기` 인라인 링크(`{{CONTACT_LINK}}` 토큰), 채 가격 중복 복사 삭제.
- **P0-8 보존**: `reservation-methods` 3개·`winter-closure` 6개·`join-club` 2개 공식 출처 링크와 완화한 사실 범위 그대로. `검증 완료` 0, 옛 단정 문구 0.

### 가이드 템플릿 자연화

- `읽는 시간 약 3분` 칩 삭제(15편 전부), `meta-row` 는 `공식 출처 확인 · 2026-12-31` 하나만.
- `한눈에 보기` 요약 박스(도입문과 같은 첫 불릿 복사) 삭제 — `summary_3lines` 필드와 `guide_summary_html` 제거, 도입문(`summary`) 하나만 남김.
- `표로 보기` 공통 제목 → 글마다 `table_title`(예: `파크골프와 일반 골프 비교`, `꼭 지킬 매너 5가지`). 비교가 아닌 가격표(club)는 삭제.
- FAQ가 1개뿐인 7편(`find-free-courses`·`out-of-town-guide`·`join-club`·`tournament-guide`·`winter-closure`·`screen-parkgolf`·`etiquette-manner`)은 `자주 묻는 질문` 제목 대신 그 질문을 h2로 올리고 답을 문단으로 표시.
- `본인`·`해당` 제거, `~인 경우가 많습니다`·`확인하세요` 일변도 표현을 줄이고 글마다 실제 행동(예약 화면 보기, 전화로 물어보기, 안전한 자리로 옮기기 등)으로 끝냄.
- 가이드 목록(`/guide/`) 도입문·안내 문구 자연화(내부 검수 메모 `규정 세부 조항 번호는 원문 직접 대조 전이므로 단정하지 않고` 삭제).

### QA · 배포 · 라이브 검증

- **로컬 QA**: `scripts/qa_h4.py` **93페이지 × 3뷰포트 = 279/279 PASS**(overflow 0px · body 17px · touch 44px · console 0 · 금지어 0 · `미확인` 0). `scripts/qa_copyfix_p0.py` **FAILURES 0**(P0-1~4 회귀 0 · 한 줄 안내 86/86p). `scripts/qa_copyfix_p058.py` **FAILURES 0**(매너 5가지·표 5행, 무료 15·월요일 7, 출처 3/6/2, `검증 완료` 0). 두 스크립트의 옛 제목 assertion 은 없었고, 매너 제목 assertion `파크골프 매너 5가지` 는 새 제목에 그대로 들어 있어 수정 없이 통과했다.
- **로컬 스캔**: 보이는 글자 기준 `읽는 시간` 0 · `한눈에 보기` 0 · `표로 보기` 0 · `/contact.html` 0 · 옛 제목 패턴(`총정리`·`한눈에 정리`·`쉽게 이해하기`·`(초보 필수)`·`선택 기준과 주의사항`) 0 · `가장 사랑받는` 0 · `로컬룰` 0 · `구현 방식` 0 · `영업일` 0 · `식수` 0.
- **배포**: `main` `7377573` · `gh-pages` `e2aad0a`(dist 동기화, 부모 `e82e5f7`) · GitHub Pages build `status: built`(commit `e2aad0a08b17fc8eff03c76d5a1c1fc33b1ed221`, 2026-12-31T19:51:48Z).
- **라이브 검증**(`scripts/verify_live_copyfix_guides.py` → `qa/live_verify_copyfix_guides_20270101.json`): `sitemap.xml` 93 URL 전수(`?cb=`): HTTP **200 93/93** · `index,follow` **93/93** · 금지어 0 · `미확인` 0 · `확인 필요` 39건 전부 `전화 확인 필요` · `검증 완료` 0 · 보이는 글자 `/contact.html` 0 · `읽는 시간` 0 · `한눈에 보기` 0 · `표로 보기` 0 · 옛 제목 패턴 0 · 기술 토큰 0. 가이드 15편 전부 200, 새 제목이 `title`·`og:title`·`h1`·브레드크럼에 일치, `lead` 와 첫 본문 문단 중복 0, 단일 FAQ 제목=질문, 다중 FAQ는 `자주 묻는 질문`. `/guide/` 목록 15행 모두 새 제목·내부 메모 0, 홈 가이드 카드 6편 새 제목 일치. 공식 출처 3/6/2 보존, 매너 표 5행, `faq` 문의하기 링크 PASS. 라이브 Playwright 360×780(2x): `목록`·`what-is`·`etiquette` overflow 0px · console 0 · pageerror 0 · HTTP ≥400 0 · h1 표시.
- **스크린샷(라이브 360px, 2x)**: `/workspace/downloads/parkgolf_copyfix_guides_20270101/guides-m360-list.png` · `guides-m360-what-is.png` · `guides-m360-etiquette.png`.

## AI 문구 정리 — 홈 카피 자연화 (PG-AI-COPYFIX-20270101, 2027-01-01)

`/workspace/downloads/parkgolf_copyfix_20270101/ai_copyfix.json` 의 `page_fixes.home` 3건만 반영했다. **홈(`dist/index.html`) 1장만** 바뀌고 다른 92페이지·템플릿·데이터·URL·`sitemap.xml`(93 URL)·`robots.txt`·인증파일·`CNAME`·에셋은 그대로다. 바뀐 파일: `templates/pages/home.html`, `scripts/build.py`(홈 전용 `HOME_THEME_DESCS`), `scripts/qa_copyfix_p0.py`(P0-3 홈 문장 상수 갱신), `dist/index.html`.

| 위치 | 전 | 후 |
| --- | --- | --- |
| 홈 h1 | 파크골프장, 네 칸으로 먼저 봅니다. | 파크골프장, 가기 전에 네 가지만 먼저 보세요 |
| 홈 리드 | 가기 전에 꼭 알아야 할 예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다. | 예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다. (h1과 겹치던 `가기 전에` 제거) |
| 무료 타일 | 이용료가 무료로 공식 확인된 구장 · 15곳 | 돈 내지 않고 칠 수 있는 곳 · 15곳 |
| 관외 타일 | 관외(타지역) 주민도 이용 가능한 구장 · 12곳 | 타지역 주민도 갈 수 있는 곳 · 12곳 |
| 온라인 예약 타일 | 온라인 예약·온라인 사전예약을 운영하는 구장 · 34곳 | 집에서 미리 예약할 수 있는 곳 · 34곳 |
| 월요일 타일 | 월요일에 정기 휴장하지 않는 구장 · 7곳 | 월요일에도 여는 곳 · 7곳 (아라동 분리 기준 유지, `8곳` 0) |
| 정보 기준 섹션 | `정보 기준` 제목 + 안내 박스 + `데이터 기준일 2026-12-31.` | 제목·박스 삭제, 한 줄 알약 `구장 정보는 운영기관 공식 안내를 기준으로 하며, 최종 확인일은 2026-12-31입니다.` |

- 홈 테마 타일 설명만 `HOME_THEME_DESCS` 로 갈아 끼워 `/region/` 타일(기존 `THEMES.desc`)·테마 4페이지는 건드리지 않았다. 타일 제목은 테마 페이지와 같은 이름을 유지한다.
- `qa_copyfix_p0.py` 의 `P03_NEW` 는 홈 리드 문장이 바뀐 만큼 새 문장으로 갱신했다(검사 취지 동일: 홈에 새 문장이 있고 옛 문장 0). `qa_copyfix_p058.py` 의 홈 타일 정규식(`무료 파크골프장.*?15곳`, `월요일 여는 파크골프장.*?7곳`)은 제목을 유지해 수정 없이 통과했다.
- **로컬 QA**: `qa_copyfix_p0.py` FAILURES 0 · `qa_copyfix_p058.py` FAILURES 0 · `qa_h4.py` **93페이지 × 3뷰포트 = 279/279 PASS**(overflow 0px · body 17px · touch 44px · console 0 · 금지어 0 · `미확인` 0).
- **배포·라이브 검증**(`scripts/verify_live_home_20270101.py` → `qa/live_verify_home_20270101.json`): `main` `e868f29` · `gh-pages` `8b6829a`(dist 동기화, 부모 `265520b`) · GitHub Pages build `status: built`(commit `8b6829a`). `sitemap.xml` 93 URL 전수(`?cb=`) HTTP **200 93/93** · `index,follow` **93/93** · 금지어 0 · `미확인` 0 · `확인 필요` 39건 전부 `전화 확인 필요` · 기술 토큰 0 · 비홈 92페이지 라이브 sha256 = 로컬 dist(변경 없음). 홈: 새 h1·리드 노출, 옛 문구 0(`네 칸으로 먼저 봅니다`·`가기 전에 꼭 알아야 할`·옛 테마 설명 4개·`정보 기준`·`공식 출처 우선`·`데이터 기준일`), 테마 타일 4개(15/12/34/7곳)·`8곳` 0, 한 줄 알약 1개. `robots.txt`·`sitemap.xml`·`google86024c57f47f9ef7.html`·`CNAME`·`.nojekyll` 해시 무변경. 라이브 Playwright 360×780(2x) 홈: overflow 0px · console 0 · pageerror 0 · HTTP ≥400 0 · h1 표시.
- **스크린샷(라이브 360px, 2x)**: `/workspace/downloads/parkgolf_home_20270101/home-m360.png`(+ 같은 폴더 `home-m360-themes.png` · `home-m360-bottom.png`).

## AI 문구 정리 — region 카피 자연화 (PG-AI-COPYFIX-20270101, 2027-01-01)

`ai_copyfix.json` 의 `page_fixes.region` 2건과 `template_fixes`(상단 확인일 1회·'확인된 구장' 정리·편집자 시점 삭제)를 지역 18페이지에만 반영했다. **`dist/region/` 하위 18개 HTML만** 바뀌고 홈·테마·구장 상세·가이드·정책·`404.html`·데이터·URL·`sitemap.xml`(93 URL)·`robots.txt`·인증파일·`CNAME`·에셋은 그대로다. 바뀐 파일: `templates/pages/region.html`, `templates/pages/region_index.html`, `scripts/build.py`(지역 렌더 + `korean_date`), `dist/region/**` 18개.

| 위치 | 전 | 후 |
| --- | --- | --- |
| 지역 상세 리드 (17p) | 서울특별시 지역의 파크골프장 정보를 모읍니다. 예약 방법·관외 이용·이용료·홀 수를 공식 출처로 확인된 구장만 4칸 요약 카드로 보여 드립니다. | **서울에 있는 파크골프장 5곳입니다. 예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다.** (지역 약칭+실제 구장 수: 서울 5·경기 7·강원 5·경북 5·경남 4·충남/대전/전북/대구/부산 3·인천/전남 2·충북/세종/광주/울산/제주 1 = 합 50) |
| 지역 상세 상단 | `서울 · 5곳` + 칩 `확인된 구장 5곳` / `최종 확인일: 2026-12-31` | 중복인 구장 수 줄·`확인된 구장` 칩 삭제, 칩 **`2026년 12월 31일 확인`** 하나 |
| 목록 소제목 | `<h2>확인된 구장</h2>` | **삭제** — 목록이 바로 이어지고 섹션은 `aria-label="{약칭} 파크골프장 목록"` |
| 출처 행 | `각 구장 페이지의 공식 출처 링크 참조 (확인된 구장 5곳)` / `데이터 기준일 2026-12-31` | `각 구장 페이지의 공식 출처 링크` / `2026-12-31` (출처 슬롯 제목·안내 한 줄은 공용 그대로) |
| 상세 메타 설명 | …공식 출처로 확인된 구장만 게시합니다. | `서울특별시에 있는 파크골프장 5곳입니다. 예약 방법, 타지역 주민 이용 여부, 이용료, 홀 수를 구장마다 정리했습니다.` |
| `/region/` 제목 | 전국 17개 지역 파크골프장 | **전국 17개 시·도 파크골프장 50곳** |
| `/region/` 리드 | 전국 17개 시·도에서 공식 출처로 확인된 구장 50곳을 지역별로 모았습니다. 구장명·지역 검색과 조건 필터로 원하는 구장을 찾아보세요. | `지역 이름을 눌러 그 지역 구장만 모아 보거나, 구장 이름·지역으로 검색하고 조건을 골라 찾아보세요.` |
| `/region/` 상단 칩 | `지역 17곳` / `확인된 구장 50곳` / `최종 확인일: 2026-12-31` | 칩 **`2026년 12월 31일 확인`** 하나 (구장 수는 h1·타일·필터에 유지) |
| `/region/` 테마 타일 | 이용료가 무료로 공식 확인된 구장 등 옛 설명 4개 | 홈과 같은 `HOME_THEME_DESCS` (돈 내지 않고 칠 수 있는 곳 · 타지역 주민도 갈 수 있는 곳 · 집에서 미리 예약할 수 있는 곳 · 월요일에도 여는 곳) · **15/12/34/7곳** |
| `/region/` 안내문 | 지역 이름을 누르면 그 지역의 구장 목록과 확인 현황을 볼 수 있습니다. 구장 정보는 공식 출처로 확인된 기록만 게시합니다. | `원하는 구장을 못 찾았거나, 다녀와 보니 안내와 다른 점이 있으면 문의하기로 알려 주세요.` (`/contact.html` 인라인 링크) |

- `/region/` 테마 타일도 `HOME_THEME_DESCS` 를 쓰게 되어 직전 홈 라운드의 "`/region/` 타일은 기존 설명 유지" 메모를 이 라운드에서 닫았다(테마 4페이지는 `THEMES.desc` 를 쓰지 않아 무변경).
- 구장 카드 한 줄(`확인일 2026-12-31 · 요금 …`), 미니칸 라벨, 헤더 `공식 출처 확인`·푸터·출처 슬롯(제목 `공식 출처 · 최종 확인일`, 안내 한 줄)은 홈·테마·구장 상세와 공용이라 손대지 않았다. 옛 `qa_pre_adsense.py` 는 이전 단계에서 이미 낡은 스크립트라 수정하지 않았다.
- **로컬 QA**: `qa_copyfix_p0.py` **FAILURES 0**(한 줄 안내 86/86p · `미확인` 0 · 금지어/토큰 0) · `qa_copyfix_p058.py` **FAILURES 0**(무료 15·월요일 7·필터 50/15/7) · `qa_h4.py` **93페이지 × 3뷰포트 = 279/279 PASS**(overflow 0px · body 17px · touch 44px · console 0). 빌드 `git diff --stat`: `dist/region/` 18개 HTML만 변경.
- **배포·라이브 검증**(`scripts/verify_live_region_20270101.py` → `qa/live_verify_region_20270101.json`): `main` `f29fd04` · `gh-pages` `a19ab47`(dist 동기화, 부모 `8b6829a`) · GitHub Pages build `status: built`(commit `a19ab47`). `sitemap.xml` 93 URL 전수(`?cb=`) HTTP **200 93/93** · `index,follow` **93/93** · 금지어 0 · `미확인` 0 · `확인 필요` 39건 전부 `전화 확인 필요` · 기술 토큰 0 · 지역 18페이지 라이브 sha256 = 로컬 dist · **비region 75페이지 라이브 sha256 = 직전 배포(`8b6829a`)와 동일(무변경)**. 지역 상세 17페이지 전부 새 리드(약칭·카드 수 일치)·칩 `2026년 12월 31일 확인`·`확인된 구장` h2 0·옛 문구 0·출처 행 2줄 확인. `/region/`: h1·리드·칩·테마 타일 4개(15/12/34/7)·지역 타일 17개(합 50)·카드 50·필터 50/15/7·새 안내문+문의하기 링크·옛 문구 0. `robots.txt`·`sitemap.xml`·`google86024c57f47f9ef7.html`·`CNAME`·`.nojekyll` 해시 직전 배포와 동일. 라이브 Playwright 360×780(2x): `/region/`·`/region/seoul/` overflow 0px · console 0 · pageerror 0 · HTTP ≥400 0.
- **스크린샷(라이브 360px, 2x)**: `/workspace/downloads/parkgolf_region_20270101/region-index-m360.png` · `region-seoul-m360.png`.

## AI 문구 정리 — theme 카피 자연화 (PG-AI-COPYFIX-20270101, 2027-01-01)

`ai_copyfix.json` 의 `page_fixes.theme`("무료 구장 기준/월요일 운영 기준 분류 기록 삭제, 주의 문구 3~4회 반복을 1회로")와 `template_fixes`(편집자 시점 삭제·상단 확인일 1회·`확인된 구장` 정리)를 테마 4페이지(`/theme/free/` 15·`/theme/non-resident/` 12·`/theme/online-reservation/` 34·`/theme/open-monday/` 7)에만 반영했다. **`dist/theme/` 하위 4개 HTML만** 바뀌고 홈·지역·구장 상세·가이드·정책·`404.html`·데이터·URL·`sitemap.xml`(93 URL)·`robots.txt`·인증파일·`CNAME`·에셋은 그대로다. 바뀐 파일: `templates/pages/theme.html`, `scripts/build.py`(테마 렌더·`theme_notes_html`·`THEMES.intro`), `scripts/qa_copyfix_p058.py`(테마 assertion 갱신), `dist/theme/**` 4개.

| 위치 | 전 | 후 |
| --- | --- | --- |
| 리드 (4p) | `이용료가 무료라고 공식 안내에 확인된 파크골프장을 모았습니다. …방문 전 각 구장 페이지와 공식 출처를 확인하세요.` 등 | **`이용료가 무료인 파크골프장 15곳입니다. 예약 방법, 관외 이용 여부, 홀 수, 주소를 구장마다 정리했습니다.`** / `거주 지역과 상관없이 이용할 수 있는 파크골프장 12곳입니다. 구장마다 온라인 예약이나 신분증 확인 같은 조건이 다릅니다.` / `온라인 예약이나 온라인 사전예약(추첨 포함)으로 접수하는 파크골프장 34곳입니다. 회원가입, 관내 주민 한정, 시간대별 인원 제한 같은 조건이 구장마다 다릅니다.` / `월요일에 문을 여는 파크골프장 7곳입니다. 정기 휴장일이 화요일·수요일이거나 따로 정한 휴장일이 없는 곳입니다. 월요일이 공휴일이면 다음 날 쉬는 구장(서울 월드컵공원 등)이 있고, 겨울이나 잔디 생육기간에는 운영시간이 줄거나 쉴 수 있습니다.` (실제 카드 수 15/12/34/7) |
| 상단 칩 (4p) | `총 15곳` / `최종 확인일: 2026-12-31` | 칩 **`2026년 12월 31일 확인`** 하나 (지역 페이지와 동일) |
| 분류 안내 상자 (4p) | `무료 구장 기준`·`관외 이용 기준`·`온라인 예약 기준`·`월요일 운영 기준` 상자와 `포함했습니다`·`이 목록에서 뺐습니다`·`분류해`·`단정하지 않고` 문구 | **삭제** — 남긴 것은 꼭 필요한 사실뿐: `/theme/free/` `무료 시범 운영` 상자(`당정근린공원 파크골프장(하남)은 2027년 2월 28일까지 무료 시범 운영합니다. 정식 운영은 2027년 5월 1일 예정입니다.`), `/theme/open-monday/` `방문 전 전화 확인` 상자(아라동 — 현황표엔 정기 휴장일 없음·다른 공지엔 화요일 휴장·`064-746-1774`)와 `월요일 일부만 쉬는 곳` 상자(심학산·성남시, `이 두 곳은 매주 월요일이 아니라 일부 구장이나 일부 주에만 쉽습니다.`). `/theme/non-resident/`·`/theme/online-reservation/` 는 안내 상자 0 |
| 목록 소제목 (4p) | `<h2>무료로 확인된 구장 15곳</h2>` 등 `…확인된 구장 N곳` | **삭제** — 카드 목록이 바로 이어지고 섹션은 `aria-label="{테마명} 목록"` (지역 상세와 동일) |
| 반복 주의 문구 | 페이지마다 `확인하세요`·`문의해 주세요`·`방문 전 … 확인하세요` 3~4회 + `이 목록은 2026-12-31 기준 … 공식 안내로 확인된 내용만 담았습니다 …` 안내문 | 안내문 삭제, 주의 문구는 출처 슬롯의 한 줄(`요금과 예약 방법은 바뀔 수 있습니다. 가기 전에 구장 안내를 확인해 주세요.`) **1회**만 — `/theme/open-monday/` 아라동 전화 확인 1건은 예외로 유지 |
| 출처 행 (4p) | `각 구장 페이지의 공식 출처 링크 참조 (15곳)` / `2026-12-31 (공식 출처 확인)` | `각 구장 페이지의 공식 출처 링크` / `2026-12-31` (지역 페이지와 동일) |
| 메타 설명 (4p) | `{intro 앞 60자}… 공식 출처로 확인된 {제목} {N}곳을 정리했습니다.` | 새 리드 문장 그대로 |

- 숫자·구장 정보·공식 출처·카드·필터·홈·`/region/` 타일은 손대지 않았다. 무료 15곳(당정근린공원 포함)·월요일 7곳(아라동 카드 제외 유지, 심학산·성남시 일부 휴관 안내) 그대로.
- `scripts/qa_copyfix_p058.py` 의 테마 assertion 을 새 카피에 맞춰 갱신했다(검사 취지 동일): `총 N곳` 배지 → 리드의 실제 개수(`…파크골프장 N곳입니다`) + 칩 `2026년 12월 31일 확인`, 옛 소제목 `월요일 정상 운영으로 확인된 구장 7곳` → `정상 운영으로 확인된 구장` 0, `미확인 8곳` 주석 → 일부 휴관 2곳 안내(심학산·성남시). 테마 4페이지 옛 분류 메모 0·리드 개수·칩·주의 문구 1회 검사 추가.
- **로컬 QA**: `qa_copyfix_p0.py` **FAILURES 0**(한 줄 안내 86/86p · `미확인` 0 · 금지어/토큰 0) · `qa_copyfix_p058.py` **FAILURES 0**(무료 15·월요일 7·필터 50/15/7 · 테마 4p 옛 분류 메모 0·리드 개수·칩·주의 1회) · `qa_h4.py` **93페이지 × 3뷰포트 = 279/279 PASS**(overflow 0px · body 17px · touch 44px · console 0). 빌드 `git diff --stat`: `dist/theme/` 4개 HTML만 변경.
- **배포·라이브 검증**(`scripts/verify_live_theme_20270101.py` → `qa/live_verify_theme_20270101.json`): `main` `32fc80f` · `gh-pages` `8183f42`(dist 동기화, 부모 `a19ab47`) · GitHub Pages build `status: built`(commit `8183f42`, 2026-12-31T21:11:15Z). `sitemap.xml` 93 URL 전수(`?cb=`) HTTP **200 93/93** · `index,follow` **93/93** · 금지어 0 · `미확인` 0 · `확인 필요` 39건 전부 `전화 확인 필요` · 기술 토큰 0 · 테마 4페이지 라이브 sha256 = 로컬 dist · **비theme 89페이지 라이브 sha256 = 직전 배포(`a19ab47`)와 동일(무변경)**. 테마 4페이지 전부 새 리드(15/12/34/7)·칩 `2026년 12월 31일 확인`·카드 15/12/34/7·옛 문구 0·출처 행 2줄·주의 문구 1회·`확인하세요` 0. `/theme/free/` 당정 카드+무료 시범 운영 상자, `/theme/open-monday/` 아라동 카드 0·방문 전 전화 확인 상자(064-746-1774)·월요일 일부만 쉬는 곳 상자(심학산·성남시) 확인. `robots.txt`·`sitemap.xml`·`google86024c57f47f9ef7.html`·`CNAME`·`.nojekyll` 해시 직전 배포와 동일. 라이브 Playwright 360×780(2x): 테마 4페이지 overflow 0px · console 0 · pageerror 0 · HTTP ≥400 0.
- **스크린샷(라이브 360px, 2x)**: `/workspace/downloads/parkgolf_theme_20270101/theme-free-m360.png` · `theme-monday-m360.png`.

## AI 문구 정리 — course_detail 구장 상세 카피 자연화 (PG-AI-COPYFIX-20270101, 2027-01-01)

`ai_copyfix.json` 의 `page_fixes.course_detail` 4건과 `template_fixes`(4칸 요약→`예약·요금 한눈에`, 라벨 `예약`/`타지역 주민`/`이용료`/`홀 수`, 상단 확인일 1회, `공식 출처 확인 구장` 정리)를 구장 상세 50페이지에만 반영했다. **`dist/course/` 하위 50개 HTML만** 바뀌고 홈·지역·테마·가이드·정책·`404.html`·데이터(`data/`)·URL·`sitemap.xml`(93 URL)·`robots.txt`·인증파일·`CNAME`·에셋은 그대로다. 바뀐 파일: `templates/pages/course.html`, `templates/partials/summary_card.html`, `templates/partials/course_info.html`, `scripts/build.py`(구장 상세 렌더), `scripts/qa_copyfix_p0.py`(구장 상세 회귀 검사 추가), `dist/course/**` 50개.

| 위치 | 전 | 후 |
| --- | --- | --- |
| 상단(히어로) | eyebrow `서울특별시 · 공식 출처 확인 구장` + 칩 `최종 확인일: 2026-12-31` | eyebrow `지역별 구장 · 서울` + 칩 **`2026년 12월 31일 확인`** 하나(운영기관 칩은 유지). 주소 없는 4곳(창원 대산면·심학산·목천지구·송백지구) 리드 `정기 휴장일 · …`/`… 공식 출처 확인 구장` → `경기도에 있는 심학산 파크골프장입니다.` 식 |
| 4칸 요약 | 제목 `4칸 요약` · 배지 `공식 출처 확인 · 2026-12-31` · 라벨 `예약 가능 여부`/`관외 이용 가능`/`이용료·무료 여부`/`홀 수·규모` · 발치 `최종 확인일 2026-12-31 · 공식 출처: … · 출처 정보 보기` | 제목 **`예약·요금 한눈에`** · 라벨 **`예약`/`타지역 주민`/`이용료`/`홀 수`** · 발치는 `공식 출처 보기` 링크만. 값 라벨을 되풀이하던 상세(`온라인 예약제`·`온라인·현장 혼합 운영`·`현장 선착순 입장`·`전화 예약`·`총 36홀`·`무료`·`무료 개방`) 삭제, `관외(타지역)`→`타지역 주민`, `혼합(…)` 괄호 풀기, `— 조건은 공식 안내 확인`→`· 조건은 공식 안내에서 확인해 주세요` |
| 모르는 값 | `운영기관에 전화로 문의해 주세요`(3칸 동일) | 값 `전화 확인 필요`는 유지, 상세를 칸별로 **`요금은 전화로 확인해 주세요`** · `예약 방법은 전화로 확인해 주세요` · `타지역 주민 이용 가능 여부는 전화로 확인해 주세요` · `홀 수는 전화로 확인해 주세요` |
| 구장 기본 정보 | 제목 옆 `최종 확인일: 2026-12-31` · 행 `휴장일 · 월요일` + `월요일 휴장` 배지 | 날짜 삭제, 행 이름 **`쉬는 날`** — `매주 월요일`이 이미 적힌 줄에서는 `월요일 휴장` 배지를 빼고, 월요일 여는 7곳만 `월요일 운영` 배지. 공문서투 휴장일(`공식 자료에 정기 휴장일 미명시`·`…명시되지 않음`·`미확인` 등 8종)을 `정기 휴장일 정보가 공식 자료에 없으니 방문 전 전화로 확인해 주세요` 식으로 자연화 |
| 대표전화 | `02-304-3212` + `서부공원여가센터`+`02-300-5576`(태그만 있어 글자로 붙음) | 번호마다 **`· 서부공원여가센터 02-300-5576`** 구분자·줄바꿈(전화 상세 보유 구장 전수에 `· ` 적용, 붙음 0) |
| 하단 본문(3중 반복) | `정기 휴장일`/`운영시간` · `예약·관외 이용` · `이용요금` 문단·할인 불릿 · `시설·규모(홀 수 — 총 N홀)` · `방문 전 확인` 상투 문장이 4칸 요약·기본 정보와 같은 내용을 다시 출력 | 4칸 요약·기본 정보·출처 슬롯 한 줄에 이미 보이는 줄을 걷어 냄 — 46곳은 본문 섹션 0. **구장별 고유 정보만 남긴 4곳**: 당정근린공원(`이용요일·운영시간·휴장일` 5줄 전부 — 화·목·토·부별 시간·휴장 / `이용요금` 정식 운영 2027-05-01 안내), 충청북도 도립(`예약 방법`·요금표·`시설·규모` 3줄·`운영수칙` 3줄), 양평(`예약 방법`·요금표·구장별 홀 3줄·`방문 전 확인` 네이버 밴드 안내), 동락(`예약 방법` 5규칙·요금표·영수증 혜택·`취소`·`코스`). `이용요금·예약 기준은 … 정리했습니다`·`요금표는 … 기준입니다` 상투 문단 삭제, 동락 영수증 문단 `적혀 있습니다`→사람 말로 |
| 메타 | title `… 4칸 요약` · description `… 공식 출처 확인 정보. …휴장일과 예약·관외 이용…` | title `{구장} — 예약·요금·홀 수 한눈에` · description `…주소·대표전화·운영시간·주차·쉬는 날과 예약·타지역 주민 이용·이용료·홀 수를 정리했습니다.` |
| 출처 행 | `최종 확인일 2026-12-31 (공식 출처 확인)` | `최종 확인일 2026-12-31`(수정일 있는 양평은 `· 공식 페이지 최신 수정일 2026-06-17` 유지) |

- 숫자·구장 정보·공식 출처 URL·전화번호 값·안내띠(21곳)·할인 배지(7곳)·관련 가이드 링크·pager·출처 슬롯 한 줄 안내는 그대로다. 링크 집합은 50페이지 전부 이전 배포와 동일.
- 당정근린공원 `화·목·토`·부별 운영시간·`매주 월요일 정기 휴장`·`3월~4월 잔디 생육기간 휴장`·주차(`미사 경정공원 P4주차장`)·`2027년 2월 28일까지 무료 시범 운영`·`정식 운영은 2027년 5월 1일 예정`, 아라동 `064-746-1774`·`3월~4월 휴장`·전화 확인 안내 모두 보존.
- `scripts/qa_copyfix_p0.py` 에 구장 상세 회귀 검사(`course` 줄)를 추가했다: 옛 라벨·문구 0, `총 N홀` 0, 요약 제목 50/50, 라벨 순서 `예약/타지역 주민/이용료/홀 수`, 칩 `2026년 12월 31일 확인`, 대표전화 붙음 0, 요금 미확인 7곳 `요금은 전화로 확인해 주세요` 7/7. 기존 P0-1~4·P0-5~8 assertion 은 문구가 그대로라 수정 없이 통과(중복 섹션 삭제에 걸리는 항목 없음).
- **로컬 QA**: `qa_copyfix_p0.py` **FAILURES 0**(한 줄 안내 86/86p · `미확인` 0 · 금지어/토큰 0 · course 옛문구 0·전화붙음 0·요금전화안내 7/7) · `qa_copyfix_p058.py` **FAILURES 0**(무료 15·월요일 7·필터 50/15/7 · 당정 새 요금 문구) · `qa_h4.py` **93페이지 × 3뷰포트 = 279/279 PASS**(overflow 0px · body 17px · touch 44px · console 0). 빌드 `git diff --stat`: `dist/course/` 50개 HTML만 변경.
- **배포·라이브 검증**(`scripts/verify_live_course_20270101.py` → `qa/live_verify_course_20270101.json`): `main` `fcd42d4`(+ 보완 `dd279d8`) · `gh-pages` `e04b08f`→`38460a2`(dist 동기화). `sitemap.xml` 93 URL 전수(`?cb=`) HTTP **200 93/93** · `index,follow` **93/93** · 금지어 0 · `미확인` 0 · `확인 필요` 39건 전부 `전화 확인 필요` · 기술 토큰 0 · 구장 상세 50페이지 라이브 sha256 = 로컬 dist · **비course 43페이지 라이브 sha256 = 직전 배포(`8183f42`)와 동일(무변경)**. 50페이지 전수: 칩 `2026년 12월 31일 확인` 1개·옛 문구 0(`4칸 요약`·`예약 가능 여부`·`관외 이용 가능`·`이용료·무료 여부`·`홀 수·규모`·`휴장일 · 월요일`·`최종 확인일:`·`총 N홀`·`관외(타지역)`·`명시되지 않음` 등)·라벨 4칸·`쉬는 날` 행·주의 문구 1회·대표전화 붙음 0·본문 섹션은 당정·충북·양평·동락 4곳만. 스폿 7곳(당정·아라동·월드컵·충북·양평·동락·불로) 보존 확인, 안내띠 21/21. `robots.txt`·`sitemap.xml`·`google86024c57f47f9ef7.html`·`CNAME`·`.nojekyll` 해시 직전 배포와 동일. 라이브 Playwright 360×780(2x): 월드컵·당정 overflow 0px · console 0 · pageerror 0 · HTTP ≥400 0 · 월드컵 전화줄 `02-304-3212 / · 서부공원여가센터 02-300-5576`.
- **스크린샷(라이브 360px, 2x)**: `/workspace/downloads/parkgolf_course_20270101/course-worldcup-m360.png` · `course-dangjeong-m360.png`.

## AI 문구 정리 — 정책 4페이지 카피 미세 다듬기 (PG-AI-COPYFIX-20270101, 2027-01-01)

`ai_copyfix.json` 의 `page_fixes.about`·`contact`·`privacy`·`terms` 4건만 정책 4페이지에 반영했다. **`dist/about.html`·`dist/contact.html`·`dist/privacy.html`·`dist/terms.html` 4개만** 바뀌고 홈·지역·테마·가이드·구장 상세·`404.html`·데이터·URL·`sitemap.xml`(93 URL)·`robots.txt`·인증파일·`CNAME`·에셋·푸터·헤더는 그대로다. 바뀐 파일: `templates/pages/{about,contact,privacy,terms}.html`, `scripts/build.py`(about 메타 설명 1줄), `dist/{about,contact,privacy,terms}.html`.

| 페이지 | 전 | 후 |
| --- | --- | --- |
| about 제목 | 함께 더 정확하게 만들기 | **잘못된 정보가 있으면 알려 주세요** |
| about 본문 | 문의 페이지의 이메일로 알려 주세요. 공식 안내를 확인한 뒤 반영하겠습니다. | **문의하기** 페이지에 안내된 이메일로 알려 주세요. 운영기관 안내를 확인한 뒤 바로 고치겠습니다. |
| about 마무리 | 파크골프를 처음 시작하는 분도 편하게 찾을 수 있는 안내를 **목표로 합니다**. | 처음 파크골프를 시작하는 분도 편하게 찾아볼 수 있도록 계속 다듬어 가겠습니다. |
| about 메타 설명 | …어떤 기준으로 확인해 안내하는지, 하지 않는 일과 함께 만드는 방법을 소개합니다. | …어떤 기준으로 정리하는지, 하지 않는 일과 정보 수정 방법을 소개합니다. |
| contact 리드 | 확인한 뒤 필요한 내용을 반영하겠습니다. | **확인하고 고치겠습니다.** |
| contact 보내실 내용 | 관외 이용 여부 / 운영기관 안내 주소 | **타지역 주민 이용 여부** / 운영기관 안내 페이지 주소 |
| contact 답변 안내 | 보내 주신 내용은 순서대로 확인합니다. 운영기관의 공식 안내를 다시 확인해야 하는 경우 답변이 늦어질 수 있습니다. | 보내 주신 내용은 받은 순서대로 확인하고 답장드립니다. 운영기관 안내를 다시 확인해야 하는 내용은 답장이 조금 늦어질 수 있습니다. |
| contact 개인정보 안내 | 문의 답변에 필요한 범위에서만 이메일 주소와 보내 주신 내용을 확인합니다. / 마무리 공식 안내를 확인한 뒤 수정하겠습니다. | 보내 주신 이메일 주소와 내용은 답장을 드리는 데에만 사용합니다. / 마무리 운영기관 안내를 확인한 뒤 고치겠습니다. |
| privacy 1 | **현재 단계에서는** 회원가입… 없습니다. 다만 문의 안내 페이지의 이메일로… **회신 목적**으로만 사용… / 개인을 식별하는 정보 | **현재 파크골프링크에는** 회원가입… 없습니다. 다만 **문의하기** 페이지에 안내된 이메일로… **답장을 드리는 데에만** 사용… / 개인을 알아볼 수 있는 정보 |
| privacy 2 | 뒤로가기 동선과 스크롤 위치 복원을 위해 현재 탭의 브라우저 임시 저장소에 방문한 경로와 스크롤 위치를 임시로 저장합니다. 이 정보는 서버로 전송되지 않으며, 탭을 닫으면 사라집니다. | **뒤로 가기를 눌렀을 때 보던 자리로 돌아갈 수 있도록**, 지금 열려 있는 탭 안에 방문한 페이지와 스크롤 위치를 잠시 저장합니다. 이 정보는 서버로 보내지 않으며, 탭을 닫으면 사라집니다. |
| privacy 3 | 개인정보를 수집하는 기능이 추가될 때 / 향후 … 수집 항목·목적·보유 기간을 이 방침에 먼저 적고 시행 전에 공개합니다. | **개인정보를 받는 기능이 새로 생기면** / 문의 양식처럼 … 모으는 항목과 이유, 보관 기간을 이 방침에 먼저 적고 시행 전에 공개하겠습니다. |
| privacy 4·마무리 | 문의 안내 페이지를 참고해 주세요. / 이 방침은 2026-12-31 공개 운영 기준으로 작성했으며, 시행일은 2026-12-31입니다. | 문의하기 페이지에 안내된 이메일로 보내 주세요. / **마지막 날짜 중복 문장 삭제**(시행일은 상단 칩 `시행일 2026-12-31` 유지) |
| terms 상단 칩 | `시행일 2026-12-31` + `공개 운영` | `시행일 2026-12-31` 하나 (**`공개 운영` 삭제**) |
| terms 제1조 | 위치 지역 | **위치와 지역** |
| terms 제2조 | 확인되지 않은 내용은 추측해 적지 않으며, 화면에도 표시하지 않습니다. | 확인되지 않은 내용은 추측해서 적지 않습니다. |
| terms 제3조 | 운영자는 운영기관의 공식 안내를 다시 확인한 뒤 수정 여부를 결정합니다. | 운영기관의 공식 안내를 다시 확인한 뒤, **사실과 다르면 바로 고치겠습니다.** |
| terms 제4조 | 사이트는 … 운영기관의 사정 변경이나 확인일 이후 달라진 내용에 대해 책임을 지지 않습니다. | **파크골프링크는** … 운영기관의 사정이 바뀌거나 확인한 날짜 이후 달라진 내용에 대해서는 책임을 지지 않습니다. |
| terms 제5조 | 사이트에서 연결되는 운영기관 안내 페이지는 각 기관이 운영합니다. | 파크골프링크에서 연결하는 운영기관 안내 페이지는 각 기관이 직접 운영합니다. |
| terms 제6조 | 이 기준을 변경할 때는 변경 내용과 시행일을 이 페이지에 고지합니다. | 이 기준이 바뀌면 바뀐 내용과 시행일을 이 페이지에 적습니다. |
| terms 마무리 | 시행일: 2026-12-31 · 공개 운영 기준 | 시행일: 2026-12-31 (공개 운영 삭제) |

- **유지 확인**: 문의 카드(큰 글자 `gentlemcw@gmail.com` + 50px `이메일 보내기` mailto 버튼 + `[파크골프링크 문의]` 제목 안내) 첫 화면 노출, `mailto:gentlemcw@gmail.com` 링크, 면책(`책임을 지지 않습니다`·`운영기관 안내가 우선합니다`), 예약·결제 대행 안 함, 개인정보 제3자 미제공·광고/쿠키 미사용, 시행일 `2026-12-31`, 푸터 `문의하기`·독립 운영·저작권 문구 그대로.
- 헤더 `공식 출처 확인` 배지와 푸터 `공식 출처로 확인된 구장 정보` 문구는 93페이지 공용 partial 이라 손대지 않았다(정책 4p 본문에는 해당 표현 없음).
- **로컬 QA**: `scripts/qa_policy.py` **FAILURES 0**(3p × 3뷰포트 9/9, overflow 0px · body 17px · touch 44px · 360 첫 화면 이메일·50px 버튼 노출 · 금지어/토큰 0) · `qa_copyfix_p0.py` **FAILURES 0** · `qa_copyfix_p058.py` **FAILURES 0** · `qa_h4.py` **93페이지 × 3뷰포트 = 279/279 PASS**. 빌드 `git diff --stat`: `dist/{about,contact,privacy,terms}.html` 4개만 변경.
- **배포·라이브 검증**(`scripts/verify_live_policy_20270101.py` → `qa/live_verify_policy_20270101.json`): `main` `7ec2081` · `gh-pages` `3f6d24d`(dist 동기화, 부모 `38460a2`) · GitHub Pages build `status: built`(commit `3f6d24d`, 2026-12-31T22:10:42Z). `sitemap.xml` 93 URL 전수(`?cb=`) HTTP **200 93/93** · `index,follow` **93/93** · 금지어 0 · `미확인` 0 · `검증 완료` 0 · `확인 필요` 39건 전부 `전화 확인 필요` · 기술 토큰 0 · 정책 4p 라이브 sha256 = 로컬 dist · **비정책 89p 라이브 sha256 = 직전 배포(`38460a2`)와 동일(무변경)**. 정책 4p 옛 문구 0·새 문구 존재·법적 필수 문구/시행일/면책/독립 운영 유지·contact `mailto:gentlemcw@gmail.com` 3곳 + `이메일 보내기` 버튼 보존. `robots.txt`·`sitemap.xml`·`google86024c57f47f9ef7.html`·`CNAME`·`.nojekyll` 해시 직전 배포와 동일. 라이브 Playwright 360×780(2x): about·contact overflow 0px · console 0 · pageerror 0 · HTTP ≥400 0 · contact 이메일(y 467~511)·버튼(y 523~573, 높이 50px) 첫 화면 노출.
- **스크린샷(라이브 360px, 2x)**: `/workspace/downloads/parkgolf_policy_20270101/policy-about-m360.png` · `policy-contact-m360.png`.

## AI 문구 정리 — 목록 카드 라벨·링크 문구 정리 (PG-AI-COPYFIX-20270101, 2027-01-01)

홈·지역·테마에 나오는 **구장 목록 카드**(공통 빌더 `course_cards_html`·`mini_summary_html`·`fee_card_line`, `templates/pages/home.html` 의 4칸 범례)만 다듬어 구장 상세(`course_detail`)의 `예약·요금 한눈에` 4칸과 라벨을 맞췄다. **카드 값·구장 정보는 한 글자도 바꾸지 않았다.**

| 위치 | 전 | 후 |
| --- | --- | --- |
| 미니칸 라벨 ① | 예약 가능 여부 | **예약** |
| 미니칸 라벨 ② | 관외 이용 가능 | **타지역 주민** |
| 미니칸 라벨 ③ | 이용료·무료 여부 | **이용료** |
| 미니칸 라벨 ④ | 홀 수·규모 | **홀 수** |
| 카드 하단 링크 문구 | 4칸 요약과 출처 보기 → | **자세히 보기 →** |
| 카드 위 메타 줄 | 확인일 2026-12-31 · 요금 {요금} | **2026년 12월 31일 확인** · 요금 {요금} (요금 모르는 7곳은 `2026년 12월 31일 확인`만) |
| 홈 4칸 범례 라벨 | 예약 가능 여부 / 관외 이용 가능 / 이용료·무료 여부 / 홀 수·규모 | **예약 / 타지역 주민 / 이용료 / 홀 수** (카드와 어긋나지 않게 라벨 글자만) |

- **바뀐 HTML 23개** = `index.html` + `/region/index.html` + `region/*/index.html` 17 + `theme/*/index.html` 4 (카드 218장 = 홈 50 · `/region/` 50 · 지역 상세 50 · 테마 68). 지시서는 `/region/index.html` 을 카드 없는 비대상으로 적었으나 실제로는 공통 빌더로 구장 50곳 카드를 렌더하는 핵심 목록 페이지라, 공통 빌더 수정으로 **함께 새 라벨**로 맞췄다(그래서 비대상은 93-23 = **70페이지**).
- **무변경**: `course/` 50p · `guide/` 15p+목록 · 정책 4p · `404.html` · `/region/index.html` 을 뺀 나머지 70페이지 바이트 동일(diff 0). `assets/`(CSS·JS) · `data/` · URL·슬러그·`sitemap.xml`(93) · `robots.txt` · 인증 파일(`google86024c57f47f9ef7.html`) · 푸터(`문의하기`) · OG · `CNAME` · `.nojekyll` 무변경.
- **데이터 대조**: 카드 218장의 `href` · `data-*` 속성 · 구장명 · 지역 · 주소 · 안내띠 · 미니칸 값·색 · 요금 문구가 직전 커밋(`3cb8179`)과 **불일치 0건**. 미니칸 라벨은 4개 모두 옛→새 1:1 대응, 링크 문구·메타 날짜 표기만 변경.
- 옛 라벨(`예약 가능 여부`·`관외 이용 가능`·`이용료·무료 여부`·`홀 수·규모`·`4칸 요약과 출처 보기`)은 **카드 안 0건**. 페이지에 남은 `관외 이용 가능`은 홈·`/region/` 테마 타일 제목과 `/theme/non-resident/` h1(`관외 이용 가능 파크골프장` — 테마 이름, 범위 밖), `확인일 2026-12-31`은 지역 상세 출처 칸의 `최종 확인일 2026-12-31`(범위 밖) 뿐이다.
- **로컬 QA**: `scripts/qa_copyfix_p0.py` **FAILURES 0** · `scripts/qa_copyfix_p058.py` **FAILURES 0** · `scripts/qa_h4.py` **93페이지 × 3뷰포트 = 279/279 PASS**(overflow 0px · body 17px · touch 44px · 미확인 0 · 금지어 0 · 기술 토큰 0). `scripts/qa_pre_adsense.py` 는 카드 메타 정규식을 새 표기(`/^2026년 12월 31일 확인 · 요금 /`)로만 갱신했다(이 스크립트의 다른 검사는 구장 상세 정리 이전 기준이라 전체 PASS 판정에는 쓰지 않음).
- **배포·라이브 검증**(`scripts/verify_live_cards_20270101.py` → `qa/live_verify_cards_20270101.json`): `main` `d211930` · `gh-pages` `dd52365`(dist 동기화, 부모 `3f6d24d`) · GitHub Pages build `status: built`(commit `dd52365`, 2026-12-31T22:37:44Z). `sitemap.xml` 93 URL 전수(`?cb=`) HTTP **200 93/93** · `index,follow` **93/93** · 금지어 0 · `미확인` 0 · `검증 완료` 0 · `확인 필요` 39건 전부 `전화 확인 필요` · 기술 토큰 0 · 카드 23p 라이브 sha256 = 로컬 dist · **비대상 70p 라이브 sha256 = 직전 배포(`3f6d24d`)와 동일(무변경)**. 카드 218장 전수: 미니칸 라벨은 새 4종(`예약`·`타지역 주민`·`이용료`·`홀 수`)만·옛 라벨 4종 0, `자세히 보기 →` 218/218·옛 CTA 0, 메타 `2026년 12월 31일 확인` 218/218(그중 ` · 요금 ` 193장, 요금 미상 구장 7곳의 카드 25장은 날짜만)·`확인일 2026-12-31` 0, 카드 데이터(href·data-*·구장명·지역·주소·안내띠·미니칸 값·요금 문구) 직전 배포와 불일치 **0**. 홈 4칸 범례 = `예약`·`타지역 주민`·`이용료`·`홀 수`. `robots.txt`·`sitemap.xml`·`google86024c57f47f9ef7.html`·`CNAME`·`.nojekyll` 해시 직전 배포와 동일. 라이브 Playwright 360×780(2x): 홈·`/theme/free/` overflow 0px · console 0 · pageerror 0 · HTTP ≥400 0 · 카드 라벨·CTA 새 문구 렌더 확인.
- **스크린샷(라이브 360px, 2x)**: `/workspace/downloads/parkgolf_cards_20270101/cards-home-m360.png` · `cards-theme-free-m360.png`.

## Phase 2로 넘어가기 전 체크리스트

- [x] GitHub Pages 연결: `whiskyworld-kr/parkgolflink.kr` (public, 저장소 이름에 점 포함) · `gh-pages` 브랜치 루트 · CNAME `parkgolflink.kr`
- [x] `scripts/build.py` 의 `SITE_ORIGIN` 을 실제 도메인(`https://parkgolflink.kr`)으로 교체
- [x] DNS 연결 확인: A `185.199.108~111.153` · `www` CNAME `whiskyworld-kr.github.io` · HTTPS 인증서 승인(Let's Encrypt, `parkgolflink.kr`+`www`)
- [ ] GitHub Pages 설정에서 **Enforce HTTPS** 켜기 (통합 토큰은 Pages 설정 변경 403 → 저장소 Settings → Pages에서 1회 클릭; 현재 `https_enforced=false`)
- [x] **공개 색인 전환(2026-12-31)**: 모든 HTML `noindex,nofollow` → `index,follow`, `robots.txt` `Disallow: /` → `Allow: /` + `Sitemap` 등재 (H4 후 89/89)
- [ ] `verified17.json` 레코드의 주소·전화·운영시간 등 추가 항목을 공식 출처에서 확인해 보강
- [x] 미확인 지역(경기·대구·울산·전북·제주 등) 구장 레코드 승격 — PG-H4 후보 50건 병합으로 17개 시·도 모두 VERIFIED 구장 확보
- [x] 문의 접수 창구 개설: `contact.html` 문의 이메일(gentlemcw@gmail.com)·유형·처리 기준 시간 보강, `privacy.html` 이메일 문의 처리 문구 반영, 푸터 문의 이메일·독립 운영 표기 추가
