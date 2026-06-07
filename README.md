# TRACE — 투자 행동 편향 감사 웹앱

> 매매 직후 AI가 내 심리 편향을 진단합니다.

개인 투자자가 매매(종목·가격·수량·근거·감정)를 입력하면
HyperCLOVA X 기반 4-에이전트가 실시간 시세·뉴스와 교차 검증해
편향 점수·종합 판정·개선 메모를 HTML/PDF 리포트로 돌려줍니다.

---

## 주요 기능

| 기능 | 설명 |
|------|------|
| 종목 자동완성 | 한글 종목명으로 코드 자동 해석 |
| 편향 감사 | FOMO·과신·불안 등 심리 편향 AI 진단 |
| 실시간 시세 | KRX 기준 현재가·수익률·52주 고저 |
| 뉴스 감성 분석 | NAVER 검색 API + CLOVA 감성 분류 |
| 누적 대시보드 | 전체 매매 집계 + 편향 패턴 랭킹 |
| PDF 리포트 | Playwright 기반 PDF 다운로드 |

---

## 아키텍처

```
브라우저 입력 UI
  └─ FastAPI (traceapp)
       └─ 익명화 (SHA-256)
            └─ AuditOrchestrator
                 ├─ Agent1 편향감지      ┐
                 ├─ Agent2 악마의변호인  ├─ asyncio.gather (병렬)
                 ├─ Agent3 시장맥락      ┘  ← pykrx 시세 + NAVER 뉴스
                 └─ Agent4 종합판정 (Synthesizer)
  └─ bias_audits 영속화 (익명) → HTML 대시보드 / Playwright PDF
```

---

## 기술 스택

- **백엔드:** Python 3.11 · FastAPI · SQLAlchemy 2.0 · Pydantic v2
- **AI:** HyperCLOVA X (CLOVA Studio)
- **데이터:** pykrx (KRX 시세) · NAVER 검색 API
- **렌더링:** Jinja2 · Playwright (PDF)
- **DB:** PostgreSQL (NCP Cloud DB) / SQLite (로컬)
- **배포:** NCP Server (Ubuntu 22.04) · systemd
- **프론트엔드:** 순수 HTML+JS · Pretendard · 토스 디자인 언어

---

## 시작하기

### 1. 의존성 설치

```bash
pip install -e ".[dev]"
playwright install chromium
```

### 2. 환경변수 설정

```bash
cp .env.example .env
# .env 파일에 아래 값을 채웁니다
```

| 변수 | 설명 |
|------|------|
| `DATABASE_URL` | PostgreSQL 또는 SQLite 연결 문자열 |
| `CLOVA_API_KEY` | CLOVA Studio API 키 |
| `CLOVA_API_GATEWAY` | CLOVA API 게이트웨이 URL |
| `CLOVA_REQUEST_ID` | CLOVA 요청 ID |
| `NAVER_CLIENT_ID` | NAVER 검색 API 클라이언트 ID |
| `NAVER_CLIENT_SECRET` | NAVER 검색 API 시크릿 |

> pykrx(KRX 시세)는 키 불필요. CLOVA·NAVER 미설정 시 해당 단계 자동 생략(graceful).

### 3. 로컬 서버 실행 (SQLite, DB 없이)

```bash
DATABASE_URL="sqlite:///./local.db" PYTHONPATH=src PYTHONIOENCODING=utf-8 \
  python -m uvicorn traceapp.main:app --host 127.0.0.1 --port 8000
```

### 4. 접속

| 경로 | 설명 |
|------|------|
| `http://localhost:8000/` | 매매 입력 UI |
| `http://localhost:8000/reports/dashboard` | 누적 리포트 대시보드 |
| `http://localhost:8000/reports/pdf` | PDF 다운로드 |
| `http://localhost:8000/docs` | Swagger API 문서 |
| `http://localhost:8000/health` | 헬스체크 |

---

## 테스트

```bash
# Windows
set PYTHONIOENCODING=utf-8 && python -m pytest -q

# Linux/Mac
PYTHONIOENCODING=utf-8 python -m pytest -q
```

60개 테스트 통과 (단위 테스트 · respx 모킹). 실 API 품질 검증은 `scripts/` 라이브 하네스 사용.

---

## 배포 (NCP)

NCP Server + Cloud DB 배포 절차는 [`deploy/ncp-setup.md`](deploy/ncp-setup.md) 참고.
서버 운영 런북은 [`SERVER_RUNBOOK.md`](SERVER_RUNBOOK.md) 참고.

---

## 디렉터리 구조

```
src/traceapp/
  main.py              # FastAPI 진입점
  agents/              # 4-에이전트 + 오케스트레이터
  clients/             # CLOVA · KRX · NAVER · 종목 디렉터리
  prompts/             # 에이전트 시스템 프롬프트 (.txt)
  routers/             # trades · audit · reports · tickers
  reporting/           # HTML 렌더러 · PDF 렌더러 · 템플릿
tests/                 # pytest (respx 모킹)
scripts/               # 시드 · 라이브 E2E · 화면 캡처
deploy/                # NCP 설정 가이드
docs/
  ppt/                 # 발표 자료
  design/              # 디자인 문서
Claude_Design/         # Toss 스타일 UI 목업 (JSX · CSS · HTML)
```

---

## 주의사항

- `PYTHONIOENCODING=utf-8` — Windows에서 pykrx 한글 출력 필수
- `greenlet==3.1.1` — Python 3.13 + Windows PDF 생성 필수 (3.5.x DLL 실패)
- KRX 전체 종목 enumerate 불가 — 종목명↔코드는 내장 디렉터리(`clients/ticker_directory.py`) 사용
- `.env` 파일은 절대 커밋하지 않습니다
