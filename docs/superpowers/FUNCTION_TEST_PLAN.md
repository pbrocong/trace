# TRACE 기능 검증 계획 (FUNCTION_TEST_PLAN.md)

> 근거: 실제 라우트·스키마·템플릿 코드 (2026-06-06 기준).
> 비밀값은 `<redacted>`. 단위 테스트(respx 모킹)와 라이브 하네스(`scripts/`) 2층 검증.
> 작성: 기능 검증팀장 관점. 코드 수정 없이 검증 계획만 정리.

## A. 실제 기능 목록 (코드 확인)

| ID | 기능 | 엔드포인트 | 소스 |
|----|------|-----------|------|
| F1 | 입력 UI 서빙 | `GET /` | `main.py:16` |
| F2 | 헬스체크 | `GET /health` | `main.py:22` |
| F3 | 매매 등록 | `POST /trades` | `routers/trades.py:9` |
| F4 | 매매 목록 | `GET /trades` | `routers/trades.py:21` |
| F5 | 편향 감사 실행 | `POST /audit/{trade_id}` | `routers/audit.py:32` |
| F6 | 종목 자동완성 | `GET /tickers?q=&limit=` | `routers/tickers.py:7` |
| F7 | 누적 대시보드 | `GET /reports/dashboard` | `routers/reports.py:99` |
| F8 | 리포트 초기화 | `POST /reports/reset` | `routers/reports.py:106` |
| F9 | PDF 리포트 | `GET /reports/pdf` | `routers/reports.py:115` |
| F10 | 테스트 매뉴얼(HTML/PDF) | `GET /reports/test-manual[/pdf]` | `routers/reports.py:123` |

입력 계약 (`TradeCreate`, `schemas.py:6`):
`ticker(str)` · `trade_type(BUY|SELL)` · `price(Decimal)` · `quantity(int)` ·
`traded_at(datetime)` · `reason_memo(str?)` ·
`emotion_tag(NEUTRAL|FOMO|CONFIDENT|ANXIOUS, 4종)`

## B. 기능별 테스트 시나리오

### F5 편향 감사 (P0, 핵심)
- **입력**: 유효 `trade_id`, 실 CLOVA/KRX/NAVER 키
- **처리 중**: 비동기 4-에이전트(`orchestrator.py:17`), 클라이언트 스피너
- **결과(정상)**: `bias_score`, `bias_types`, `final_verdict`, `agent_verdicts{a1,a2,a3}`,
  `market{current_price, return_pct...}`, `news{sentiment_label, headlines}`
- **다시 시도**: 동일 `trade_id` 재호출 시 새 `BiasAudit` 행 생성 여부 확인
- **오류/빈 상태**:
  - [ ] `trade_id` 없음 → 404 (`audit.py:39`)
  - [ ] KRX 실패 → `market_ctx={}` 로 분석 지속 (`audit.py:47`)
  - [ ] NAVER/뉴스키 미설정 → `news=None`, 시세만으로 분석 (`audit.py:24-30`)
  - [ ] CLOVA 일부 에이전트 실패 → 폴백 dict (`orchestrator.py:24-29`)
  - [ ] synth 실패 → 전체 500? (**확인 필요: synthesizer 폴백 유무**)
  - [ ] 금지어 검사: 응답·DB 텍스트에 타사명/실티커 잔존 0 (anonymize 검증)
- **데모 경로**: 입력폼 → 분석하기 → 결과 카드(수익률 hero)

### F3 매매 등록 (P0)
- **정상**: 201 + `TradeOut`(id 포함)
- **오류**: `trade_type` 오타 → 422 / `price` 음수 → (**검증 없음, 확인 필요**) /
  `traded_at` 미래 → (**검증 없음, 확인 필요**)

### F6 자동완성 (P0)
- **정상**: `q="삼성"` → 접두 우선 매칭 리스트
- **빈 상태**: `q=""` → 동작 / 매칭 0건 → `[]` (UI는 드롭다운 숨김)
- **데모**: 한글 종목명만으로 코드 해석

### F7 대시보드 (P1)
- **정상**: 카드 목록 + 집계(총수익률·평가손익·고위험 수, `reports.py:64`)
- **빈 상태**: 감사 0건 → "데이터 없음" 안전 렌더 (`reports.py:84`)
- **성능**: 종목 수만큼 `latest_price` KRX 호출(`reports.py:35`) — 다종목 시 지연 측정

### F8 초기화 (P1, 보안 주의)
- **정상**: 전체 삭제 후 `{deleted_audits, deleted_trades}`
- **위험**: 인증/확인 없음 → 발표 서버 공개 시 검토 항목으로 표기
- **회귀**: 초기화 후 F7 빈 상태 복귀 확인

### F9 PDF (P1, 환경 의존)
- **정상**: `greenlet==3.1.1` + chromium 설치 시 PDF 다운로드
- **오류**: greenlet 미스매치 시 DLL 실패 → 라이브 하네스(`scripts/verify_pdf.py`)로만 확정
- **빈 상태**: 감사 0건 PDF 생성 가능 여부

## C. 2층 검증 매핑
- **단위(pytest+respx)**: F3, F4, F5(모킹), F6, F7, F8 — 구조·분기·익명화
- **라이브(`scripts/`)**: F5 실데이터 품질(기업명 혼입·시세 정합), F9 실 PDF

## D. 발표 데모 시나리오 (Happy Path)
1. `/` 진입 → "삼성" 입력 → 자동완성 선택
2. 가격/수량/감정/근거 입력 → 편향 분석하기
3. 결과: 수익률 hero + 편향 배지 + 시세 + 뉴스 + 3에이전트
4. "전체 감사 리포트 보기" → 대시보드 집계 확인
5. (옵션) PDF 다운로드

## E. 확인 필요 (추정 금지 항목)
- [ ] synthesizer가 `risk_tag` 반환하는지 (미반환 시 app.html이 MODERATE 폴백, `app.html:244`)
- [ ] `price<=0`, `quantity<=0`, 미래 `traded_at` 검증 유무
- [ ] DB commit 실패 시(`audit.py:90`) 사용자 노출 메시지

## F. 알려진 위험 (검증 시 함께 점검)
1. `POST /reports/reset` 인증·확인 없음 — 공개 배포 시 전체 삭제 위험.
2. `bias_audits`는 redact되나 `trades`(ticker·price·reason_memo)는 평문 — "익명 영속"은 bias_audits 한정.
3. `config.py:6` 기본 DB URL의 `trace:trace`는 로컬 더미, 운영 override 필수. `/docs` 운영 노출 검토.
