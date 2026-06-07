# TRACE — DESIGN HANDOFF (구현 이관 지침)

> 근거: `DESIGN_BRIEF.md`(요구) + `DESIGN_QA.md`(7항목 통과 + 로컬 렌더 실측) + 산출물 코드(`Claude_Design/*.jsx`, `styles/*.css`) + 기존 구현(`src/traceapp/reporting/templates/app.html`).
> 목적: Claude Design 시안을 **빌드 없는 Jinja + 순수 HTML/JS**(프로젝트 실제 스택)로 이식할 때의 결정·경계·확인 사항 고정.
> ⚠️ 이 문서는 지침만 담습니다. **프로젝트 코드는 아직 수정하지 않았습니다.**

---

## 1. 반영할 화면

| 화면 | 시안 소스 | 기존 대응 | 이관 방식 |
|------|-----------|-----------|-----------|
| 입력 | `input.jsx` (`InputScreen`) | `app.html` 입력 폼 | 레이아웃·문구·필드 구성 이식, 기존 vanilla JS 자동완성 로직 유지 |
| 처리 중 | `misc.jsx` (`LoadingScreen`) | `app.html` `.loading` 스피너(단순) | **4-에이전트 진행 표시로 업그레이드** |
| 결과 | `result.jsx` (`ResultScreen`) | `app.html` `#result` | 요약 히어로/배지/근거 3종/뉴스/개선 메모 구조 이식 |
| 오류 | `misc.jsx` (`ErrorScreen`) | `app.html` `.err` (인라인 텍스트만) | **전용 오류 화면 + "가능한 부분만 결과 보기"로 업그레이드** |
| 빈 상태 | `misc.jsx` (`EmptyDashboard`) | `audit_report.html.j2` 대시보드 | 누적 리포트 빈 상태 메시지로 이식 |

> 입력/결과는 단일 페이지(`/`) 내 상태 전환 유지. 빈 상태는 `/reports/dashboard`.

## 2. 반영할 컴포넌트

`components.jsx`에서 추출 → CSS 클래스/Jinja 매크로로 재작성:

- **Button** — primary(near-black) / secondary(흰 배경+hairline) / disabled, 높이 52/44/36
- **Badge** — tone: high/mid/low(위험), up/down(수익), demo, gray
- **Card** — 흰 배경 + 1px hairline + radius
- **Field** — label(필수/선택 표식) + control + hint
- **SideToggle** — 매수(빨강)/매도(파랑) 세그먼트
- **Icon 세트** — Lucide stroke 1.75 인라인 SVG(search/shield/scale/globe/gavel/up/down/spark/refresh/chart/doc/alert/check/inbox/ext/cal/info)
- **Logo** — 종목 첫 글자 + 색상 원형(이미지 없을 때 폴백) → 기존 `.avatar.noimg` 패턴과 결합

## 3. 유지할 색상 / 타이포 / 간격 기준

**색상** — 기존 `app.html` 토큰을 *기준 진실(source of truth)* 로 삼되, 시안의 near-monochrome 위계를 입힌다.
- 한국 관례 수익/손실: **프로젝트 값 유지** → `--up:#F04452` / `--down:#3182F6` (시안의 `#e5384f`/`#1d6ee5`는 채택하지 않음 — §7 충돌 참조)
- 텍스트 위계: `--t1 #191F28 / --t2 #4E5968 / --t3 #8B95A1` 유지
- 위험 등급: high=빨강 / mid=앰버 / low=그린 (양쪽 일치, 기존 `.HIGH_RISK/.MODERATE/.LOGICAL` 유지)
- CTA 색상은 **결정 필요**(§7-1): 토스 블루 `#3182F6`(기존) vs near-black `#111`(시안)

**타이포** — Pretendard 단일 패밀리 유지. 기존 import(`variable/pretendardvariable.min.css`) 한 곳만 사용. 시안의 Cal Sans/Inter/JetBrains는 **버린다**(한글 미지원).
- 스케일: 결과 수익률 히어로 40px(기존)~46px(시안) 중 **40px 유지**, 제목 18~26px, 본문 15/16px, 캡션 13px.

**간격/모서리** — 시안의 4px 베이스 리듬은 채택. 단 **radius는 기존값 유지**: 카드 24px, 입력 14px, pill 999px. (시안의 8/12px로 낮추면 토스톤이 옅어짐 — §7-3)

## 4. 우선 반영할 디자인 요소 3개

1. **결과 요약 히어로** — 실시간 수익률(크게·한국 색상) + 편향 유형/점수/위험 3-셀 배지 + 한 줄 종합 판정. 발표 임팩트 핵심.
2. **4-에이전트 로딩 진행 표시** — 단순 스피너 → 편향감지·악마의변호인·시장맥락·종합판정 단계별(대기→분석 중→완료). "AI가 일한다"를 시각화.
3. **graceful 오류 화면** — "분석을 완료하지 못했습니다" + "가능한 부분만 결과 보기". CLAUDE.md 하드 제약 8번을 UI로 구현 + 500 스택 노출 차단.

## 5. 버릴 요소

- **React / ReactDOM / Babel standalone CDN** — 프로젝트는 서버 렌더 Jinja + vanilla JS. 구조·문구·CSS만 추출.
- **데모 흐름 전환 바(`.demo-bar`, app.jsx의 SCREENS 스위처)** — 시연용 크롬. 운영 빌드에서 제거.
- **디바이스 셸(`.app-shell` 28px 라운드 + 폰 목업, `--app-w:430px`)** — 실제 앱은 반응형 단일 컬럼(기존 `.wrap` max-width 480px) 유지.
- **시안의 가상 종목 디렉터리(`DEMO_TICKERS`: 가온전자 등)** — 운영은 `clients/ticker_directory.py` 실제 디렉터리 사용.
- **Cal Sans / Inter / JetBrains Mono 폰트 스택** — Pretendard로 단일화.

## 6. Claude Design에 다시 요청할 요소

- **부분 성공(partial) 결과 화면** — 현재 result 내 조건부 배너만 있고 독립 정지 화면이 없음 → 캡처/명세 요청.
- **PDF 저장 직후 흐름** — "PDF 저장" 버튼 누른 뒤 상태(다운로드 완료/토스트)가 시안에 없음.
- **누적 리포트 *데이터 있는* 상태** — 빈 상태만 있고, 여러 매매가 쌓인 대시보드(편향 패턴·누적 수익률 표/차트) 시안 없음.
- **결과 화면 매도(sell) 케이스** — 손실=파랑 표시 정지 화면(현재 데모는 매수=수익만).

## 7. 프로젝트 기존 CSS와 충돌할 수 있는 요소

| # | 충돌 | 기존 (`app.html`) | 시안 (`styles/`) | 권고 |
|---|------|-------------------|------------------|------|
| 1 | **CTA 색상 철학** | 토스 블루 `#3182F6` | near-black `#111` | ✅ **확정: 토스 블루 `#3182F6` 유지** (사용자 결정). 시안 near-black 미채택 |
| 2 | **수익/손실 hex** | `--up #F04452` / `--down #3182F6` | `--trace-up #e5384f` / `--trace-down #1d6ee5` | 한 세트로 통일 → **기존 유지**(손실 파랑이 CTA 블루와 같아 구분 필요시 손실은 `--down` 별도 톤 확인) |
| 3 | **radius 스케일** | 카드 24 / 입력 14 | 카드 12 / 입력·버튼 8 | 섞으면 톤 붕괴 → **기존 큰 라운드 유지** |
| 4 | **canvas 배경** | `--bg #F2F4F6` | `#eceef1` | 하나로 통일(기존 유지) |
| 5 | **Pretendard import 중복** | `variable/...min.css` | `static/pretendard.css` | import **한 줄만** 남김 |
| 6 | **CSS 리셋 차이** | `*{box-sizing;margin:0;padding:0}` | `*{box-sizing}`만 | 기존 리셋 유지 |
| 7 | **토큰 네임스페이스** | `--t1/--up/--blue` | `--cal-*/--trace-*` | 두 세트 동시 로드 금지. **기존 토큰계로 단일화**, 시안 값은 매핑만 |
| 8 | **애니메이션 키프레임 `rise`** | `app.html`에 이미 `rise` 정의 | theme.css에도 `rise`/`fade-in` | 중복 정의 → 하나로 |

## 8. 실제 구현 전 확인할 데이터 / API 상태

- **종목 자동완성**: `GET /tickers?q=`가 `ticker_directory` 기반으로 이름·코드 반환하는지(전체 enumerate 금지 — 하드 제약 4). 로고 이미지 소스/폴백 유무 확인.
- **실시간 수익률**: `POST /audit/{id}` 응답에 현재가·수익률(`returnPct`)이 **end=오늘** 기준으로 들어오는지(하드 제약 5). 결과 히어로가 이 값에 바인딩.
- **감정 태그 7종**: 시안의 `EMOTIONS`(확신/불안/조급함(FOMO)/기대/후회/공포/욕심)가 백엔드 스키마(`schemas.py`)의 감정 enum과 **정확히 일치**하는지.
- **에이전트 코멘트 3종 + 종합 판정**: `/audit` 응답 구조(bias/devil/market/synthesizer 텍스트, 점수, 위험 등급)와 결과 화면 필드 매핑.
- **뉴스**: NAVER 헤드라인·링크·감성 라벨이 응답에 포함되는지. 시장 에이전트엔 **감성 라벨/점수만** 전달(하드 제약 6) — UI 표시용 헤드라인은 별도 필드.
- **graceful degradation**: 시세/뉴스 일부 실패 시 부분 결과 + partial 플래그가 응답에 오는지(하드 제약 8). 오류 화면 분기 근거.
- **PDF**: `GET /reports/pdf`가 `greenlet==3.1.1` 핀 환경에서 동작하는지(하드 제약 3). "PDF 저장" 버튼 연결 대상.
- **익명/실명 경계**: 영속화는 `redact_result`(익명), `/audit` 응답은 실명+시세+뉴스(하드 제약 7). 화면은 응답(실명) 사용.

## 9. Claude Code에게 전달할 최종 요청문

> `src/traceapp/reporting/templates/app.html`(입력+결과 단일 페이지)과 누적 리포트 템플릿을, `Claude_Design/` 시안의 **레이아웃·컴포넌트·문구**에 맞춰 업그레이드해줘. 단, 다음 경계를 지켜:
>
> 1. **스택 유지**: 빌드 없는 Jinja + 순수 HTML/JS. React/Babel/디바이스 셸/데모 전환 바는 가져오지 말 것.
> 2. **이식 대상**: ① 결과 요약 히어로(수익률+편향 3셀 배지+한 줄 판정) ② 4-에이전트 로딩 진행 표시 ③ graceful 오류 화면("가능한 부분만 결과 보기") — 이 3개를 우선.
> 3. **컴포넌트**: Button/Badge/Card/Field/SideToggle/Icon(인라인 SVG)/Logo를 CSS 클래스 또는 Jinja 매크로로 재작성.
> 4. **디자인 토큰**: 기존 `app.html` 토큰계(`--t1/--up/--down/--blue`, 카드 24px·입력 14px radius, Pretendard)를 **기준으로 유지**. 시안의 near-monochrome 위계는 입히되 수익=빨강/손실=파랑 hex와 라운드값은 기존 유지. Pretendard import는 한 줄만.
> 5. **CTA 색상**: 토스 블루(`#3182F6`) 유지(시안의 near-black은 채택하지 않음).
> 6. **데이터 바인딩**: 종목 자동완성은 `/tickers`(ticker_directory), 수익률은 `/audit` 현재가(end=오늘), 감정 7종은 `schemas.py` enum과 일치, 부분 실패 시 partial 분기. 500 스택 트레이스 노출 금지.
> 7. **더미 금지**: 실명·실제 금액·API 키를 화면/코드에 넣지 말 것. 시안의 가상 종목 대신 실제 디렉터리 사용.
> 8. **검증**: 작업 후 `PYTHONIOENCODING=utf-8 python -m pytest -q`와 `ruff check src/traceapp/` 통과 확인. UI는 `scripts/`의 라이브 하네스로 렌더 재확인.
>
> 행동(엔드포인트 응답 구조 등)을 바꾸는 변경이면 테스트부터 갱신하고, 멀티파일 작업이면 `docs/superpowers/SUBAGENTS.md`의 `toss-frontend-designer`/`executor`에 위임해줘.
