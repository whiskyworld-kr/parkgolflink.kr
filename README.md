# 파크골프링크 (약칭 파골링) — Phase 1 로컬 골격

전국 17개 시·도의 파크골프장 정보를 지역별로 찾아보고, **예약 가능 여부 · 관외 이용 가능 · 이용료·무료 여부 · 홀 수·규모**를 4칸 요약 카드로 먼저 보여 주는 정적 사이트의 Phase 1 골격입니다. 사이트 이름은 **파크골프링크**(약칭 **파골링**)입니다.

- 작업 ID: `PG-PHASE1-SKELETON-HARU-20261231`
- 데이터 기준일: `2026-12-31`
- 상태: **로컬 전용**. 공개 배포·GitHub push·색인 요청(IndexNow/GSC) 없음.

## ⚠️ Phase 1 가드레일

1. 이 저장소는 **완전히 독립된 폴더**(`/workspace/parkgolf-db/`)이며 다른 사이트 저장소·배포 폴더를 건드리지 않는다. (원격 없음, push 없음)
2. 모든 HTML 에 `<meta name="robots" content="noindex,nofollow">`, `dist/robots.txt` 는 `Disallow: /`. 검색엔진에 노출될 수 있는 요소가 없다.
3. **구장 정보는 공식 출처로 확인된 `status: "VERIFIED"` 레코드만 게시**한다. `NEED_REVIEW` / `UNVERIFIED` 레코드는 어떤 필드도 출력물(`dist/`, `sitemap.xml`)에 남지 않으며, 빌드가 누수 검사를 한다.
4. 확인되지 않은 전화번호·요금·예약 정책을 지어내지 않는다. 확인 못 한 칸은 `미확인`으로 표시한다.
5. 금지어: 1음절 `ㅅ+ㅏ+ㄴ`(U+C2FC). UI 문구·데이터·주석·산출물 어디에도 쓰지 않는다. 빌드가 프로젝트 전체를 검사한다.

## 디렉터리 구조

```
parkgolf-db/
├─ data/                     # 단일 진실 원천(Single Source of Truth)
│  ├─ regions.json           # 17개 시·도
│  ├─ guides.json            # 이용 가이드 15편 (Phase 1 초안 · DRAFT)
│  └─ courses.json           # 구장 레코드 (VERIFIED 3건 + NEED_REVIEW 4건)
├─ templates/
│  ├─ base.html              # 공통 셸 (noindex, tokens.css, style.css, nav.js)
│  ├─ partials/              # header · back_button · footer · summary_card · source_slot · source_row
│  └─ pages/                 # home, about, contact, privacy, terms, region_index, region,
│                            # guide_index, guide, course
├─ assets/
│  ├─ tokens.css             # 디자인 토큰 (화이트·헤어라인 색계, 글자·간격·44px 터치 기준)
│  ├─ style.css              # 공통 스타일 (화이트 캔버스, 2×2 4칸 요약 타일, 반응형 표)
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
| 가이드 `guide15` | 15 + 목록 | `/guide/` · `/guide/{slug}/` — what-is-parkgolf, beginner-checklist, club-buying-guide, ball-glove-shoes, basic-rules, score-calculation, reservation-methods, free-courses, non-resident-access, club-membership, tournaments, winter-closure, screen-parkgolf, etiquette, faq |
| 구장 `course` | VERIFIED만 | `/course/{region}/{slug}/` |

빌드 산출물: HTML 42개 = 정책 5 + 지역 목록 1 + 지역 17 + 가이드 목록 1 + 가이드 15 + 구장 3. `sitemap.xml` URL 42개(동일 목록).

## 구장 데이터와 VERIFIED 규칙

`data/courses.json` 의 각 레코드는 `status` 를 가진다.

| status | 의미 | 출력 |
| --- | --- | --- |
| `VERIFIED` | 공식 출처를 직접 열람해 항목을 대조한 구장 | `dist/course/...` + `sitemap.xml` |
| `NEED_REVIEW` | 검토 대기 / 자리표시자 | **출력 안 함** (어떤 필드도 남지 않음) |
| `UNVERIFIED` | 미확인 | **출력 안 함** |

빌드 시 검사하는 것:

- `VERIFIED` 레코드 필수값: `name`, `address`, `operator`, `verified_at(YYYY-MM-DD)`, `summary` 4칸(reservation / nonresident / fee / size 각각 label·detail), `official_sources`(이름 + http URL), `sections`(id·heading).
- 4칸 라벨 허용값
  - 예약 가능 여부: `예약 필수` / `현장 선착순` / `미확인`
  - 관외 이용 가능: `가능` / `제한·불가` / `미확인`
  - 이용료·무료 여부: `무료` / `유료` / `미확인`
  - 홀 수·규모: 값 문자열(예: `81홀`) 또는 `미확인`
- 지역 코드는 `region17` 17개와 순서까지 일치해야 하고, 가이드 slug 는 `guide15` 와 순서까지 일치해야 한다.
- 비공개 레코드의 이름·id·slug·주소·note 문자열이 `dist/` 어디에도 없어야 한다(누수 0건이면 통과).
- 모든 HTML 에 `noindex,nofollow` 메타가 있어야 한다.
- 프로젝트 전체에 금지어 0건이어야 한다.

### 현재 VERIFIED 구장 (2026-12-31 직접 열람 확인)

| 구장 | 지역 | 4칸 요약 | 공식 출처 |
| --- | --- | --- | --- |
| 양평파크골프장 | 경기도 | 예약 필수(관외 사전예약 추첨·군민 현장 매표) · 관외 가능 · 유료(관내 평일 2,000원~, 관외 평일 8,000원~) · 81홀(36+27+18) | https://www.yp21.go.kr/www/contents.do?key=3879 (페이지 최종 수정일 2026-06-17) |
| 동락파크골프장 | 경상북도(구미) | 예약 필수(관외 사전예약·구미시민 현장 입장) · 관외 가능 · 무료(평일·주말·공휴일 0원) · 36홀(A~D 각 9홀) | https://www.gumi.go.kr/reservation/www/viewTnAlsfcU.do?alsfcKey=2023&guid=37ad8bb2-48f4-47cf-8b28-3d0714275794&key=62&rcpp=12&sc1=GOLF · https://www.gumi.go.kr/life/contents.do?mid=0306000000 |
| 충청북도 도립파크골프장 | 충청북도 | 예약 필수(온라인 사전예약·현장 카드결제) · 관외 가능(관외 10,000원) · 유료(도민 6,000원·관외 10,000원) · 45홀(A~E) | https://www.chungbuk.go.kr/www/contents.do?key=5357 |

### 제외된 레코드 (NEED_REVIEW, 4건)

`seoul/placeholder-a`, `incheon/placeholder-b`, `busan/placeholder-c`, `jeju/placeholder-d` — 실제 구장이 아닌 **배제 검증용 자리표시자**다. 빌드가 이 문자열들의 누수를 0건으로 확인한다.

### 가이드 15편 상태

15편 모두 `DRAFT` (공식 출처 링크 연결 전 초안)이며, 각 페이지의 출처 슬롯은 다음과 같다.

- 공식 출처: `확인 후 연결 예정 — Phase 1 초안`
- 최종 확인일: `미확인 (초안 작성일 2026-12-31)`
- 편집 기준: `공식 출처로 확인된 내용만 반영 · 확인되지 않은 수치는 '미확인'으로 표시 · 방문 전 운영기관 안내 우선`
- 문서 상태: `초안(DRAFT) · 공식 출처 확인 전`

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
- **Phase 1 안내**: 홈의 큰 노란 콜아웃을 없애고 '정보 기준' 섹션 아래 조용한 한 줄 캡션 알약(`.phase-note`)으로 이동.

## 뒤로가기 도우미 (`assets/nav.js`)

- `history.scrollRestoration = 'manual'` 로 브라우저 스크롤 복원을 끄고 직접 복원한다.
- `sessionStorage` 키 `pg_back_stack_v1` 에 방문 경로·스크롤 위치를 스택(최대 40개)으로 쌓는다.
- `[data-back]` 버튼을 누르면 현재 페이지를 스택에서 빼고, 이전 항목이 있으면 그리로 이동하며 `pg_back_restore_v1` 로 스크롤 위치를 넘겨 복원한다.
- 스택이 비어 있으면 버튼의 `data-parent`(부모 경로, 최종 `/`)로 이동한다.

## QA 결과 (2026-12-31, 로컬 127.0.0.1)

- 대상: `sitemap.xml` 의 전체 42개 경로 × 3 뷰포트(360×780, 390×844, 1280×800) = **126건 검사, 실패 0건**
- 가로 넘침 최대: **0px** (세 뷰포트 모두)
- 본문 글자 최소: **17px**
- 인터랙티브 터치 대상 최소 높이/너비: **44px / 44px**
- console error **0**, pageerror **0**, HTTP ≥ 400 **0**, requestfailed **0**
- 스플래시 요소 **0**, 전체 화면 오버레이 **0**, h1 미표시 **0**
- 금지어 **0건**, noindex 위반 **0**, 뒤로가기 버튼 개수 위반 **0**, `scrollRestoration != manual` **0**
- 뒤로가기 스택 체인: `/course/gyeonggi/yangpyeong/ → /region/gyeonggi/ → /region/ → /` ✅
- 빈 스택 부모 폴백: `/region/seoul/` 에서 뒤로가기 → `/region/` ✅
- 스크롤 복원: 가이드 목록 스크롤 400px → 상세 → 뒤로가기 → 400px 복원 ✅

상세 수치: `qa/qa_report.json`, `qa/build_report.json`

### 스크린샷 (360×780, 2x)

- `/workspace/downloads/parkgolf_skeleton_20261231/local-m360-home-v2.png`
- `/workspace/downloads/parkgolf_skeleton_20261231/local-m360-region-seoul-v2.png`
- `/workspace/downloads/parkgolf_skeleton_20261231/local-m360-course-card-v2.png`

(v1 스크린샷 `local-m360-home.png` · `local-m360-region-seoul.png` · `local-m360-course-card.png` 도 같은 폴더에 이전 버전 기록으로 남아 있다.)

## Phase 2로 넘어가기 전 체크리스트

- [ ] `scripts/build.py` 의 `SITE_ORIGIN`(현재 `https://parkgolflink.example` 자리표시자)을 실제 도메인으로 교체
- [ ] `noindex,nofollow` 메타와 `robots.txt Disallow: /` 해제 여부 결정 (Phase 1 에서는 절대 해제하지 않음)
- [ ] 가이드 15편의 공식 출처 링크 연결 및 최종 확인일 채우기
- [ ] 지역별 구장 레코드를 공식 출처로 확인해 `status: "VERIFIED"` 로 승격
- [ ] 문의 접수 창구(이메일·양식) 개설 후 `contact.html`·`privacy.html` 갱신
- [ ] 공개 배포는 별도 승인 후 진행 (이 Phase 1 에서는 로컬 git 커밋까지만)
