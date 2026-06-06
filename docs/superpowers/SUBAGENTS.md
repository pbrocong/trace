# TRACE Sub Agent 가이드

프로젝트 전용 서브에이전트는 `.claude/agents/`에 정의돼 있다. Claude Code가 작업 내용에
맞춰 자동 위임하거나, `Task`(Agent) 도구로 `subagent_type`을 지정해 명시 호출한다.

## 에이전트 카탈로그

| 에이전트 | 책임 영역 | 주요 파일 | 모델 |
|----------|-----------|-----------|------|
| `clova-agent-engineer` | 4-에이전트 추론·프롬프트·점수·익명화 | `agents/*`, `prompts/*`, `clients/clova.py` | opus |
| `market-data-integrator` | KRX 시세·NAVER 뉴스·종목 디렉터리 | `clients/krx,naver_news,ticker_directory`, `agents/news_analyzer` | sonnet |
| `ncp-integrator` | NCloud 인프라·배포·OCR/Speech 확장 | `deploy/*`, `config.py`, `db.py` | sonnet |
| `toss-frontend-designer` | 입력 UI·누적 리포트(토스 스타일) | `reporting/templates/*` | sonnet |
| `report-pdf-engineer` | HTML/PDF 렌더·집계·리포트 라우터 | `reporting/*`, `routers/reports.py` | sonnet |
| `qa-verifier` | 테스트·ruff·라이브 E2E 검증 | `tests/*`, `scripts/*` | sonnet |

## 요청 → 에이전트 라우팅

- "편향 점수가 이상하다 / 에이전트 판정/프롬프트 고쳐줘" → **clova-agent-engineer**
- "종목 추가 / 시세·수익률·뉴스가 안 맞는다 / 자동완성 종목" → **market-data-integrator**
- "NCP 배포 / Object Storage·DB 연결 / OCR·Speech 입력 추가" → **ncp-integrator**
- "화면 디자인 / 입력 폼 / 리포트 UI 토스 스타일로" → **toss-frontend-designer**
- "PDF 안 나온다 / 대시보드 집계·전체 수익률 / 리포트 초기화" → **report-pdf-engineer**
- "테스트 / 검증 / 회귀 확인 / 정말 되는지" → **qa-verifier**

여러 영역에 걸치면: 구현 에이전트가 작업 → **qa-verifier**가 별도 패스로 검증(작성과
검증은 다른 lane로 분리, 자가 승인 금지).

## NCloud 연결 지점 ↔ 담당

| 연결 지점 | 담당 에이전트 |
|-----------|---------------|
| CLOVA Studio (HCX) | clova-agent-engineer (사용) / ncp-integrator (키·프로비저닝) |
| CLOVA OCR · Speech | ncp-integrator (입력 채널 추가) → market/clova 협업 |
| Object Storage | report-pdf-engineer(산출물) + ncp-integrator(연결) |
| Server · Cloud DB · VPC | ncp-integrator |
| KRX · NAVER | market-data-integrator |

## 공통 규칙 (모든 에이전트)

1. CLAUDE.md의 "반드시 지킬 규칙"을 따른다 (traceapp 네이밍, PYTHONIOENCODING,
   greenlet 핀, KRX 단일종목 제약, 기업명 금지, 익명 영속/실명 응답, graceful).
2. 행동 변경 시 테스트를 먼저/함께 갱신하고, 완료 전 `pytest -q` + `ruff` 통과를 증거로 남긴다.
3. 비밀값은 코드/git에 넣지 않는다. 외부에 데이터를 보내는 작업은 사용자 확인 후 진행.
4. 단위 테스트로 못 잡는 실데이터 품질은 `scripts/` 라이브 하네스로 확인한다.

## 명시 호출 예시

```
Task(subagent_type="clova-agent-engineer",
     prompt="Agent3 시장맥락 코멘트가 가끔 비어 나온다. 원인 추적 후 프롬프트/파싱 보강.")
Task(subagent_type="qa-verifier",
     prompt="방금 변경한 reports 라우터 회귀 검증 + 라이브 대시보드 캡처.")
```
