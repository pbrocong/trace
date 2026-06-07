# TRACE — Day 8 발표 자료 근거 정리 (PPT_EVIDENCE.md)

> 이 파일은 코드·문서를 읽어 사실만 정리한 발표 자료 근거입니다.
> 수정·추가 없이 읽은 내용만 기재했습니다.

---

## 1. 프로젝트 한 줄 설명

> **투자 행동 편향 감사 웹앱** — 매매(종목·가격·수량·근거·감정)를 입력하면
> HyperCLOVA X 기반 4-에이전트가 실시간 시세·뉴스와 교차 검증해
> 편향 점수·종합 판정을 HTML/PDF 리포트로 돌려준다.

출처: `CLAUDE.md` 도입부

---

## 2. 대상 사용자와 문제

**대상 사용자**
- 개인 투자자(비전문가) — 매매 후 자신의 결정을 되돌아보고 싶은 일반인
- 금융 전문 용어보다 쉬운 말이 필요한 사용자

**해결하려는 문제**
- 매매 결정 당시 FOMO·과신·불안 등 심리 편향이 개입했는지 사후에 인식하기 어려움
- 개인이 편향을 객관적으로 진단할 도구가 없음
- 매매 근거 텍스트 + 감정 태그만 입력하면 AI가 자동으로 교차 검증

출처: `CLAUDE.md` UI/디자인 참고 표, `src/traceapp/schemas.py` emotion_tag 정의

---

## 3. 실제 동작하는 MVP 주요 기능 흐름

```
[브라우저 입력 UI]  GET /
        ↓ 종목 자동완성  GET /tickers?q=
        ↓ 매매 등록      POST /trades
        ↓ 편향 감사 실행  POST /audit/{trade_id}
              ├─ pykrx  → 실시간 시세·52주고저·수익률
              ├─ NAVER  → 종목 뉴스 수집 → 감성 분석
              ├─ CLOVA Agent1 편향감지  ┐
              ├─ CLOVA Agent2 악마의변호인 ├ asyncio.gather (병렬)
              ├─ CLOVA Agent3 시장맥락   ┘
              └─ CLOVA Agent4 종합판정(Synthesizer)
        ↓ bias_audits DB 저장(익명화)
        ↓ 응답: 편향점수·판정·시세·뉴스 표시

[누적 대시보드]     GET /reports/dashboard
        → 전체 감사 집계 + 편향 패턴 랭킹 바 차트

[PDF 다운로드]      GET /reports/pdf  (Playwright 렌더링)
```

**실제 엔드포인트 목록** (출처: `docs/superpowers/FUNCTION_TEST_PLAN.md`, `main.py`)

| ID | 기능 | 경로 |
|----|------|------|
| F1 | 입력 UI | `GET /` |
| F2 | 헬스체크 | `GET /health` |
| F3 | 매매 등록 | `POST /trades` |
| F4 | 매매 목록 | `GET /trades` |
| F5 | 편향 감사 | `POST /audit/{trade_id}` |
| F6 | 종목 자동완성 | `GET /tickers?q=` |
| F7 | 누적 대시보드 | `GET /reports/dashboard` |
| F8 | 리포트 초기화 | `POST /reports/reset` |
| F9 | PDF 다운로드 | `GET /reports/pdf` |
| F10 | 테스트 매뉴얼 | `GET /reports/test-manual` |

---

## 4. AI 기능의 입력과 출력

### 입력 (사용자 → 시스템)

| 필드 | 설명 | 예시 |
|------|------|------|
| `ticker` | 종목 코드 | 005930 |
| `trade_type` | 매수/매도 | BUY / SELL |
| `price` | 매매가(Decimal) | 75000 |
| `quantity` | 수량(int) | 10 |
| `traded_at` | 거래 일자 | 2026-06-01 |
| `reason_memo` | 매매 근거 텍스트(자유) | "실적 발표 전 선매수..." |
| `emotion_tag` | 감정 태그(4종) | NEUTRAL / FOMO / CONFIDENT / ANXIOUS |

### 시스템이 자동으로 추가하는 컨텍스트

- **시세** (pykrx KRX): 현재가, 진입가 대비 수익률(%), 52주 고저, 거래량
- **뉴스** (NAVER 검색 API → CLOVA 감성): 감성 라벨(POSITIVE/NEGATIVE/NEUTRAL), 점수, 헤드라인

### AI 처리 (CLOVA Studio HyperCLOVA X, `orchestrator.py:17`)

```
asyncio.gather(
  Agent1 BiasDetector   → bias_types, confidence
  Agent2 DevilsAdvocate → counter_arguments, weakness_score
  Agent3 MarketContextor→ market_alignment, context_summary
)
→ Agent4 Synthesizer   → 최종 판정
```

- 에이전트 3종은 **병렬** 실행 (지연 최소화)
- 하나 실패해도 나머지로 분석 계속 (graceful degradation)
- 프롬프트 파일: `prompts/bias_detector.txt`, `devils_advocate.txt`, `market_contextor.txt`, `synthesizer.txt`, `news_analyzer.txt`

### 출력 (사용자에게 표시)

| 필드 | 내용 |
|------|------|
| `bias_types` | 감지된 편향 유형 목록 |
| `bias_score` | 편향 점수 (0.0~1.0) |
| `final_verdict` | 종합 판정 텍스트 |
| `improvement_memo` | 개선 제안 |
| `conflict` | 에이전트 간 의견 충돌 여부 |
| `agent_verdicts` | Agent1·2·3 개별 결과 상세 |
| `market` | 실시간 시세 (현재가, 수익률) |
| `news` | 뉴스 감성 + 헤드라인(링크 포함) |

출처: `routers/audit.py`, `agents/orchestrator.py`

---

## 5. 사용한 Ncloud 서비스와 이유

### 5-0. 전체 서비스 현황표

| 서비스 | 용도 | 상태 | 선택 이유 |
|--------|------|------|-----------|
| **CLOVA Studio** (HyperCLOVA X) | 4-에이전트 추론 + 뉴스 감성 분석 | ✅ 구현·운영 중 | 한국어 금융 텍스트 이해 최적화, 동일 NCP 플랫폼 통합 |
| **NCP Server** (Ubuntu 22.04) | FastAPI 앱 호스팅 | ✅ 운영 중 | CLOVA와 동일 플랫폼 — 서버·DB·AI 통합 관리 |
| **Cloud DB for PostgreSQL** | trades·bias_audits 영속화 | ✅ 운영 중 | 관리형 서비스 — 백업·패치 자동화, ACG+SSL 보안 |
| **NAVER 검색 API** | 종목 뉴스 수집 | ✅ 구현·연동 | 한국 종목 뉴스 검색 특화, CLOVA와 체인 연결 |
| **Object Storage** | HTML/PDF 리포트 파일 보관 | ○ 연결 예정 | 정적 파일 보관 비용 효율, 버킷·키 준비 완료 |
| **2-Tier VPC** | 네트워크 격리 설계 | ◐ 설계 완료 | Public(앱/LB)/Private(DB) 분리로 공격 표면 최소화 |

---

### 5-1. CLOVA Studio (HyperCLOVA X)

**역할:** 편향 감사의 핵심 AI 엔진. 에이전트 4개 + 뉴스 감성 분석 총 5회 호출.

**연동 방식** (출처: `clients/clova.py`)

| 항목 | 내용 |
|------|------|
| 인증 방식 | `Authorization: Bearer {CLOVA_API_KEY}` (신형 nv- 키 방식) |
| 추가 헤더 | `X-NCP-CLOVASTUDIO-REQUEST-ID: {REQUEST_ID}` |
| 엔드포인트 | `{CLOVA_API_GATEWAY}/v1/chat-completions/{model}` |
| 요청 형식 | `messages: [{role: system, content: ...}, {role: user, content: ...}]` |
| 파라미터 | `maxTokens: 512`, `temperature: 0.3` |
| 타임아웃 | 30초 (`httpx.AsyncClient(timeout=30)`) |
| HTTP 클라이언트 | `httpx.AsyncClient` (비동기) |

**에이전트별 CLOVA 호출 구조**

```
orchestrator.audit() 호출 1회
  ├─ BiasDetector.run()      → CLOVA chat (prompts/bias_detector.txt)     → bias_types, confidence
  ├─ DevilsAdvocate.run()    → CLOVA chat (prompts/devils_advocate.txt)    → counter_arguments, weakness_score
  ├─ MarketContextor.run()   → CLOVA chat (prompts/market_contextor.txt)   → market_alignment, context_summary
  └─ (위 3개 asyncio.gather로 병렬)
  └─ Synthesizer.run()       → CLOVA chat (prompts/synthesizer.txt)        → 종합 판정 (순차, 마지막)

NewsAnalyzer.analyze() 호출 1회 (audit 시작 전 별도)
  └─ CLOVA chat (prompts/news_analyzer.txt) → 뉴스 요약 + 감성 단일 호출로 통합
```

**프롬프트 관리:** `src/traceapp/prompts/` 디렉터리에 `.txt` 파일로 분리 보관. 코드와 완전 분리.
- `bias_detector.txt` — 심리 편향 유형 감지 지침
- `devils_advocate.txt` — 반론·약점 탐색 지침
- `market_contextor.txt` — 시세·뉴스 맥락 해석 지침
- `synthesizer.txt` — 3개 에이전트 결과 종합 판정 지침
- `news_analyzer.txt` — 뉴스 요약 + 감성 라벨 산출 지침

**실패 대응:**
- CLOVA_API_KEY 미설정 → 분석 자체가 graceful 실패, 부분 결과 반환
- 에이전트 1~3 중 일부 실패 → `return_exceptions=True`로 폴백 dict 대체, Synthesizer는 계속 진행
- 수정 이력: `0319733` — 구형 Session 키에서 신형 `nv-` Bearer 키 인증 방식으로 전환

---

### 5-2. NCP Server (Ubuntu 22.04)

**역할:** FastAPI 앱 서버. 모든 HTTP 요청 처리, 에이전트 오케스트레이션 실행.

**서버 사양 및 구성**

| 항목 | 내용 |
|------|------|
| OS | Ubuntu 22.04 LTS |
| 서브넷 | Public Subnet (10.0.1.0/24), 공인 IP 할당 |
| Python | 3.11 (가상환경 `/opt/trace/.venv`) |
| 앱 경로 | `/opt/trace` |
| 리스닝 | `0.0.0.0:8000` |
| 프로세스 관리 | systemd (`/etc/systemd/system/trace.service`) |
| 재시작 정책 | 서버 재부팅 시 자동 실행 (`enable --now`) |
| PDF 렌더링 | Playwright + Chromium (`playwright install --with-deps chromium`) |
| 한글 인코딩 | `PYTHONIOENCODING=utf-8` — systemd 유닛 파일에 명시 |

**배포 방법 비교** (출처: `SERVER_RUNBOOK.md`)

| 구분 | 방법 A: Docker (권장) | 방법 B: systemd 베어메탈 (현재 적용) |
|------|-----------------------|--------------------------------------|
| 재현성 | 이미지 SHA로 완전 고정 | git checkout으로 버전 관리 |
| 비밀값 주입 | `--env-file .env` (이미지 미포함) | `.env` 파일 직접 (chmod 600) |
| 롤백 | 직전 SHA 이미지로 즉시 교체 | git checkout + pip install + restart |
| Chromium | `playwright install --with-deps` | 동일 |

**실제 배포 절차 (2026-06-07 완료)**

| 단계 | 내용 |
|------|------|
| 1 | Windows → Mac → 서버 zip 업로드 (코드 전송) |
| 2 | `/opt/trace/.venv` Python 3.11 가상환경 생성 |
| 3 | `pip install -e .` 전체 의존성 설치 |
| 4 | `playwright install --with-deps chromium` |
| 5 | `.env` 작성 (Cloud DB·CLOVA·NAVER·NCP 키, `chmod 600`) |
| 6 | `python -c "Base.metadata.create_all(engine)"` DB 테이블 생성 |
| 7 | `systemctl enable --now trace` 서비스 등록·기동 |
| 8 | `curl http://127.0.0.1:8000/health` → `{"status":"ok"}` 확인 |
| 9 | 브라우저 `http://<서버 공인 IP>:8000` 접속 확인 |

**Windows ↔ Linux 차이** (출처: `SERVER_RUNBOOK.md §9`)

| 항목 | Windows 로컬 | Linux 배포 |
|------|--------------|------------|
| 한글 인코딩 | `PYTHONIOENCODING=utf-8` 수동 필수 | 기본 UTF-8, 유닛에 명시해 일관성 유지 |
| greenlet | `==3.1.1` 핀 필수 (3.5.x DLL 실패) | pyproject 핀 그대로 (리눅스 호환) |
| Playwright | `playwright install chromium` | `--with-deps` 추가 (OS 라이브러리 포함) |
| DB | SQLite / 로컬 PostgreSQL | Cloud DB (PostgreSQL, SSL 강제) |
| 실행 모드 | `uvicorn --reload` | systemd / Docker, reload 미사용 |

---

### 5-3. Cloud DB for PostgreSQL

**역할:** 매매 기록(`trades`)과 편향 감사 결과(`bias_audits`) 영속화.

**구성 및 보안**

| 항목 | 내용 |
|------|------|
| 서브넷 | Public Subnet (10.0.1.0/24) — 현재 배포 선택 |
| DB명 | `trace_cloud` |
| DB 사용자 | `trace` |
| ACG 규칙 | 5432 인바운드를 **앱 서버 ACG/사설 IP만** 허용, `0.0.0.0/0` 금지 |
| SSL | `sslmode=require` 강제 |
| 연결 문자열 형식 | `postgresql://trace:<PW>@<HOST>:5432/trace_cloud?sslmode=require` |
| 비밀번호 보관 | 서버 `.env`(chmod 600)에만, 코드·문서·커밋 미포함 |

**테이블 구조**

| 테이블 | 주요 컬럼 | 비고 |
|--------|-----------|------|
| `trades` | ticker, trade_type, price, quantity, traded_at, reason_memo, emotion_tag | 평문 저장 (사용자 본인 데이터) |
| `bias_audits` | trade_id(FK), bias_types, bias_score, agent_verdicts, final_verdict, improvement_memo, conflict | **익명화 저장** — 종목명·티커를 `[종목]`으로 redact |

**익명화 처리 흐름** (출처: `anonymize.py`, `routers/audit.py`)
- 뉴스 경유로 실제 종목명이 에이전트 결과에 섞일 수 있음
- 영속화 직전 `redact_result(result, redact_terms)` 호출 → 종목명·티커를 `[종목]`으로 치환
- `bias_audits`는 클라우드에 익명 저장, 사용자 HTTP 응답은 실명 + 시세 + 뉴스 그대로 반환

**위험 및 보완** (출처: `FUNCTION_TEST_PLAN.md §F`)
- `trades` 테이블(ticker·price·reason_memo)은 **평문** — "익명 영속"은 `bias_audits`에만 해당
- `POST /reports/reset` 인증 없음 — 운영 공개 시 전체 삭제 위험, 추가 인증 필요

---

### 5-4. NAVER 검색 API

**역할:** 종목명으로 관련 뉴스를 수집해 CLOVA 감성 분석의 입력으로 전달.

**연동 방식** (출처: `clients/naver_news.py`)

| 항목 | 내용 |
|------|------|
| 엔드포인트 | `https://openapi.naver.com/v1/search/news.json` |
| 인증 헤더 | `X-Naver-Client-Id`, `X-Naver-Client-Secret` |
| 요청 파라미터 | `query=종목명`, `display=5`, `sort=sim` (유사도순) |
| 타임아웃 | 15초 (`httpx.AsyncClient(timeout=15)`) |

**뉴스 품질 처리 파이프라인**

```
NAVER API 응답
  → HTML 태그 제거 (<b> 등)
  → HTML 엔티티 디코딩 (&quot; &amp; 등)
  → 관련성 필터: query(종목명)가 제목 또는 본문에 실제 등장하는 기사만 유지
  → CLOVA NewsAnalyzer: 요약 + 감성 라벨(POSITIVE/NEGATIVE/NEUTRAL) 단일 호출
  → Agent3 MarketContextor에 감성 라벨·점수만 전달 (뉴스 본문 미전달)
```

**관련성 필터 도입 이유** (수정 커밋 `6271989`):
- 종목명으로 검색하면 타사 AI 기사·정치 기사 등 무관 기사가 섞여 판결문 오염 발생
- 검색어가 제목/본문에 실제 등장하는 기사만 유지해 오염 방지

**보안 처리:**
- 뉴스 감성 라벨·점수만 에이전트에 전달 (요약 본문 미전달) — 타사명·인물명 오염 차단
- 키 미설정 시 뉴스 단계 자동 생략(graceful), 시세만으로 감사 계속 진행

---

### 5-5. pykrx (KRX 실시간 시세)

**역할:** 한국거래소(KRX) 실시간 시세 데이터 수집. API 키 불필요.

**연동 방식** (출처: `clients/krx.py`)

| 항목 | 내용 |
|------|------|
| 라이브러리 | `pykrx` (공공 KRX 데이터, 키 불필요) |
| 사용 API | `get_market_ohlcv(start, end, ticker)` — 단일 종목 시계열 |
| Lookback | 400일 (52주 고저 산출에 충분) |
| `end` 기준 | **오늘(최신 거래일)** 고정 — 현재가·수익률 정확성 확보 |

**산출 지표**

| 지표 | 계산 방법 |
|------|-----------|
| `current_price` | 시계열 마지막 종가 |
| `high_52w` | 400일 내 최고가 |
| `low_52w` | 400일 내 최저가 |
| `volume_ratio` | 최근 거래량 / 평균 거래량 |
| `price_vs_52w_high` | 현재가 / 52주 최고가 |
| `return_pct` | `(현재가 - 진입가) / 진입가 × 100` |

**제약 및 우회** (출처: `CLAUDE.md` 하드 제약 §4, §5)
- `get_market_ticker_list`, `get_market_ohlcv(date, market=...)` — 이 환경에서 빈 응답. 전체 종목 enumerate 불가
- 종목명↔코드 변환: `clients/ticker_directory.py` 내장 디렉터리로 해결
- pykrx import 시 "KRX 로그인 실패" 배너 출력 → `redirect_stdout`으로 무시 (수정 `a9ac37c`)

---

### 5-6. Object Storage

**역할:** 생성된 HTML·PDF 리포트 파일 보관. (현재 연결 예정 단계)

| 항목 | 내용 |
|------|------|
| 버킷명 | `trace-reports` |
| 리전 엔드포인트 | `https://kr.object.ncloudstorage.com` |
| 환경변수 | `NCP_ACCESS_KEY`, `NCP_SECRET_KEY`, `NCP_BUCKET`, `NCP_ENDPOINT` |
| 현재 상태 | 버킷 생성·키 발급 완료, `config.py`에 자리 준비. 업로드 코드 연결 예정 |
| 연결 방법 | `clients/`에 S3 호환 어댑터 추가 후 `routers/reports.py`에 업로드 훅 연결 |

---

### 5-7. 2-Tier VPC 네트워크 구성

**설계 목표:** 앱 서버(Public)와 DB(Private 또는 ACG 격리)를 분리해 외부 공격 표면 최소화.

**현재 배포 구성** (실제 적용, 출처: `SERVER_RUNBOOK.md`)

```
인터넷
  │
  ▼
[Load Balancer]  Public Subnet 10.0.1.0/24  포트 80/443 → 8000
  │
  ▼
[NCP Server]     Public Subnet 10.0.1.0/24  포트 8000
  │  ACG: 5432 인바운드 앱 서버만 허용 (0.0.0.0/0 금지)
  ▼  SSL sslmode=require 강제
[Cloud DB]       Public Subnet 10.0.1.0/24  포트 5432

[Object Storage] NCP 관리형 (키 인증)
```

**VPC 설계 원칙** (출처: `deploy/ncp-setup.md`)

| 자원 | 서브넷 | Internet Gateway | 외부 접근 |
|------|--------|-----------------|-----------|
| Load Balancer | Public 10.0.1.0/24 | O | O (공인 IP) |
| NCP Server | Public 10.0.1.0/24 | O | LB 경유만 |
| Cloud DB | Public 10.0.1.0/24 | O | ACG로 앱 서버만 (5432) + SSL |
| Object Storage | NCP 관리형 | - | 키 인증 |

**향후 강화 계획:**
- DB를 Private Subnet 10.0.2.0/24로 이전 → Internet Gateway 미연결, 완전 격리
- 현재는 ACG 잠금 + SSL로 보완 중

---

### 5-8. 실제 Linux 배포 완료 현황 (2026-06-07)

Windows 로컬 개발 환경에서 NCP Ubuntu 서버로 직접 배포 완료. 현재 라이브 운영 중.

| 단계 | 내용 |
|------|------|
| 코드 전송 | Windows → Mac → 서버 zip 업로드 |
| Python 환경 | Python 3.11 + 가상환경 `/opt/trace/.venv` 설치 |
| 패키지 설치 | FastAPI, SQLAlchemy, Playwright 등 전체 의존성 |
| 환경변수 | 서버 `.env` 작성 (Cloud DB·CLOVA·NAVER·NCP 키) |
| DB 초기화 | Cloud PostgreSQL에 `trades`, `bias_audits` 테이블 생성 |
| 프로세스 관리 | systemd 서비스 등록 → 서버 재시작 시 자동 실행 |
| 헬스체크 확인 | `GET /health` → `{"status":"ok"}` 응답 확인 |
| 접속 URL | http://&lt;서버 공인 IP&gt;:8000 (브라우저에서 바로 접속 가능) |

---

## 6. 데모 화면 목록

| 화면 | URL | 파일 | 주요 내용 |
|------|-----|------|-----------|
| 입력 + 결과 | `GET /` | `templates/app.html` | 종목 자동완성 폼, 분석 결과 카드(수익률·편향·뉴스) |
| 누적 대시보드 | `GET /reports/dashboard` | `templates/audit_report.html.j2` | 전체 집계, 편향 패턴 랭킹 바 차트(내 편향 패턴) |
| PDF 다운로드 | `GET /reports/pdf` | (Playwright 렌더링) | 동일 대시보드를 PDF로 출력 |
| 테스트 매뉴얼 | `GET /reports/test-manual` | `templates/test_manual.html.j2` | QA 검증용 레퍼런스 화면 |
| API 문서 | `GET /docs` | FastAPI 자동 생성 | Swagger UI |
| 헬스체크 | `GET /health` | — | `{"status":"ok"}` |

**발표 권장 데모 순서** (출처: `FUNCTION_TEST_PLAN.md` §D)
1. `/` 진입 → "삼성" 입력 → 자동완성 선택
2. 가격·수량·감정·근거 입력 → 편향 분석하기
3. 결과: 수익률 hero + 편향 배지 + 시세 + 뉴스 + 3에이전트 코멘트
4. "전체 감사 리포트 보기" → 대시보드 집계 확인
5. (옵션) PDF 다운로드

---

## 7. 테스트 결과와 오류 수정 기록

### 현재 테스트 결과

```
60 passed in 1.15s   (PYTHONIOENCODING=utf-8 python -m pytest -q, 2026-06-07 실행)
```

**테스트 파일 16개** (출처: `tests/`)
```
conftest, test_agents, test_anonymize, test_clients, test_config,
test_models, test_orchestrator, test_schemas, test_seed_fixture,
test_trades_api, test_audit_api, test_ticker_directory,
test_news_analyzer, test_main, test_reporting, test_reports_api
```

**검증 방식 2층**
- 단위 테스트: pytest + respx (외부 HTTP 모킹)
- 라이브 하네스: `scripts/` 디렉터리 (실 API 데이터 품질 검증)

### 오류 수정 기록 (git log, 주요 fix 커밋)

| 커밋 | 수정 내용 |
|------|-----------|
| `0319733` | CLOVA 신형 nv- 키 Bearer 인증 방식으로 수정 |
| `a9ac37c` | pykrx KRX-login 배너 오류 무시 처리 |
| `6271989` | NAVER 뉴스 관련성 필터 + HTML 엔티티 디코딩 |
| `d33035c` | 영속화 시 기업명 익명화 적용 |
| `a270e42` | 누적 리포트 — 로고·이름·수익률·초기화·에이전트 코멘트 재설계 |
| `d45ca02` | 편향 패턴 카드 접근성 title, span fill, 테스트 강화 |

**최근 기능 추가 커밋 (feat)**
- `ecc2e94` — Linux 배포 아티팩트 및 SERVER_RUNBOOK 추가
- `a8b7f35` — '내 편향 패턴' 랭킹 바 카드 대시보드 렌더링
- `8064fe3` — 편향 유형 빈도 집계 기능
- `49c9b8b` — 토스 스타일 입력 UI + 종목 로고 재설계
- `c7a3cca` — 실시간 가격/손익, 뉴스 표시, 종목명 자동완성, 리치 리포트

---

## 8. README 또는 사용 방법 문서 상태

- **README.md 없음** — 별도 README 파일이 존재하지 않음
- **CLAUDE.md가 실질적 프로젝트 문서 역할** (코드베이스 루트)
  - 기술 스택 명세
  - 주요 명령어 (테스트·서버 실행)
  - 엔드포인트 목록
  - 반드시 지킬 규칙(하드 제약) 8항목
- **deploy/ncp-setup.md** — NCP 인프라 배포 절차 가이드
- **SERVER_RUNBOOK.md** — 서버 운영 런북 (배포 후 작성)
- **docs/superpowers/FUNCTION_TEST_PLAN.md** — 기능 검증 계획 전체 (실제 코드 기준)

**로컬 실행 명령** (출처: CLAUDE.md)
```bash
# 테스트
PYTHONIOENCODING=utf-8 python -m pytest -q

# 서버 실행 (SQLite, DB 없이)
DATABASE_URL="sqlite:///./local.db" PYTHONPATH=src PYTHONIOENCODING=utf-8 \
  python -m uvicorn traceapp.main:app --host 127.0.0.1 --port 8000
```

---

## 9. 발표에서 빼야 할 민감정보

> ⚠️ 아래 항목은 화면 공유·슬라이드·라이브 데모에서 노출되지 않도록 주의

### API 키 / 비밀값 (.env 키 이름 목록)

| 환경변수 | 설명 |
|----------|------|
| `CLOVA_API_KEY` | CLOVA Studio HyperCLOVA X 키 |
| `CLOVA_API_GATEWAY` | CLOVA API 게이트웨이 URL |
| `CLOVA_REQUEST_ID` | CLOVA 요청 ID |
| `NAVER_CLIENT_ID` | NAVER 검색 API 클라이언트 ID |
| `NAVER_CLIENT_SECRET` | NAVER 검색 API 시크릿 |
| `NCP_ACCESS_KEY` | NCP Object Storage 액세스 키 |
| `NCP_SECRET_KEY` | NCP Object Storage 시크릿 키 |
| `DATABASE_URL` | 로컬 DB 연결 문자열 (비밀번호 포함) |
| `CLOUD_DATABASE_URL` | 클라우드 DB 연결 문자열 (비밀번호 포함) |

### 인프라 주소 / 접속 정보

| 항목 | 설명 |
|------|------|
| 서버 공인 IP | 운영 서버 주소 (화면 공유 시 주소창 주의) |
| DB 사설 IP | Cloud PostgreSQL 내부 IP |
| DB 계정명 / 비밀번호 | .env에만 보관, 슬라이드 미포함 |
| SSH 키 경로 | 서버 접속 키 파일 경로 미노출 |

### 발표 중 `/docs` 엔드포인트 주의
- FastAPI 자동 생성 Swagger UI에서 `POST /reports/reset` 노출됨
- 인증 없이 전체 데이터 삭제 가능 — 라이브 데모 중 해당 탭 열지 않기

### 데모 데이터 주의
- 실제 개인 이름·종목·금액이 보이는 더미 데이터 사전 삭제 후 데모 진행
- DB 초기화 후 발표용 시나리오 데이터만 남기기
