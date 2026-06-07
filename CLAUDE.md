# TRACE — 프로젝트 가이드 (CLAUDE.md)

> 투자 행동 편향 감사 웹앱. 사용자가 매매(종목·매수/매도·가격·수량·일자·근거·감정)를
> 입력하면 CLOVA Studio 기반 4-에이전트가 실시간 시세·뉴스와 함께 행동 편향을
> 교차 검증해 HTML/PDF 리포트로 돌려준다.

## 한 줄 요약 아키텍처

```
[브라우저 입력 UI] → FastAPI(traceapp)
   → 익명화(SHA-256) → 오케스트레이터
        ├ Agent1 편향감지   ┐
        ├ Agent2 악마의변호인 ├ (병렬, CLOVA Studio HCX)
        ├ Agent3 시장맥락    ┘  ← pykrx 시세 + NAVER 뉴스 감성
        └ Agent4 종합판정(Synthesizer)
   → bias_audits 영속화(익명) → HTML 대시보드 / Playwright PDF
```

## 기술 스택

Python 3.13 · FastAPI · SQLAlchemy 2.0 · Pydantic v2 · httpx · Jinja2 ·
Playwright(PDF) · pykrx(KRX 시세) · CLOVA Studio(HyperCLOVA X) · NAVER 검색 API ·
PostgreSQL/SQLite · NCP(Server / Cloud DB / Object Storage / 2-Tier VPC).
프론트엔드는 빌드 단계 없는 순수 HTML+JS(Jinja 템플릿), Pretendard + 토스 디자인 언어.

## NCloud / 인프라 연결 지점

| 연결 지점 | 용도 | 상태 |
|-----------|------|------|
| **CLOVA Studio** (HCX chat) | 4-에이전트 추론 (`clients/clova.py`) | ✅ 구현 |
| **pykrx (KRX)** | 실시간 시세·52주·거래량 (`clients/krx.py`) | ✅ 구현 (키 불필요) |
| **NAVER 검색 API** | 종목 뉴스·감성 (`clients/naver_news.py`) | ✅ 구현 |
| **Server** (Compute) | FastAPI 호스팅, Public Subnet | ◐ 배포 가이드 `deploy/ncp-setup.md` |
| **Cloud DB** (PostgreSQL) | bias_audits/trades, Private Subnet | ◐ JSONB 분기 구현, 배포 시 연결 |
| **Object Storage** | HTML/PDF 리포트 보관 | ○ 연결 예정 (`config.py`에 키 자리) |
| **CLOVA OCR** | 매매내역서/스크린샷 이미지 입력 | ○ 후보 (미구현) |
| **CLOVA Speech** | 음성 메모로 매매 근거 입력 | ○ 후보 (미구현) |

✅ 구현 · ◐ 부분/가이드 · ○ 후보. OCR/Speech는 입력 채널 확장용 연결 지점이며
도입 시 `clients/`에 어댑터를 추가하고 `routers/`에 입력 엔드포인트를 붙인다.

## 디렉터리

```
src/traceapp/
  main.py            # FastAPI 진입점, 루트 / = 입력 UI 서빙
  config.py          # pydantic-settings (.env)
  db.py models.py schemas.py
  anonymize.py       # SHA-256 해시 + redact_result(영속화 익명화)
  routers/           # trades, audit, reports, tickers
  agents/            # base, bias_detector, devils_advocate, market_contextor,
                     # synthesizer, orchestrator, news_analyzer
  clients/           # clova, krx, naver_news, ticker_directory
  prompts/*.txt      # 에이전트 시스템 프롬프트 (코드와 분리)
  reporting/         # html_renderer, pdf_renderer, test_manual, templates/*.html(.j2)
tests/               # pytest (respx로 외부 HTTP 모킹)
scripts/             # seed.py + live_e2e/verify_pdf/drive_ui/shoot_* (라이브 검증 하네스)
deploy/              # ncp-setup.md, reproduce.md
docs/superpowers/    # specs/plans, SUBAGENTS.md
```

## 명령어

```bash
# 테스트 (Windows: PYTHONIOENCODING 필수 — pykrx 한글 출력)
PYTHONIOENCODING=utf-8 python -m pytest -q
PYTHONIOENCODING=utf-8 python -m ruff check --output-format=concise src/traceapp/

# 로컬 서버 (DB 없이 SQLite로 시연)
DATABASE_URL="sqlite:///./local.db" PYTHONPATH=src PYTHONIOENCODING=utf-8 \
  python -m uvicorn traceapp.main:app --host 127.0.0.1 --port 8000
# 입력 UI: /  · 누적 리포트: /reports/dashboard · API 문서: /docs
```

주요 엔드포인트: `GET /`(입력) · `POST /trades` · `POST /audit/{id}` ·
`GET /tickers?q=` · `GET /reports/dashboard` · `GET /reports/pdf` ·
`POST /reports/reset` · `GET /health`.

## 반드시 지킬 규칙 (하드 제약)

1. **패키지명은 `traceapp`** — stdlib `trace` 충돌 회피. import는 `from traceapp...`.
2. **pykrx 호출 전 `PYTHONIOENCODING=utf-8`** (Windows 한글 깨짐/크래시).
3. **PDF는 `greenlet==3.1.1`** 핀 유지 (Py3.13 Windows에서 3.5.x DLL 실패).
4. **KRX 단면(전체 종목) 엔드포인트는 이 환경에서 막힘** — `get_market_ticker_list`,
   `get_market_ohlcv(date, market=...)` 빈 응답. **단일 종목 시계열 + 개별 코드→이름만**
   사용. 종목명↔코드는 `clients/ticker_directory.py` 내장 디렉터리로 해결.
5. **실시간 시세는 end=오늘** 로 조회 (`current_context`). 매매일 기준으로 받으면
   "매매 당시" 가격이라 현재가/수익률이 안 맞는다.
6. **에이전트 프롬프트는 특정 기업명·종목명을 쓰지 않는다** ("해당 종목"으로 지칭).
   뉴스 속 타사·인물명 오염을 막기 위해 **시장 에이전트엔 뉴스 감성 라벨/점수만**
   넘기고 요약 본문은 주지 않는다.
7. **영속화는 익명(redact_result), 사용자 응답은 실명+시세+뉴스**. bias_audits는
   클라우드 일관성을 위해 익명 유지, `/audit` 응답은 본인 매매라 실명으로 보여준다.
8. 외부 API(CLOVA/NAVER/pykrx/Playwright)는 **graceful degradation** — 실패해도
   500 내지 말고 가능한 부분만으로 분석 진행.

## 작업 방식

- 외부 연동 코드는 **respx(HTTP)/주입 가능한 fetcher**로 단위 테스트, 실 API는
  `scripts/`의 라이브 하네스로 별도 검증 (단위 테스트가 못 잡는 실데이터 문제 확인).
- 완료 주장 전 `pytest -q` + `ruff` 통과 확인. 행동 변경 시 테스트 먼저 갱신.
- 멀티파일/연동/배포 작업은 `.claude/agents/`의 전문 서브에이전트에 위임 →
  사용법은 **`docs/superpowers/SUBAGENTS.md`** 참고.
- 설계/플랜 원본: `docs/superpowers/specs/` · `docs/superpowers/plans/`.
- 외부 확인이 필요한 내용은 /mcp와 /skills를 먼저 확인한다.
  확인 도구가 없으면 추정하지 말고 "확인이 필요함"을 남긴다.

## UI/디자인 참고 (Claude Design)

프론트엔드를 수정하거나 새 화면을 만들 때 아래 표를 기준으로 삼는다.
담당 에이전트: `toss-frontend-designer`.

| 항목 | 내용 |
|------|------|
| **주요 사용자** | 개인 투자자(비전문가) — 매매 후 자신의 결정을 되돌아보고 싶은 일반인. 금융 전문 용어보다 쉬운 말을 쓴다. |
| **첫 화면에서 바로 보여야 하는 것** | 종목명 자동완성 입력창 + 핵심 매매 조건 폼 + "분석하기" 버튼. 스크롤 없이 한 화면에서 시작할 수 있어야 한다. |
| **입력 화면 필드** | 종목명(자동완성·로고 미리보기), 매수/매도 선택, 매매가, 수량, 거래일자, 매매 근거(자유 텍스트), 감정 태그(7종). 필수/선택 구분 명확히. |
| **결과 화면 정보** | ① 실시간 수익률(크게, 한국 관례 색상) ② 편향 유형·점수·위험 등급 배지 ③ 에이전트 3종 코멘트(2-3문장) ④ 종합 판정·개선 메모 ⑤ 관련 뉴스 헤드라인(링크 포함). |
| **로딩 상태** | 에이전트 분석 중 스피너 + "AI 에이전트가 분석 중입니다" 안내 문구. 버튼 비활성화로 중복 제출 방지. |
| **오류 상태** | 종목 미인식·API 실패 시 "분석을 완료하지 못했습니다" 친절한 메시지. 500 스택 트레이스 절대 노출 금지. |
| **빈 상태** | 누적 리포트에 내역 없을 때 빈 테이블 대신 "아직 분석한 매매가 없습니다" 안내와 입력 유도 링크. |
| **모바일 핵심 버튼** | "분석하기" 버튼 — 엄지 닿는 위치(하단 고정 또는 폼 끝). 최소 터치 영역 48px. |
| **피해야 할 디자인** | 과한 그림자·그라데이션·애니메이션 / 흰 배경 위 연회색 텍스트(대비 부족) / 이름·종목·금액이 명시된 더미 샘플 데이터(실제 개인정보처럼 보임) |

## 서버 반영 규칙

- SSH 또는 배포 관련 요청은 반드시 계획부터 시작한다.
- 서버 주소, 계정명, 키 경로, 비밀번호, API 키는 CLAUDE.md에 직접 쓰지 않는다.
- 먼저 `SERVER_RUNBOOK.md`에 실행 위치, 포트, 환경변수, 실행 명령, 롤백 방법을 정리한다.
- 실제 반영 전에는 로컬 실행, 비밀값 노출 검사, 발표 데모 흐름을 확인한다.
- 서버에서 명령을 실행하기 전에는 어떤 명령을 왜 실행하는지 사용자에게 설명한다.

## 요청 말투별 작업 규칙

| 말투 | 처리 방식 |
|------|-----------|
| "가볍게 봐줘", "오탈자만 봐줘" | 메인 Claude가 혼자 확인한다. 에이전트 호출 없음. |
| "반영해줘", "한 화면 수정해줘" | 파일을 먼저 읽고 작은 수정 계획을 세운 뒤 진행한다. |
| "회의해줘", "토론해줘", "깊게 검토해줘" | 필요한 역할만 골라 의견을 모은다(2~5개). |
| "서버", "배포", "보안", "비밀값" 포함 | 바로 수정하지 않는다. 점검표와 계획 먼저 작성. |

모든 역할을 자동으로 부르지 말고, 요청에 맞는 역할만 고른다.
