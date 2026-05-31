# TRACE — Trading Reflection & AI Cognitive Evaluation
## 설계 명세서 (Design Spec)

- **작성일**: 2026-05-31
- **버전**: 1.0
- **상태**: 승인 완료

---

## 1. 시스템 개요

### 프로젝트명
`TRACE` — *Trading Reflection & AI Cognitive Evaluation*

### 한 줄 정의
코스피/코스닥 매매 일지를 로컬 DB에 축적하고, OMC 4-에이전트가 행동 편향(FOMO·손실회피·과신·확증 편향)을 교차 검증하여 Claude Artifacts 스타일 HTML/PDF 감사 리포트와 테스트 매뉴얼을 자동 생성하는 개인 투자 감사 시스템.

### 핵심 차별점
| # | 차별점 | 기존 서비스와의 구분 |
|---|--------|-------------------|
| 1 | 심리 편향 감사 | 단순 수익률 분석이 아닌 "왜 그 결정을 했는가"의 인지 과정 평가 |
| 2 | OMC Devil's Advocate | AI가 내 매매 근거를 직접 반박 → 논리 취약점 노출 |
| 3 | Local-First 프라이버시 | 매매 일지는 로컬 DB에만 존재, 클라우드엔 익명 처리된 분석 결과만 전송 |

### 파이프라인 충족 매핑
| 파이프라인 단계 | 구현 방식 |
|----------------|----------|
| 프롬프트 엔지니어링 | OMC 4-에이전트 시스템 프롬프트 설계 |
| 프로젝트 Check (반복) | 브레인스토밍 → 섹션별 승인 루프 |
| Superpowers 반복 검증 | 설계 교차 검토 + 승인 게이트 |
| OMC Teams 검증/추론 | 4-에이전트 병렬 실행 + 충돌 해소 + 투표 |
| Localhost + 로컬 DB | FastAPI + PostgreSQL (매매일지) |
| 클라우드 인프라 확장 | NCP Server, Load Balancer, Cloud Functions |
| 클라우드 DB (Public Subnet) | NCP Cloud DB for PostgreSQL |

### 사용자 시나리오 (Golden Path)
```
1. 매매 완료 후 일지 입력 (종목·가격·근거 메모·감정 상태)
2. 로컬 FastAPI가 reason_memo를 익명화 후 NCP로 전송
3. OMC 4-에이전트가 NCP 클라우드에서 교차 검증 실행
4. HTML 대시보드 + PDF 감사 리포트 자동 생성
5. 다음 매매 전 "나의 편향 패턴 요약" 조회
```

---

## 2. 데이터 모델 & 로컬 DB 스키마

### 로컬 PostgreSQL 테이블

```sql
-- 매매 일지
CREATE TABLE trades (
    id          SERIAL PRIMARY KEY,
    ticker      VARCHAR(10) NOT NULL,        -- ex) '005930' (삼성전자)
    trade_type  VARCHAR(4) NOT NULL,          -- 'BUY' | 'SELL'
    price       NUMERIC(12,2) NOT NULL,
    quantity    INTEGER NOT NULL,
    traded_at   TIMESTAMPTZ NOT NULL,
    reason_memo TEXT,                         -- 매매 근거 (핵심 입력값)
    emotion_tag VARCHAR(20),                  -- 'FOMO','CONFIDENT','ANXIOUS','NEUTRAL'
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- 편향 감사 결과
CREATE TABLE bias_audits (
    id              SERIAL PRIMARY KEY,
    trade_id        INTEGER REFERENCES trades(id),
    bias_types      JSONB,                    -- ["FOMO","CONFIRMATION_BIAS"]
    bias_score      NUMERIC(4,2),             -- 0.00 ~ 10.00
    agent_verdicts  JSONB,                    -- 각 OMC 에이전트별 판단 원문
    final_verdict   TEXT,
    audited_at      TIMESTAMPTZ DEFAULT NOW()
);

-- 관심 종목 노트
CREATE TABLE watchlist_notes (
    id          SERIAL PRIMARY KEY,
    ticker      VARCHAR(10) NOT NULL,
    note        TEXT,
    tagged_at   TIMESTAMPTZ DEFAULT NOW()
);

-- pykrx 시세 캐시
CREATE TABLE market_cache (
    ticker          VARCHAR(10) PRIMARY KEY,
    current_price   NUMERIC(12,2),
    high_52w        NUMERIC(12,2),
    low_52w         NUMERIC(12,2),
    per             NUMERIC(6,2),
    pbr             NUMERIC(6,2),
    volume_ratio    NUMERIC(6,2),
    cached_at       TIMESTAMPTZ DEFAULT NOW()
);
```

### 데이터 흐름 원칙
| 원칙 | 내용 |
|------|------|
| Local-First | `trades`, `watchlist_notes`는 로컬에만 존재 |
| 익명화 후 업로드 | 클라우드엔 `ticker`를 해시 처리한 `bias_audits` 결과만 전송 |
| reason_memo가 핵심 | OMC 에이전트는 이 텍스트를 분석 대상으로 삼음 |

### 클라우드로 전송되는 페이로드 (익명화)
```json
{
  "trade_hash": "sha256(ticker+traded_at)",
  "reason_memo": "...",
  "emotion_tag": "FOMO",
  "market_ctx": {
    "price_vs_52w_high": 0.85,
    "volume_ratio": 1.4
  }
}
```

### 외부 데이터 연동
| 소스 | 용도 | 갱신 주기 |
|------|------|----------|
| pykrx (KRX 데이터) | 종목 시세·52주 고저·재무 데이터 | TTL 1시간 캐시 |
| NAVER 뉴스 검색 API | KRX 종목 관련 뉴스 수집 | 감사 실행 시 |
| CLOVA Summary | 뉴스 기사 요약 | 뉴스 수집 직후 |
| CLOVA Sentiment | 뉴스 감성 점수 | Summary 완료 후 |

---

## 3. OMC 4-에이전트 로직 & 투표 메커니즘

### 에이전트 실행 흐름
```
[Input] reason_memo + emotion_tag + market_ctx + news_summary
                        │
          ┌─────────────┼─────────────┐
          ▼             ▼             ▼
   Agent 1          Agent 2       Agent 3
  Bias Detector  Devil's Advocate  Market Contextor
  (병렬 실행)     (병렬 실행)       (병렬 실행)
          │             │             │
          └─────────────┼─────────────┘
                        ▼
                   Agent 4
                  Synthesizer
                        │
  [Output] bias_score + verdict + improvement_memo
```

### 에이전트 상세 명세

**Agent 1 — Bias Detector** `(HyperCLOVA X, 빠른 분류)`
- 역할: reason_memo에서 인지 편향 패턴 감지
- 탐지 대상:
  - `FOMO`: "다들 오른다", "놓칠 것 같아서"
  - `LOSS_AVERSION`: "손절 못 하겠어서", "-XX% 버틸게"
  - `OVERCONFIDENCE`: "확실히 오를 것 같다", "무조건"
  - `CONFIRMATION`: "이미 알고 있었는데", "예상대로"
- 출력: `{ bias_types: [...], confidence: 0.0~1.0 }`

**Agent 2 — Devil's Advocate** `(HyperCLOVA X, 논리 반박)`
- 역할: 매매 근거에 대한 반대 논거 자동 생성
- 방식: "이 결정이 틀렸다면 왜 틀렸는가?" 관점으로 프롬프트
- 출력: `{ counter_arguments: [...], weakness_score: 0.0~1.0 }`

**Agent 3 — Market Contextor** `(HyperCLOVA X, 데이터 대조)`
- 역할: 매매 시점 KRX 시장 맥락과 결정의 정합성 검토
- 참조: pykrx 시세 데이터 + CLOVA Sentiment 뉴스 점수
- 출력: `{ market_alignment: 'WITH'|'AGAINST'|'NEUTRAL', context_summary }`

**Agent 4 — Synthesizer** `(HyperCLOVA X, 최종 판정)`
- 역할: Agent 1·2·3 결과 종합 → 최종 편향 점수 & 개선 제안
- 투표 공식:
  ```
  bias_score = (Agent1.confidence × 0.4)
             + (Agent2.weakness_score × 0.4)
             + market_misalignment_bonus × 0.2

  market_misalignment_bonus:
    'AGAINST' → 2.0  (시장 반대 방향 매매, 최대 기여 0.4)
    'NEUTRAL' → 1.0  (시장 맥락 불명확, 최대 기여 0.2)
    'WITH'    → 0.0  (시장 방향 일치, 기여 없음)
  ```
- 출력: `{ bias_score, final_verdict, improvement_memo }`

### CLOVA Studio 모델 라우팅
```python
AGENT_CONFIG = {
    "bias_detector":    {"model": "HCX-003", "max_tokens": 512},
    "devils_advocate":  {"model": "HCX-003", "max_tokens": 1024},
    "market_contextor": {"model": "HCX-003", "max_tokens": 512},
    "synthesizer":      {"model": "HCX-003", "max_tokens": 2048},
}
# 주의: 모델명 "HCX-003"은 구현 시 CLOVA Studio 콘솔에서 실제 사용 가능한 모델명으로 확인 후 교체
```

### 충돌 해소 규칙
```
IF Agent1.bias_types == [] AND Agent2.weakness_score > 0.7:
    → Agent4에게 "편향 없음 vs 약점 존재" 충돌 명시적으로 전달
    → 두 관점 모두 리포트에 기재

IF bias_score >= 8.0:
    → "고위험 매매" 태그 → HTML 리포트 상단 경고 배너

IF bias_score <= 2.0:
    → "논리적 매매" 태그 → 긍정 강화 메시지 포함
```

### 에이전트 병렬화 전략
```
Phase 1 (병렬): Agent1 + Agent2 + Agent3 동시 실행
Phase 2 (순차): Agent4 → 최종 판정 → DB 저장 → 리포트 트리거
```

---

## 4. NCP 클라우드 아키텍처

### 전체 인프라 다이어그램
```
┌──────────────── 로컬 환경 (Private) ─────────────────┐
│                                                      │
│  ┌─────────────┐                                    │
│  │ PostgreSQL  │                                    │
│  │ (매매일지)   │                                    │
│  └──────┬──────┘                                    │
│         │                                           │
│  ┌──────▼─────────────────────────┐                 │
│  │   FastAPI (Local Backend)      │                 │
│  │   - reason_memo 익명화 처리     │                 │
│  │   - ticker SHA-256 해시         │                 │
│  └──────────────────┬─────────────┘                 │
└─────────────────────│────────────────────────────────┘
                       │ HTTPS (익명화 페이로드)
┌════════════ NCP VPC (10.0.0.0/16) ═══════════════════┐
│                                                      │
│ ┌─── Public Subnet (10.0.1.0/24) ─────────────────┐ │
│ │  Internet Gateway 연결 (외부 통신 가능)           │ │
│ │                                                  │ │
│ │  ┌──────────────┐                                │ │
│ │  │ Load Balancer│ ← 공인 IP, 외부 대시보드 접속    │ │
│ │  └──────┬───────┘                                │ │
│ │         │ (8000)                                 │ │
│ │  ┌──────▼──────────────────────────────┐         │ │
│ │  │  NCP Server (Standard 2vCPU/4GB)    │         │ │
│ │  │  OMC Agent Orchestrator (FastAPI)   │         │ │
│ │  │  Agent1·2·3 병렬 → Agent4 순차      │         │ │
│ │  └──────┬───────────────┬─────────────-┘         │ │
│ │         │               │ (외부 API 호출)         │ │
│ │         │       NAVER 뉴스 API / CLOVA Studio /   │ │
│ │         │       pykrx(KRX 시세)                   │ │
│ │  ┌──────┼──────────┐                              │ │
│ │  │ Object Storage  │◄── Cloud Functions(PDF)      │ │
│ │  │ HTML/PDF 저장   │                              │ │
│ │  └─────────────────┘                              │ │
│ └─────────│────────────────────────────────────────┘ │
│           │ (내부 통신만 — 인터넷 차단)                 │
│ ┌─── Private Subnet (10.0.2.0/24) ────────────────┐ │
│ │  Internet Gateway 미연결 (외부 직접 접근 불가)     │ │
│ │                                                  │ │
│ │  ┌─────────────────────────┐                     │ │
│ │  │ Cloud DB for PostgreSQL │  감사 결과 저장       │ │
│ │  │ (감사 결과 — 보안 격리)  │                     │ │
│ │  └─────────────────────────┘                     │ │
│ └──────────────────────────────────────────────────┘ │
└══════════════════════════════════════════════════════┘
```

> **2-Tier 서브넷 설계 의도**: 외부에 노출되어야 하는 자원(Load Balancer, Server, Object Storage)은 Public Subnet에, 인터넷에서 직접 접근될 필요가 없는 Cloud DB는 Private Subnet에 배치한다. DB를 Private에 격리하는 것이 클라우드 보안 실무 표준이며, 인프라 설계 역량을 직접 증명하는 핵심 포인트다.

### NCP 서비스 구성 명세
| NCP 서비스 | 스펙 | 역할 |
|-----------|------|------|
| Server | Standard (2 vCPU / 4GB) | OMC 오케스트레이터 실행 |
| Load Balancer | Application LB | 외부 HTTPS 트래픽 처리 |
| Cloud DB for PostgreSQL | 2vCPU / 2GB | 감사 결과 영구 저장 |
| Object Storage | Standard | HTML/PDF 리포트 보관 |
| Cloud Functions | Node.js 18 | HTML → PDF 자동 변환 트리거 |
| CLOVA Studio | HyperCLOVA X | 4개 OMC 에이전트 LLM 추론 |
| VPC | 10.0.0.0/16 (KR-1) | 전체 네트워크 격리 |
| Public Subnet | 10.0.1.0/24 | LB·Server·Object Storage (외부 노출 계층) |
| Private Subnet | 10.0.2.0/24 | Cloud DB (외부 차단 계층) |

### LLM 처리 흐름
```
[로컬 FastAPI]
  reason_memo 익명화 (ticker SHA-256 해시)
  익명화 페이로드 구성 후 NCP 전송
        ↓
[CLOVA Studio HyperCLOVA X]
  4-에이전트 고품질 추론 실행
  텍스트 정제·키워드 추출·편향 판정 모두 담당
  최종 편향 판정 및 개선 제안 생성
```

### 보안 구성
| 항목 | 설정 |
|------|------|
| 로컬 PostgreSQL | 외부 포트 미노출 |
| NCP Server SG | Load Balancer에서만 인바운드 허용 |
| Cloud DB | Private Subnet 배치 + ACG로 NCP Server에서만 5432 접근 허용 (인터넷 직접 접근 불가) |
| API Keys | NCP Key Management Service 저장 |
| ticker 데이터 | SHA-256 해시 후 클라우드 전송 |

---

## 5. 산출물 & 테스트 매뉴얼 명세

### 산출물 구조
```
TRACE 산출물
├── 1. HTML 감사 대시보드    (실시간 조회용)
├── 2. PDF 감사 리포트       (제출·보관용)
└── 3. 테스트 매뉴얼 PDF     (자동 생성)
```

### 산출물 1 — HTML 감사 대시보드

**디자인 기준 (Claude Artifacts 스타일)**
- 배경: `#0F0F0F` (다크) / `#FFFFFF` (라이트) 토글
- 폰트: Inter / Noto Sans KR
- 카드 컴포넌트: 라운드 코너 + 미묘한 그림자
- 색상 체계: 편향 위험도별 Red / Orange / Green

**페이지 구성**
```
┌─────────────────────────────────────────┐
│  TRACE   [종목검색] [기간필터] [내보내기] │
├─────────────────────────────────────────┤
│  편향 점수 히트맵                        │
│  (월별 × 편향유형 교차표)               │
├────────────┬────────────┬───────────────┤
│ 총 감사    │ 평균 편향  │ 최다 편향     │
│ 매매 건수  │ 점수       │ 유형          │
├─────────────────────────────────────────┤
│  매매별 감사 결과 목록                   │
│  [종목] [날짜] [편향유형] [점수] [상세▼] │
│  ▼ 상세 펼치기                          │
│    Agent1 / Agent2 / Agent3 / Agent4   │
└─────────────────────────────────────────┘
```

### 산출물 2 — PDF 감사 리포트 구성
```
표지
  ├── 프로젝트명: TRACE
  ├── 분석 기간: YYYY.MM.DD ~ YYYY.MM.DD
  └── 생성 일시 (자동)

1장. 종합 편향 분석
  ├── 편향 유형별 발생 빈도 차트
  ├── 기간별 편향 점수 추이 그래프
  └── 주요 발견 요약 (HyperCLOVA X 자동 생성)

2장. 매매별 상세 감사 기록
  ├── 매매 개요 (종목·날짜·가격)
  ├── OMC 에이전트 판단 원문 (Agent 1~4)
  └── 최종 판결 & 개선 제안

3장. 나의 투자 성향 프로파일
  └── 전체 기간 패턴 기반 성향 분석
      (HyperCLOVA X가 누적 데이터로 자동 작성)

부록. 테스트 매뉴얼
```

### 산출물 3 — 테스트 매뉴얼 자동 생성 구성

**1. 시스템 환경 명세**
- 로컬 스펙, NCP 서버 스펙, API 버전 목록

**2. OMC 에이전트 단위 테스트**

| TC | 에이전트 | 입력 | 기대 출력 |
|----|---------|------|----------|
| TC-001 | Bias Detector | "다들 오른다고 해서 급하게 매수" | `bias_types: ["FOMO"]`, `confidence >= 0.8` |
| TC-002 | Devil's Advocate | "실적 발표 전 선매수, 확실한 호재" | `counter_arguments` 1개 이상, `weakness_score > 0.0` |
| TC-003 | Market Contextor | 52주 고점 대비 95% 가격에서 매수 | `market_alignment: "AGAINST"` |
| TC-004 | Synthesizer | Agent1=[], Agent2.weakness=0.8 | 두 관점 모두 리포트 기재 |
| TC-005 | 전체 파이프라인 | 정상 매매 일지 입력 | `bias_score <= 2.0`, "논리적 매매" 태그 |

**3. 파이프라인 통합 테스트**
- 로컬 FastAPI → NCP Server 연결 확인
- NAVER 뉴스 API 수집 → CLOVA Summary 처리
- CLOVA Sentiment 점수 정상 반환
- Object Storage HTML/PDF 저장 확인

**4. 엣지 케이스 시나리오**
- `reason_memo` 미입력 시 처리
- pykrx 데이터 조회 실패 시 폴백 (시세 없이 텍스트 편향만 분석)
- `bias_score` 10.0 극단값 처리
- CLOVA Studio API 타임아웃 처리

**5. 재현 절차 (Reproduction Steps)**
```
1. NCP Server Start
2. 환경변수 주입 (API Keys, DB Connection)
3. 로컬 FastAPI 실행
4. 테스트 데이터 주입 (샘플 매매 일지 5건)
5. OMC 에이전트 실행 확인
6. HTML/PDF 리포트 생성 확인
7. NCP Server Stop
```

### 산출물 자동 생성 트리거 흐름
```
감사 완료 이벤트
      ↓
NCP Cloud Functions 트리거
      ↓
HTML 렌더링 (Jinja2 템플릿)
      ↓
Puppeteer → PDF 변환
      ↓
Object Storage 저장
      ↓
로컬 FastAPI에 다운로드 URL 반환
```

---

## 6. 기술 스택 요약

| 레이어 | 기술 |
|--------|------|
| 로컬 백엔드 | Python FastAPI |
| 로컬 DB | PostgreSQL |
| 클라우드 | NCP (Server, Load Balancer, Cloud DB, Object Storage, Cloud Functions) |
| 클라우드 LLM | CLOVA Studio HyperCLOVA X |
| 뉴스 수집 | NAVER 검색 API (뉴스) |
| 감성 분석 | CLOVA Sentiment, CLOVA Summary |
| 주가 데이터 | pykrx (KRX 오픈소스, 계좌·API키 불필요) |
| HTML 렌더링 | Jinja2 |
| PDF 변환 | Puppeteer (Node.js) |
| 프론트엔드 | HTML/CSS/JS (Claude Artifacts 스타일) |

---

*이 문서는 브레인스토밍 + 설계 검토 5개 섹션을 거쳐 승인된 최종 설계 명세서입니다.*
