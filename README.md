# 파크골프링크 (약칭 파골링) — H2 검증 빌드

전국 17개 시·도의 파크골프장 정보를 지역별로 찾아보고, **예약 가능 여부 · 관외 이용 가능 · 이용료·무료 여부 · 홀 수·규모**를 4칸 요약 카드로 먼저 보여 주는 정적 사이트입니다. 사이트 이름은 **파크골프링크**(약칭 **파골링**)입니다.

- 작업 ID: `PG-H2-VERIFIED17-GUIDE15-20261231`
- 기준 커밋: `4efcac8` (PG-REDESIGN-V2-PARKGOLFLINK-20261231) 위에 H2 빌드
- 데이터 기준일 / 최종 확인일: `2026-12-31`
- 상태: **GitHub Pages 공개 운영(색인 허용, 2026-12-31 전환)**. 공개 저장소 `whiskyworld-kr/parkgolflink.kr`(저장소 이름에 점 포함)의 `gh-pages` 브랜치로 배포하고 custom domain `parkgolflink.kr`(CNAME)을 연결했다. HTTPS 인증서 승인(Let's Encrypt, ~2027-03-31). 모든 HTML `<meta name="robots" content="index,follow">` 58/58 + `robots.txt` `Allow: /` · `Sitemap: https://parkgolflink.kr/sitemap.xml`. DNS: A 185.199.108~111.153 · `www` CNAME `whiskyworld-kr.github.io`.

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

## 디렉터리 구조

```
parkgolf-db/
├─ data/                     # 단일 진실 원천(Single Source of Truth)
│  ├─ regions.json           # 17개 시·도
│  ├─ guides.json            # 이용 가이드 15편 (VERIFIED · guide15.json 정규화)
│  └─ courses.json           # 구장 레코드 (VERIFIED 19건 + NEED_REVIEW 4건)
├─ templates/
│  ├─ base.html              # 공통 셸 (index,follow, tokens.css, style.css, nav.js)
│  ├─ partials/              # header · back_button · footer · summary_card · notice_banner · source_slot · source_row
│  └─ pages/                 # home, about, contact, privacy, terms, region_index, region,
│                            # guide_index, guide, course
├─ assets/
│  ├─ tokens.css             # 디자인 토큰 (화이트·헤어라인 색계, 글자·간격·44px 터치 기준)
│  ├─ style.css              # 공통 스타일 (화이트 캔버스, 2×2 4칸 요약 타일, 안내띠, 반응형 표)
│  ├─ nav.js                 # 전역 뒤로가기 도우미 (sessionStorage 스택 + 스크롤 복원)
│  └─ favicon.svg
├─ scripts/
│  ├─ build.py               # 정적 생성기 (VERIFIED만 컴파일 + 누수·금지어 검사)
│  └─ qa_playwright.py       # 로컬 서빙 + Playwright QA + 스크린샷 3장
├─ qa/
│  ├─ build_report.json      # 빌드 결과 리포트
│  ├─ qa_report.json         # Playwright QA 리포트 (뷰포트별 측정값)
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
```

> QA 스크립트는 이 환경의 chromium-headless-shell 이 필요로 하는 공유 라이브러리를 찾도록 `LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu` 를 실행 전에 스스로 설정한다.

## URL 구조 (영구 라우팅)

| 구분 | 수 | 경로 |
| --- | --- | --- |
| 정책 `policy5` | 5 | `/` · `/about.html` · `/contact.html` · `/privacy.html` · `/terms.html` |
| 지역 `region17` | 17 + 목록 | `/region/` · `/region/{code}/` (seoul, gyeonggi, incheon, gangwon, chungbuk, chungnam, daejeon, sejong, jeonbuk, jeonnam, gwangju, gyeongbuk, gyeongnam, daegu, busan, ulsan, jeju) |
| 가이드 `guide15` | 15 + 목록 | `/guide/` · `/guide/{slug}/` — what-is-parkgolf, beginner-essentials, how-to-choose-club, ball-glove-shoes, basic-rules, score-calculation, reservation-methods, find-free-courses, out-of-town-guide, join-club, tournament-guide, winter-closure, screen-parkgolf, etiquette-manner, faq |
| 구장 `course` | VERIFIED 19 | `/course/{region}/{slug}/` |

빌드 산출물: HTML **58개** = 정책 5 + 지역 목록 1 + 지역 17 + 가이드 목록 1 + 가이드 15 + 구장 19. `sitemap.xml` URL 58개(동일 목록).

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
  - 예약 가능 여부: `예약 필수` / `온라인 예약` / `온라인·현장 혼합` / `현장 선착순` / `미확인`
  - 관외 이용 가능: `가능` / `제한` / `제한·불가` / `미확인`
  - 이용료·무료 여부: `무료` / `유료` / `미확인`
  - 홀 수·규모: 값 문자열(예: `81홀`) 또는 `미확인`
- 가이드 레코드 필수값: `order`(1~15 연속), `slug`(`guide15` 순서와 일치), `title`, `summary`, `checked_date`, `official_sources`(label + http URL), 본문(섹션·표·FAQ 중 하나 이상), `related`.
- 비공개 레코드의 이름·id·slug·주소·note 문자열이 `dist/` 어디에도 없어야 한다(누수 0건이면 통과).
- 모든 HTML 에 `index,follow` 메타가 있어야 하고 `noindex` 메타는 0건이어야 한다.
- 프로젝트 전체에 금지어 0건이어야 한다.

### 현재 VERIFIED 구장 19곳 (최종 확인일 2026-12-31)

| 구장 | 지역 | 4칸 요약 | 공식 출처 |
| --- | --- | --- | --- |
| 월드컵공원 파크골프장 | 서울특별시 | 온라인 예약(온라인 예약제) · 가능 · 유료 · 36홀 | https://www.seoul.go.kr/news/news_report.do?nttNo=464470 |
| 잠실파크골프장 | 서울특별시 | 온라인 예약(온라인 예약제) · 가능 · 유료 · 9홀 | https://stadium.seoul.go.kr/lecture/now-3 |
| 송도파크골프장 | 인천광역시 | 온라인·현장 혼합 · 제한 · 유료 · 18홀 | https://www.insiseol.or.kr/main/bbs/bbsMsgDetail.do?msg_seq=1592&bcd=faq · **안내띠**: 1부 인천시민 100% 인터넷예약 운영 (개인회원 예약은 인천시민만 가능) |
| 대저생태공원 파크골프장 | 부산광역시 | 현장 선착순 · 제한 · 무료 · 90홀 | https://www.busan.go.kr/parkgolf/parkgolf03 |
| 화명생태공원 파크골프장 | 부산광역시 | 현장 선착순 · 제한 · 무료 · 45홀 | https://www.busan.go.kr/parkgolf/parkgolf02 |
| 삼락생태공원 파크골프장 | 부산광역시 | 현장 선착순 · 제한 · 무료 · 72홀 | https://www.busan.go.kr/parkgolf/parkgolf01 |
| 승촌파크골프장 | 광주광역시 | 온라인 예약 · 가능 · 유료 · 36홀 | https://www.namgu.gwangju.kr/sports/menu.es?mid=a10105000000 |
| 갑천 파크골프장 1구장 | 대전광역시 | 온라인·현장 혼합 · 제한 · 무료 · 18홀 | https://www.djsiseol.or.kr/res/www/245 |
| 갑천 파크골프장 2구장 | 대전광역시 | 온라인·현장 혼합 · 제한 · 무료 · 18홀 | https://www.djsiseol.or.kr/res/www/245 |
| 금강파크골프장 | 세종특별자치시 | 온라인·현장 혼합 · 제한 · 유료 · 36홀 | https://www.sejong.go.kr/bbs/R0071/view.do?nttId=B000000128580Bm3mQ3k |
| 서면 춘천파크골프장 | 강원특별자치도 | 온라인·현장 혼합(2027-01-05 이용분부터 관외 온라인예약 시행) · 가능 · 유료 · 18홀 | https://rev.cuc.or.kr/www/57 · **안내띠**: 2027년 1월 5일 이용분부터 관외 이용객 온라인예약제 시행(계정당 주 1회) |
| 충청북도 도립파크골프장 | 충청북도 | 예약 필수(온라인 사전예약 · 현장 카드결제) · 가능 · 유료 · 45홀 | https://www.chungbuk.go.kr/www/contents.do?key=5357 |
| 천안 유관순파크골프장 | 충청남도 | 온라인 예약 · 제한 · 유료 · 36홀 | https://parkgolf.cauc.or.kr/reservation/capg/parkGolf · **안내띠**: 정기 휴장일은 매주 화요일(월요일 휴장 구장과 혼동 주의) |
| 나주 남평 파크골프장 | 전라남도 | 온라인·현장 혼합(관내 현장접수·관외 온라인예약) · 제한 · 유료 · 36홀 | https://www.naju.go.kr/sports/facilities/nampyeong_golf · **안내띠**: 관외 온라인예약 7,000원 결제 시 나주사랑상품권 5,000원 환급 |
| 포항 곡강파크골프장 | 경상북도 | 온라인·현장 혼합 · 제한 · 유료 · 36홀 | https://www.phsisul.org/sisul_5/main.do |
| 경주파크골프장 1구장 | 경상북도 | 온라인·현장 혼합 · 제한 · 유료 · 18홀 | https://gjfmc.or.kr/gjsiseol/facility/facilityTab1.do?classId=HEALTH&itemId=T0000043&menuNo=141 |
| 창원 대산면 파크골프장 | 경상남도 | 온라인·현장 혼합 · 제한 · 유료 · 90홀 | https://www.cwsisul.or.kr/_daesanpark/_sub01/sub01_01.html · **안내띠**: 정기 휴장일은 매주 수요일(월요일 휴장 구장과 혼동 주의) |
| 양평파크골프장 | 경기도 | 예약 필수(관외 사전예약 추첨·군민 현장 매표) · 가능 · 유료 · 81홀 | https://www.yp21.go.kr/www/contents.do?key=3879 (페이지 최종 수정일 2026-06-17) |
| 동락파크골프장 | 경상북도(구미) | 예약 필수(관외 사전예약·구미시민 현장 입장) · 가능 · 무료 · 36홀 | https://www.gumi.go.kr/reservation/www/viewTnAlsfcU.do?alsfcKey=2023&guid=37ad8bb2-48f4-47cf-8b28-3d0714275794&key=62&rcpp=12&sc1=GOLF · https://www.gumi.go.kr/life/contents.do?mid=0306000000 |

- `verified17.json` 레코드는 `evidence_urls` 가 있으면 "추가 근거 자료"로 함께 표시한다.
- `senior_discount_badge` 가 `UNKNOWN`·`무료`인 경우 배지로 표시하지 않고, 요금 문구에 할인 표현이 있는 6곳만 4칸 요약 카드 헤더에 배지로 표시한다.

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
- `notice_banner` 가 `null` 인 구장은 아무것도 렌더링하지 않는다. 현재 5곳: 송도, 서면 춘천, 천안 유관순, 나주 남평, 창원 대산면.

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

## QA 결과 (2026-12-31, 로컬 127.0.0.1)

- 대상: `sitemap.xml` 의 전체 **58개** 경로 × 3 뷰포트(360×780, 390×844, 1280×800) = **174건 검사, 실패 0건**
- 가로 넘침 최대: **0px** (세 뷰포트 모두)
- 본문 글자 최소: **17px**
- 인터랙티브 터치 대상 최소 높이/너비: **44px / 44px**
- console error **0**, pageerror **0**, HTTP ≥ 400 **0**, requestfailed **0**
- 스플래시 요소 **0**, 전체 화면 오버레이 **0**, h1 미표시 **0**
- 금지어 **0건**, robots 메타(index,follow) 위반 **0**, 뒤로가기 버튼 개수 위반 **0**, `scrollRestoration != manual` **0**
- 안내띠 렌더링: **15건** = 5개 구장 페이지 × 3 뷰포트 (기대값 일치)
- 구장·가이드 상세 페이지 공식 출처 외부 링크(`target=_blank rel=noopener noreferrer`) 누락 **0** (3뷰포트 합계 159개 링크)
- 뒤로가기 스택 체인: `/course/gyeonggi/yangpyeong/ → /region/gyeonggi/ → /region/ → /` ✅
- 빈 스택 부모 폴백: `/region/seoul/` 에서 뒤로가기 → `/region/` ✅
- 스크롤 복원: 가이드 목록 스크롤 400px → 상세 → 뒤로가기 → 400px 복원 ✅

상세 수치: `qa/qa_report.json`, `qa/build_report.json`

### 스크린샷 (360×780, 2x)

- `/workspace/downloads/parkgolf_h2_20261231/h2-m360-home.png` — 홈
- `/workspace/downloads/parkgolf_h2_20261231/h2-m360-course-notice.png` — 인천 송도파크골프장 상세: 안내띠 + 4칸 요약 카드
- `/workspace/downloads/parkgolf_h2_20261231/h2-m360-guide-detail.png` — 가이드 3 `how-to-choose-club` 공식 출처 슬롯

## Phase 2로 넘어가기 전 체크리스트

- [x] GitHub Pages 연결: `whiskyworld-kr/parkgolflink.kr` (public, 저장소 이름에 점 포함) · `gh-pages` 브랜치 루트 · CNAME `parkgolflink.kr`
- [x] `scripts/build.py` 의 `SITE_ORIGIN` 을 실제 도메인(`https://parkgolflink.kr`)으로 교체
- [x] DNS 연결 확인: A `185.199.108~111.153` · `www` CNAME `whiskyworld-kr.github.io` · HTTPS 인증서 승인(Let's Encrypt, `parkgolflink.kr`+`www`)
- [ ] GitHub Pages 설정에서 **Enforce HTTPS** 켜기 (통합 토큰은 Pages 설정 변경 403 → 저장소 Settings → Pages에서 1회 클릭; 현재 `https_enforced=false`)
- [x] **공개 색인 전환(2026-12-31)**: 모든 HTML `noindex,nofollow` → `index,follow`(58/58), `robots.txt` `Disallow: /` → `Allow: /` + `Sitemap` 등재, 라이브 58/58 검증
- [ ] `verified17.json` 레코드의 주소·전화·운영시간 등 추가 항목을 공식 출처에서 확인해 보강
- [ ] 미확인 지역(경기·대구·울산·전북·제주 등) 구장 레코드 승격
- [ ] 문의 접수 창구(이메일·양식) 개설 후 `contact.html`·`privacy.html` 갱신
