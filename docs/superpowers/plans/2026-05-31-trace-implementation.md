# TRACE Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 코스피/코스닥 매매 일지를 로컬 DB에 저장하고, OMC 4-에이전트(CLOVA Studio)가 행동 편향을 교차 검증하여 HTML/PDF 감사 리포트와 테스트 매뉴얼을 자동 생성하는 개인 투자 감사 시스템 구축.

**Architecture:** 로컬 FastAPI + PostgreSQL이 매매 일지를 보관하고 익명화 페이로드를 NCP로 전송. NCP Server의 오케스트레이터가 CLOVA Studio HyperCLOVA X로 Agent 1·2·3을 병렬 실행 후 Agent 4로 종합 판정. 결과는 Cloud DB에 저장되고 Object Storage에 HTML/PDF로 렌더링됨.

**Tech Stack:** Python 3.11, FastAPI, PostgreSQL, SQLAlchemy, httpx, pytest, Jinja2, Playwright(PDF), CLOVA Studio API, NAVER 검색 API, pykrx(KRX 시세), NCP(Server/Cloud DB/Object Storage/Cloud Functions, 2-Tier VPC).

---

## 빌드 순서 개요 (Phases)

| Phase | 내용 | 산출 |
|-------|------|------|
| Phase 0 | 프로젝트 부트스트랩 & 환경 | 실행 가능한 빈 FastAPI |
| Phase 1 | 로컬 도메인 — DB 스키마 & 매매일지 CRUD | 로컬 매매일지 저장/조회 |
| Phase 2 | 익명화 레이어 | SHA-256 해시 페이로드 생성 |
| Phase 3 | 외부 데이터 클라이언트 (pykrx / NAVER / CLOVA) | API 어댑터 |
| Phase 4 | OMC 4-에이전트 & 오케스트레이터 | 편향 감사 엔진 |
| Phase 5 | 감사 결과 영속화 | bias_audits 저장 |
| Phase 6 | HTML 대시보드 렌더링 | Artifacts 스타일 HTML |
| Phase 7 | PDF 변환 파이프라인 | PDF 리포트 |
| Phase 8 | 테스트 매뉴얼 자동 생성 | 테스트 매뉴얼 PDF |
| Phase 9 | NCP 배포 구성 | 재현 가능한 배포 |

각 Phase는 독립적으로 테스트 가능하며, Phase 완료 시 working software를 산출합니다.

---

## File Structure

```
project/
├── pyproject.toml                 # 의존성 정의
├── .env.example                   # 환경변수 템플릿
├── README.md
├── src/trace/
│   ├── __init__.py
│   ├── main.py                    # FastAPI 진입점
│   ├── config.py                  # 환경변수 로딩 (pydantic-settings)
│   ├── db.py                      # SQLAlchemy 엔진/세션
│   ├── models.py                  # ORM 모델 (trades, bias_audits, ...)
│   ├── schemas.py                 # Pydantic 입출력 스키마
│   ├── routers/
│   │   ├── trades.py              # 매매일지 CRUD 엔드포인트
│   │   ├── audit.py               # 감사 실행 엔드포인트
│   │   └── reports.py             # 리포트 조회/다운로드
│   ├── anonymize.py               # 익명화 (SHA-256)
│   ├── clients/
│   │   ├── krx.py                 # pykrx KRX 시세 (계좌/키 불필요)
│   │   ├── naver_news.py          # NAVER 뉴스 검색 API
│   │   └── clova.py               # CLOVA Studio / Summary / Sentiment
│   ├── agents/
│   │   ├── base.py                # 에이전트 공통 인터페이스
│   │   ├── bias_detector.py       # Agent 1
│   │   ├── devils_advocate.py     # Agent 2
│   │   ├── market_contextor.py    # Agent 3
│   │   ├── synthesizer.py         # Agent 4
│   │   └── orchestrator.py        # 병렬 실행 + 충돌 해소 + 투표
│   ├── reporting/
│   │   ├── html_renderer.py       # Jinja2 HTML 렌더링
│   │   ├── pdf_renderer.py        # Playwright PDF 변환
│   │   ├── test_manual.py         # 테스트 매뉴얼 자동 생성
│   │   └── templates/
│   │       ├── dashboard.html.j2
│   │       ├── audit_report.html.j2
│   │       └── test_manual.html.j2
│   └── prompts/
│       ├── bias_detector.txt
│       ├── devils_advocate.txt
│       ├── market_contextor.txt
│       └── synthesizer.txt
├── tests/
│   ├── conftest.py                # pytest fixtures (테스트 DB, 클라이언트)
│   ├── test_models.py
│   ├── test_trades_api.py
│   ├── test_anonymize.py
│   ├── test_clients.py
│   ├── test_agents.py
│   ├── test_orchestrator.py
│   ├── test_reporting.py
│   └── fixtures/sample_trades.json
└── deploy/
    ├── ncp-setup.md               # NCP 인프라 구성 가이드
    └── reproduce.md               # 재현 절차
```

---

## Phase 0: 프로젝트 부트스트랩

### Task 0.1: 프로젝트 구조 & 의존성

**Files:**
- Create: `pyproject.toml`
- Create: `src/trace/__init__.py`
- Create: `.env.example`

- [ ] **Step 1: pyproject.toml 작성**

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "trace-app"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.110",
    "uvicorn[standard]>=0.29",
    "sqlalchemy>=2.0",
    "psycopg2-binary>=2.9",
    "pydantic>=2.6",
    "pydantic-settings>=2.2",
    "httpx>=0.27",
    "jinja2>=3.1",
    "playwright>=1.43",
    "pykrx>=1.0.45",
]

[project.optional-dependencies]
dev = ["pytest>=8.0", "pytest-asyncio>=0.23", "respx>=0.21"]

# src 레이아웃 명시 — 이게 없으면 `pip install -e .`가 패키지를 못 찾음
[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
pythonpath = ["src"]
```

> **중요 — 패키지명 결정**: Python 표준 라이브러리에 `trace` 모듈이 존재하므로 import 충돌을 피하기 위해 **내부 패키지명은 `traceapp`** 으로 한다. 즉 디렉터리는 `src/traceapp/`, import는 `from traceapp.config import ...` 형태. 배포 패키지명(`trace-app`)과 별개다.
>
> **이 플랜의 모든 코드에서 `trace.` → `traceapp.` 로 치환하여 구현할 것.** (예: `from trace.db import Base` → `from traceapp.db import Base`, `uvicorn trace.main:app` → `uvicorn traceapp.main:app`, 디렉터리 `src/trace/` → `src/traceapp/`)

- [ ] **Step 2: 빈 패키지 파일 생성**

```python
# src/trace/__init__.py
__version__ = "0.1.0"
```

- [ ] **Step 3: .env.example 작성**

```bash
# 로컬 DB
DATABASE_URL=postgresql://trace:trace@localhost:5432/trace_local
# 클라우드 DB (NCP)
CLOUD_DATABASE_URL=postgresql://trace:trace@<ncp-cloud-db-host>:5432/trace_cloud
# CLOVA Studio
CLOVA_API_KEY=
CLOVA_API_GATEWAY=
CLOVA_REQUEST_ID=
# NAVER 검색 API
NAVER_CLIENT_ID=
NAVER_CLIENT_SECRET=
# 주가 데이터: pykrx는 계좌/API 키 불필요 — 환경변수 없음
# NCP Object Storage
NCP_ACCESS_KEY=
NCP_SECRET_KEY=
NCP_BUCKET=trace-reports
NCP_ENDPOINT=https://kr.object.ncloudstorage.com
```

- [ ] **Step 4: 의존성 설치 확인**

Run: `pip install -e ".[dev]" && python -c "import fastapi, sqlalchemy; print('ok')"`
Expected: `ok`

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml src/trace/__init__.py .env.example
git commit -m "chore: bootstrap project structure and dependencies"
```

---

### Task 0.2: 설정 로딩 (config.py)

**Files:**
- Create: `src/trace/config.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# tests/test_config.py
import os
from trace.config import Settings

def test_settings_reads_database_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@localhost/db")
    monkeypatch.setenv("CLOVA_API_KEY", "test-key")
    s = Settings()
    assert s.database_url == "postgresql://u:p@localhost/db"
    assert s.clova_api_key == "test-key"
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_config.py -v`
Expected: FAIL — `ModuleNotFoundError: trace.config`

- [ ] **Step 3: config.py 구현**

```python
# src/trace/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://trace:trace@localhost:5432/trace_local"
    cloud_database_url: str = ""
    clova_api_key: str = ""
    clova_api_gateway: str = ""
    clova_request_id: str = ""
    naver_client_id: str = ""
    naver_client_secret: str = ""
    ncp_access_key: str = ""
    ncp_secret_key: str = ""
    ncp_bucket: str = "trace-reports"
    ncp_endpoint: str = "https://kr.object.ncloudstorage.com"

def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_config.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/config.py tests/test_config.py
git commit -m "feat: add settings loader"
```

---

### Task 0.3: FastAPI 진입점 & 헬스체크

**Files:**
- Create: `src/trace/main.py`
- Test: `tests/test_main.py`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# tests/test_main.py
from fastapi.testclient import TestClient
from trace.main import app

def test_healthcheck():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_main.py -v`
Expected: FAIL — `ModuleNotFoundError: trace.main`

- [ ] **Step 3: main.py 구현**

```python
# src/trace/main.py
from fastapi import FastAPI

app = FastAPI(title="TRACE", version="0.1.0")

@app.get("/health")
def healthcheck():
    return {"status": "ok"}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_main.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/main.py tests/test_main.py
git commit -m "feat: add FastAPI app with healthcheck"
```

---

## Phase 1: 로컬 도메인 — DB 스키마 & 매매일지 CRUD

### Task 1.1: SQLAlchemy 엔진/세션 (db.py)

**Files:**
- Create: `src/trace/db.py`
- Test: `tests/conftest.py`

- [ ] **Step 1: db.py 구현 (인프라 코드, 테스트는 conftest에서 사용)**

```python
# src/trace/db.py
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from trace.config import get_settings

Base = declarative_base()
_settings = get_settings()
engine = create_engine(_settings.database_url, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, future=True)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 2: conftest.py — 인메모리 SQLite 테스트 DB fixture**

```python
# tests/conftest.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from trace.db import Base
from trace import models  # noqa: F401 — 모델 등록

@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, future=True)
    session = TestSession()
    try:
        yield session
    finally:
        session.close()
```

- [ ] **Step 3: Commit (models.py 작성 후 함께 검증)**

```bash
git add src/trace/db.py tests/conftest.py
git commit -m "feat: add database engine and test session fixture"
```

---

### Task 1.2: ORM 모델 (models.py)

**Files:**
- Create: `src/trace/models.py`
- Test: `tests/test_models.py`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# tests/test_models.py
from datetime import datetime, timezone
from trace.models import Trade

def test_create_trade(db_session):
    t = Trade(
        ticker="005930", trade_type="BUY", price=70000, quantity=10,
        traded_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
        reason_memo="실적 좋아서 매수", emotion_tag="CONFIDENT",
    )
    db_session.add(t)
    db_session.commit()
    fetched = db_session.query(Trade).first()
    assert fetched.ticker == "005930"
    assert fetched.trade_type == "BUY"
    assert fetched.id is not None
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_models.py -v`
Expected: FAIL — `ImportError: cannot import name 'Trade'`

- [ ] **Step 3: models.py 구현**

```python
# src/trace/models.py
from sqlalchemy import (
    Column, Integer, String, Numeric, DateTime, Text, ForeignKey, JSON
)
from sqlalchemy.sql import func
from trace.db import Base

class Trade(Base):
    __tablename__ = "trades"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(10), nullable=False)
    trade_type = Column(String(4), nullable=False)   # BUY | SELL
    price = Column(Numeric(12, 2), nullable=False)
    quantity = Column(Integer, nullable=False)
    traded_at = Column(DateTime(timezone=True), nullable=False)
    reason_memo = Column(Text)
    emotion_tag = Column(String(20))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class BiasAudit(Base):
    __tablename__ = "bias_audits"
    id = Column(Integer, primary_key=True)
    trade_id = Column(Integer, ForeignKey("trades.id"))
    bias_types = Column(JSON)
    bias_score = Column(Numeric(4, 2))
    agent_verdicts = Column(JSON)
    final_verdict = Column(Text)
    audited_at = Column(DateTime(timezone=True), server_default=func.now())

class WatchlistNote(Base):
    __tablename__ = "watchlist_notes"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(10), nullable=False)
    note = Column(Text)
    tagged_at = Column(DateTime(timezone=True), server_default=func.now())

class MarketCache(Base):
    __tablename__ = "market_cache"
    ticker = Column(String(10), primary_key=True)
    current_price = Column(Numeric(12, 2))
    high_52w = Column(Numeric(12, 2))
    low_52w = Column(Numeric(12, 2))
    per = Column(Numeric(6, 2))
    pbr = Column(Numeric(6, 2))
    volume_ratio = Column(Numeric(6, 2))
    cached_at = Column(DateTime(timezone=True), server_default=func.now())
```

> 주의: SQLite 테스트 환경에서 `JSON` 컬럼은 SQLAlchemy 기본 JSON 타입으로 동작. PostgreSQL 배포 시 동일 타입이 JSONB로 매핑되도록 `from sqlalchemy.dialects.postgresql import JSONB` 분기는 Phase 9에서 추가.

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_models.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/models.py tests/test_models.py
git commit -m "feat: add ORM models for trades, audits, watchlist, market cache"
```

---

### Task 1.3: Pydantic 스키마 (schemas.py)

**Files:**
- Create: `src/trace/schemas.py`
- Test: `tests/test_schemas.py`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# tests/test_schemas.py
import pytest
from pydantic import ValidationError
from trace.schemas import TradeCreate

def test_trade_create_valid():
    t = TradeCreate(
        ticker="005930", trade_type="BUY", price=70000,
        quantity=10, traded_at="2026-05-01T00:00:00Z",
        reason_memo="실적 호조", emotion_tag="CONFIDENT",
    )
    assert t.ticker == "005930"

def test_trade_create_rejects_bad_type():
    with pytest.raises(ValidationError):
        TradeCreate(
            ticker="005930", trade_type="HOLD", price=70000,
            quantity=10, traded_at="2026-05-01T00:00:00Z",
        )
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_schemas.py -v`
Expected: FAIL — `ModuleNotFoundError: trace.schemas`

- [ ] **Step 3: schemas.py 구현**

```python
# src/trace/schemas.py
from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional
from pydantic import BaseModel

class TradeCreate(BaseModel):
    ticker: str
    trade_type: Literal["BUY", "SELL"]
    price: Decimal
    quantity: int
    traded_at: datetime
    reason_memo: Optional[str] = None
    emotion_tag: Optional[Literal["FOMO", "CONFIDENT", "ANXIOUS", "NEUTRAL"]] = None

class TradeOut(TradeCreate):
    id: int
    class Config:
        from_attributes = True

class AuditOut(BaseModel):
    trade_id: int
    bias_types: list[str]
    bias_score: float
    final_verdict: str
    class Config:
        from_attributes = True
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_schemas.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/schemas.py tests/test_schemas.py
git commit -m "feat: add pydantic schemas for trades and audits"
```

---

### Task 1.4: 매매일지 CRUD 라우터 (routers/trades.py)

**Files:**
- Create: `src/trace/routers/trades.py`
- Create: `src/trace/routers/__init__.py`
- Modify: `src/trace/main.py`
- Test: `tests/test_trades_api.py`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# tests/test_trades_api.py
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from trace.main import app
from trace.db import Base, get_db

def _client_with_db():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, future=True)
    def override():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()
    app.dependency_overrides[get_db] = override
    return TestClient(app)

def test_create_and_list_trade():
    client = _client_with_db()
    payload = {
        "ticker": "005930", "trade_type": "BUY", "price": "70000",
        "quantity": 10, "traded_at": "2026-05-01T00:00:00Z",
        "reason_memo": "실적 호조", "emotion_tag": "CONFIDENT",
    }
    resp = client.post("/trades", json=payload)
    assert resp.status_code == 201
    assert resp.json()["ticker"] == "005930"

    resp2 = client.get("/trades")
    assert resp2.status_code == 200
    assert len(resp2.json()) == 1
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_trades_api.py -v`
Expected: FAIL — `/trades` 라우트 없음 (404)

- [ ] **Step 3: 라우터 구현 + main 등록**

```python
# src/trace/routers/__init__.py
```

```python
# src/trace/routers/trades.py
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from trace.db import get_db
from trace.models import Trade
from trace.schemas import TradeCreate, TradeOut

router = APIRouter(prefix="/trades", tags=["trades"])

@router.post("", response_model=TradeOut, status_code=status.HTTP_201_CREATED)
def create_trade(payload: TradeCreate, db: Session = Depends(get_db)):
    trade = Trade(**payload.model_dump())
    db.add(trade)
    db.commit()
    db.refresh(trade)
    return trade

@router.get("", response_model=list[TradeOut])
def list_trades(db: Session = Depends(get_db)):
    return db.query(Trade).order_by(Trade.traded_at.desc()).all()
```

```python
# src/trace/main.py  (수정 — 라우터 등록)
from fastapi import FastAPI
from trace.routers import trades

app = FastAPI(title="TRACE", version="0.1.0")
app.include_router(trades.router)

@app.get("/health")
def healthcheck():
    return {"status": "ok"}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_trades_api.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/routers/ src/trace/main.py tests/test_trades_api.py
git commit -m "feat: add trade journal CRUD endpoints"
```

---

## Phase 2: 익명화 레이어

### Task 2.1: 익명화 함수 (anonymize.py)

**Files:**
- Create: `src/trace/anonymize.py`
- Test: `tests/test_anonymize.py`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# tests/test_anonymize.py
from datetime import datetime, timezone
from trace.anonymize import build_payload
from trace.models import Trade

def test_build_payload_hashes_ticker():
    t = Trade(
        ticker="005930", trade_type="BUY", price=70000, quantity=10,
        traded_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
        reason_memo="실적 호조", emotion_tag="CONFIDENT",
    )
    market_ctx = {"price_vs_52w_high": 0.85, "volume_ratio": 1.4}
    payload = build_payload(t, market_ctx)

    assert "ticker" not in payload                  # 원본 ticker 노출 금지
    assert len(payload["trade_hash"]) == 64         # SHA-256 hex
    assert payload["reason_memo"] == "실적 호조"
    assert payload["emotion_tag"] == "CONFIDENT"
    assert payload["market_ctx"] == market_ctx

def test_same_trade_produces_same_hash():
    t = Trade(ticker="005930", trade_type="BUY", price=70000, quantity=10,
              traded_at=datetime(2026, 5, 1, tzinfo=timezone.utc))
    p1 = build_payload(t, {})
    p2 = build_payload(t, {})
    assert p1["trade_hash"] == p2["trade_hash"]
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_anonymize.py -v`
Expected: FAIL — `ModuleNotFoundError: trace.anonymize`

- [ ] **Step 3: anonymize.py 구현**

```python
# src/trace/anonymize.py
import hashlib

def build_payload(trade, market_ctx: dict) -> dict:
    raw = f"{trade.ticker}{trade.traded_at.isoformat()}"
    trade_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return {
        "trade_hash": trade_hash,
        "reason_memo": trade.reason_memo or "",
        "emotion_tag": trade.emotion_tag or "NEUTRAL",
        "market_ctx": market_ctx,
    }
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_anonymize.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/anonymize.py tests/test_anonymize.py
git commit -m "feat: add anonymization layer with SHA-256 ticker hashing"
```

---

## Phase 3: 외부 데이터 클라이언트

### Task 3.1: CLOVA Studio 클라이언트 (clients/clova.py)

**Files:**
- Create: `src/trace/clients/__init__.py`
- Create: `src/trace/clients/clova.py`
- Test: `tests/test_clients.py`

- [ ] **Step 1: 실패하는 테스트 작성 (respx로 HTTP 모킹)**

```python
# tests/test_clients.py
import httpx
import respx
import pytest
from trace.clients.clova import ClovaClient

@respx.mock
async def test_clova_chat_returns_text():
    route = respx.post("https://clovastudio.example/v1/chat-completions/HCX-003").mock(
        return_value=httpx.Response(
            200,
            json={"result": {"message": {"content": "편향: FOMO 감지"}}},
        )
    )
    client = ClovaClient(
        api_key="k", gateway="https://clovastudio.example", request_id="r"
    )
    text = await client.chat("HCX-003", "시스템", "사용자 입력", max_tokens=512)
    assert "FOMO" in text
    assert route.called
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_clients.py -v`
Expected: FAIL — `ModuleNotFoundError: trace.clients.clova`

- [ ] **Step 3: clova.py 구현**

```python
# src/trace/clients/__init__.py
```

```python
# src/trace/clients/clova.py
import httpx

class ClovaClient:
    def __init__(self, api_key: str, gateway: str, request_id: str):
        self.api_key = api_key
        self.gateway = gateway.rstrip("/")
        self.request_id = request_id

    async def chat(self, model: str, system: str, user: str,
                   max_tokens: int = 512) -> str:
        url = f"{self.gateway}/v1/chat-completions/{model}"
        headers = {
            "X-NCP-CLOVASTUDIO-API-KEY": self.api_key,
            "X-NCP-APIGW-API-KEY": self.api_key,
            "X-NCP-CLOVASTUDIO-REQUEST-ID": self.request_id,
            "Content-Type": "application/json",
        }
        body = {
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "maxTokens": max_tokens,
            "temperature": 0.3,
        }
        async with httpx.AsyncClient(timeout=30) as ac:
            resp = await ac.post(url, headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
        return data["result"]["message"]["content"]
```

> 주의: CLOVA Studio의 실제 엔드포인트 경로/헤더명은 NCP 콘솔 발급 정보 기준으로 구현 시 확인. 위 구조는 chat-completions 패턴 기준.

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_clients.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/clients/ tests/test_clients.py
git commit -m "feat: add CLOVA Studio chat client"
```

---

### Task 3.2: KRX 시세 프로바이더 (clients/krx.py — pykrx)

> pykrx는 KRX 데이터를 직접 수집하는 오픈소스 라이브러리로 **계좌·API 키가 전혀 필요 없다.** 동기(sync) 라이브러리이므로 async/respx가 불필요하고, 테스트는 `raw_fetcher`를 주입해 pandas/네트워크 없이 검증한다. 이 프로바이더는 `market_cache` 테이블을 채우는 데 사용되며, 감사 라우터(Task 5.1)는 캐시를 읽는다.

**Files:**
- Create: `src/trace/clients/krx.py`
- Modify: `tests/test_clients.py`

- [ ] **Step 1: 실패하는 테스트 추가**

```python
# tests/test_clients.py  (추가)
from trace.clients.krx import KrxMarketProvider

def test_krx_fetch_quote_computes_market_ctx():
    # raw_fetcher 주입: (ticker, start, end) -> 일봉 레코드 리스트
    fake = lambda t, s, e: [
        {"close": 60000, "high": 62000, "low": 59000, "volume": 100},
        {"close": 70000, "high": 80000, "low": 50000, "volume": 200},
    ]
    provider = KrxMarketProvider(raw_fetcher=fake)
    ctx = provider.fetch_quote("005930", start="20250601", end="20260531")
    assert ctx["current_price"] == 70000.0      # 마지막 종가
    assert ctx["high_52w"] == 80000.0           # 기간 내 최고가
    assert ctx["low_52w"] == 50000.0            # 기간 내 최저가
    assert ctx["price_vs_52w_high"] == 70000 / 80000
    assert ctx["volume_ratio"] == 200 / 150     # 마지막거래량 / 평균(=(100+200)/2)

def test_krx_fetch_quote_empty_returns_empty_dict():
    provider = KrxMarketProvider(raw_fetcher=lambda t, s, e: [])
    assert provider.fetch_quote("005930", start="20250601", end="20260531") == {}
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_clients.py -v -k krx`
Expected: FAIL — `ModuleNotFoundError: trace.clients.krx`

- [ ] **Step 3: krx.py 구현**

```python
# src/trace/clients/krx.py
from typing import Callable, Optional

class KrxMarketProvider:
    """pykrx 기반 KRX 시세 프로바이더. raw_fetcher 주입으로 테스트 가능."""

    def __init__(self, raw_fetcher: Optional[Callable] = None):
        self._raw_fetcher = raw_fetcher or self._pykrx_fetch

    @staticmethod
    def _pykrx_fetch(ticker: str, start: str, end: str) -> list[dict]:
        # 실제 데이터 수집 (계좌/키 불필요). start/end 형식: "YYYYMMDD"
        from pykrx import stock
        df = stock.get_market_ohlcv(start, end, ticker)
        records = []
        for _, row in df.iterrows():
            records.append({
                "close": float(row["종가"]),
                "high": float(row["고가"]),
                "low": float(row["저가"]),
                "volume": float(row["거래량"]),
            })
        return records

    def fetch_quote(self, ticker: str, start: str, end: str) -> dict:
        records = self._raw_fetcher(ticker, start, end)
        if not records:
            return {}
        current = records[-1]["close"]
        high_52w = max(r["high"] for r in records)
        low_52w = min(r["low"] for r in records)
        vols = [r["volume"] for r in records]
        avg_vol = sum(vols) / len(vols) if vols else 0.0
        last_vol = vols[-1]
        return {
            "current_price": current,
            "high_52w": high_52w,
            "low_52w": low_52w,
            "volume_ratio": (last_vol / avg_vol) if avg_vol else 0.0,
            "price_vs_52w_high": (current / high_52w) if high_52w else 0.0,
        }
```

> 주의: PER/PBR이 필요하면 `stock.get_market_fundamental(date, date, ticker)`를 별도 호출. 본 플랜의 편향 감사에는 52주 고저·거래량 비율만 사용하므로 생략.

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_clients.py -v -k krx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/clients/krx.py tests/test_clients.py
git commit -m "feat: add pykrx-based KRX market data provider"
```

---

### Task 3.3: NAVER 뉴스 클라이언트 (clients/naver_news.py)

**Files:**
- Create: `src/trace/clients/naver_news.py`
- Modify: `tests/test_clients.py`

- [ ] **Step 1: 실패하는 테스트 추가**

```python
# tests/test_clients.py  (추가)
from trace.clients.naver_news import NaverNewsClient

@respx.mock
async def test_naver_news_search_returns_titles():
    respx.get("https://openapi.naver.com/v1/search/news.json").mock(
        return_value=httpx.Response(200, json={"items": [
            {"title": "삼성전자 <b>실적</b> 호조", "description": "...", "link": "u"},
        ]})
    )
    client = NaverNewsClient(client_id="i", client_secret="s")
    items = await client.search("삼성전자", display=5)
    assert len(items) == 1
    assert "실적" in items[0]["title"]
    assert "<b>" not in items[0]["title"]   # HTML 태그 제거 확인
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_clients.py -v -k naver`
Expected: FAIL — `ModuleNotFoundError: trace.clients.naver_news`

- [ ] **Step 3: naver_news.py 구현**

```python
# src/trace/clients/naver_news.py
import re
import httpx

_TAG = re.compile(r"<[^>]+>")

class NaverNewsClient:
    def __init__(self, client_id: str, client_secret: str):
        self.client_id = client_id
        self.client_secret = client_secret

    async def search(self, query: str, display: int = 5) -> list[dict]:
        async with httpx.AsyncClient(timeout=15) as ac:
            resp = await ac.get(
                "https://openapi.naver.com/v1/search/news.json",
                headers={
                    "X-Naver-Client-Id": self.client_id,
                    "X-Naver-Client-Secret": self.client_secret,
                },
                params={"query": query, "display": display, "sort": "date"},
            )
            resp.raise_for_status()
            items = resp.json().get("items", [])
        for it in items:
            it["title"] = _TAG.sub("", it["title"])
            it["description"] = _TAG.sub("", it.get("description", ""))
        return items
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_clients.py -v -k naver`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/clients/naver_news.py tests/test_clients.py
git commit -m "feat: add NAVER news search client"
```

---

## Phase 4: OMC 4-에이전트 & 오케스트레이터

### Task 4.1: 에이전트 공통 인터페이스 + 프롬프트 (agents/base.py)

**Files:**
- Create: `src/trace/agents/__init__.py`
- Create: `src/trace/agents/base.py`
- Create: `src/trace/prompts/bias_detector.txt`
- Test: `tests/test_agents.py`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# tests/test_agents.py
import json
from trace.agents.base import parse_json_block

def test_parse_json_block_extracts_object():
    raw = '설명입니다.\n```json\n{"bias_types": ["FOMO"], "confidence": 0.9}\n```'
    parsed = parse_json_block(raw)
    assert parsed["bias_types"] == ["FOMO"]
    assert parsed["confidence"] == 0.9

def test_parse_json_block_handles_plain_json():
    parsed = parse_json_block('{"weakness_score": 0.5}')
    assert parsed["weakness_score"] == 0.5

def test_parse_json_block_returns_empty_on_garbage():
    assert parse_json_block("판단 불가") == {}
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_agents.py -v`
Expected: FAIL — `ModuleNotFoundError: trace.agents.base`

- [ ] **Step 3: base.py + 프롬프트 구현**

```python
# src/trace/agents/__init__.py
```

```python
# src/trace/agents/base.py
import json
import re

_JSON_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
_BARE_OBJ = re.compile(r"(\{.*\})", re.DOTALL)

def parse_json_block(text: str) -> dict:
    """LLM 응답에서 JSON 객체를 추출. 실패 시 빈 dict."""
    m = _JSON_FENCE.search(text)
    candidate = m.group(1) if m else None
    if candidate is None:
        m2 = _BARE_OBJ.search(text)
        candidate = m2.group(1) if m2 else None
    if candidate is None:
        return {}
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return {}
```

```text
# src/trace/prompts/bias_detector.txt
당신은 투자 행동 편향 감지 전문가입니다.
주어진 매매 근거 메모와 감정 태그를 분석해 다음 인지 편향을 감지하세요:
- FOMO: 군중 추종, 놓칠까봐 급하게 결정
- LOSS_AVERSION: 손절 회피, 손실 버티기
- OVERCONFIDENCE: 근거 없는 확신, "무조건"
- CONFIRMATION: 자기 예상만 확인하는 태도

반드시 아래 JSON 형식으로만 답하세요:
```json
{"bias_types": ["..."], "confidence": 0.0}
```
confidence는 감지 확신도 0.0~1.0.
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_agents.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/agents/ src/trace/prompts/bias_detector.txt tests/test_agents.py
git commit -m "feat: add agent base with robust JSON parsing"
```

---

### Task 4.2: Agent 1·2·3 구현 (개별 에이전트)

**Files:**
- Create: `src/trace/agents/bias_detector.py`
- Create: `src/trace/agents/devils_advocate.py`
- Create: `src/trace/agents/market_contextor.py`
- Create: `src/trace/prompts/devils_advocate.txt`
- Create: `src/trace/prompts/market_contextor.txt`
- Modify: `tests/test_agents.py`

- [ ] **Step 1: 실패하는 테스트 추가 (CLOVA 클라이언트 fake 주입)**

```python
# tests/test_agents.py  (추가)
import pytest
from trace.agents.bias_detector import BiasDetector

class FakeClova:
    def __init__(self, response: str):
        self._response = response
    async def chat(self, model, system, user, max_tokens=512):
        return self._response

async def test_bias_detector_returns_structured_result():
    fake = FakeClova('```json\n{"bias_types": ["FOMO"], "confidence": 0.85}\n```')
    agent = BiasDetector(fake)
    result = await agent.run(reason_memo="다들 사길래 급하게 매수", emotion_tag="FOMO")
    assert result["bias_types"] == ["FOMO"]
    assert result["confidence"] == 0.85

async def test_bias_detector_defaults_on_empty():
    fake = FakeClova("판단 불가")
    agent = BiasDetector(fake)
    result = await agent.run(reason_memo="", emotion_tag="NEUTRAL")
    assert result["bias_types"] == []
    assert result["confidence"] == 0.0
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_agents.py -v -k bias_detector`
Expected: FAIL — `ModuleNotFoundError: trace.agents.bias_detector`

- [ ] **Step 3: 세 에이전트 + 프롬프트 구현**

```python
# src/trace/agents/bias_detector.py
from pathlib import Path
from trace.agents.base import parse_json_block

_PROMPT = (Path(__file__).parent.parent / "prompts" / "bias_detector.txt").read_text(encoding="utf-8")

class BiasDetector:
    model = "HCX-003"
    def __init__(self, clova):
        self.clova = clova
    async def run(self, reason_memo: str, emotion_tag: str) -> dict:
        user = f"매매 근거: {reason_memo}\n감정 태그: {emotion_tag}"
        raw = await self.clova.chat(self.model, _PROMPT, user, max_tokens=512)
        parsed = parse_json_block(raw)
        return {
            "bias_types": parsed.get("bias_types", []),
            "confidence": float(parsed.get("confidence", 0.0)),
        }
```

```python
# src/trace/agents/devils_advocate.py
from pathlib import Path
from trace.agents.base import parse_json_block

_PROMPT = (Path(__file__).parent.parent / "prompts" / "devils_advocate.txt").read_text(encoding="utf-8")

class DevilsAdvocate:
    model = "HCX-003"
    def __init__(self, clova):
        self.clova = clova
    async def run(self, reason_memo: str) -> dict:
        user = f"이 매매 근거에 반대 논거를 제시하세요: {reason_memo}"
        raw = await self.clova.chat(self.model, _PROMPT, user, max_tokens=1024)
        parsed = parse_json_block(raw)
        return {
            "counter_arguments": parsed.get("counter_arguments", []),
            "weakness_score": float(parsed.get("weakness_score", 0.0)),
        }
```

```python
# src/trace/agents/market_contextor.py
from pathlib import Path
from trace.agents.base import parse_json_block

_PROMPT = (Path(__file__).parent.parent / "prompts" / "market_contextor.txt").read_text(encoding="utf-8")

class MarketContextor:
    model = "HCX-003"
    def __init__(self, clova):
        self.clova = clova
    async def run(self, market_ctx: dict, trade_type: str) -> dict:
        user = f"시장 데이터: {market_ctx}\n매매 방향: {trade_type}"
        raw = await self.clova.chat(self.model, _PROMPT, user, max_tokens=512)
        parsed = parse_json_block(raw)
        alignment = parsed.get("market_alignment", "NEUTRAL")
        if alignment not in ("WITH", "AGAINST", "NEUTRAL"):
            alignment = "NEUTRAL"
        return {
            "market_alignment": alignment,
            "context_summary": parsed.get("context_summary", ""),
        }
```

```text
# src/trace/prompts/devils_advocate.txt
당신은 악마의 변호인(Devil's Advocate)입니다.
투자자의 매매 근거가 틀렸다고 가정하고, 그 결정에 대한 강력한 반대 논거를 제시하세요.
반드시 아래 JSON 형식으로만 답하세요:
```json
{"counter_arguments": ["반대 논거1", "반대 논거2"], "weakness_score": 0.0}
```
weakness_score는 매매 근거의 논리적 취약성 0.0~1.0.
```

```text
# src/trace/prompts/market_contextor.txt
당신은 시장 맥락 분석가입니다.
주어진 시세 데이터(52주 고저 대비 위치, 거래량 비율)와 매매 방향의 정합성을 평가하세요.
- WITH: 시장 흐름과 일치하는 합리적 매매
- AGAINST: 시장 흐름에 역행하는 위험한 매매 (예: 52주 고점 근처 매수)
- NEUTRAL: 판단 근거 부족
반드시 아래 JSON 형식으로만 답하세요:
```json
{"market_alignment": "WITH|AGAINST|NEUTRAL", "context_summary": "..."}
```
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_agents.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/agents/ src/trace/prompts/ tests/test_agents.py
git commit -m "feat: add bias detector, devils advocate, market contextor agents"
```

---

### Task 4.3: Agent 4 Synthesizer + 투표 공식 (agents/synthesizer.py)

**Files:**
- Create: `src/trace/agents/synthesizer.py`
- Create: `src/trace/prompts/synthesizer.txt`
- Modify: `tests/test_agents.py`

- [ ] **Step 1: 실패하는 테스트 추가**

```python
# tests/test_agents.py  (추가)
from trace.agents.synthesizer import compute_bias_score, MISALIGNMENT

def test_compute_bias_score_with_alignment():
    score = compute_bias_score(
        confidence=1.0, weakness_score=1.0, market_alignment="AGAINST"
    )
    # 1.0*0.4 + 1.0*0.4 + 2.0*0.2 = 1.2 -> 0~10 스케일은 *? 아래 정의 확인
    assert score == pytest.approx(0.4 + 0.4 + 0.4)  # = 1.2 (가중합)

def test_compute_bias_score_clean_trade():
    score = compute_bias_score(
        confidence=0.0, weakness_score=0.0, market_alignment="WITH"
    )
    assert score == 0.0

def test_misalignment_mapping():
    assert MISALIGNMENT["AGAINST"] == 2.0
    assert MISALIGNMENT["NEUTRAL"] == 1.0
    assert MISALIGNMENT["WITH"] == 0.0
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_agents.py -v -k bias_score`
Expected: FAIL — `ImportError: compute_bias_score`

- [ ] **Step 3: synthesizer.py 구현**

```python
# src/trace/agents/synthesizer.py
from pathlib import Path
from trace.agents.base import parse_json_block

_PROMPT = (Path(__file__).parent.parent / "prompts" / "synthesizer.txt").read_text(encoding="utf-8")

# 시장 정합성 보너스 (spec 정의): AGAINST=2.0, NEUTRAL=1.0, WITH=0.0
MISALIGNMENT = {"AGAINST": 2.0, "NEUTRAL": 1.0, "WITH": 0.0}

def compute_bias_score(confidence: float, weakness_score: float,
                       market_alignment: str) -> float:
    """0~? 가중합. spec 공식:
       confidence*0.4 + weakness_score*0.4 + misalignment_bonus*0.2"""
    bonus = MISALIGNMENT.get(market_alignment, 1.0)
    return round(confidence * 0.4 + weakness_score * 0.4 + bonus * 0.2, 2)

class Synthesizer:
    model = "HCX-003"
    def __init__(self, clova):
        self.clova = clova

    async def run(self, agent1: dict, agent2: dict, agent3: dict) -> dict:
        score = compute_bias_score(
            agent1["confidence"], agent2["weakness_score"], agent3["market_alignment"]
        )
        conflict = (not agent1["bias_types"]) and agent2["weakness_score"] > 0.7
        user = (
            f"Agent1(편향): {agent1}\nAgent2(반박): {agent2}\n"
            f"Agent3(시장): {agent3}\n계산된 bias_score: {score}\n"
            f"충돌 여부: {conflict}\n"
            "위 결과를 종합해 최종 판결문과 개선 제안을 작성하세요."
        )
        raw = await self.clova.chat(self.model, _PROMPT, user, max_tokens=2048)
        parsed = parse_json_block(raw)
        return {
            "bias_score": score,
            "bias_types": agent1["bias_types"],
            "final_verdict": parsed.get("final_verdict", ""),
            "improvement_memo": parsed.get("improvement_memo", ""),
            "conflict": conflict,
        }
```

```text
# src/trace/prompts/synthesizer.txt
당신은 투자 행동 감사 최종 판정관입니다.
세 분석가(편향 감지/악마의 변호인/시장 맥락)의 결과와 계산된 편향 점수를 종합하여
객관적인 최종 판결문과 다음 매매를 위한 개선 제안을 작성하세요.
충돌(편향 없음 vs 높은 취약성)이 있으면 두 관점을 모두 균형있게 서술하세요.
반드시 아래 JSON 형식으로만 답하세요:
```json
{"final_verdict": "최종 판결문", "improvement_memo": "개선 제안"}
```
```

> 주의: 테스트의 `compute_bias_score` 첫 케이스(AGAINST, conf=1, weak=1)는 0.4+0.4+0.4=1.2를 검증. 이 값은 spec의 가중합 그대로이며 0~10 스케일 정규화는 하지 않음(점수 임계값 8.0/2.0은 별도 정규화 함수 도입 시 재조정 — Task 4.5에서 확정).

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_agents.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/agents/synthesizer.py src/trace/prompts/synthesizer.txt tests/test_agents.py
git commit -m "feat: add synthesizer agent with bias score voting formula"
```

---

### Task 4.4: 점수 정규화 & 태깅 (synthesizer.py 보강)

**Files:**
- Modify: `src/trace/agents/synthesizer.py`
- Modify: `tests/test_agents.py`

- [ ] **Step 1: 실패하는 테스트 추가**

```python
# tests/test_agents.py  (추가)
from trace.agents.synthesizer import normalize_score, risk_tag

def test_normalize_score_to_0_10():
    # 가중합 최대값 = 0.4+0.4+0.4 = 1.2 -> 10점 스케일
    assert normalize_score(1.2) == 10.0
    assert normalize_score(0.0) == 0.0
    assert normalize_score(0.6) == 5.0

def test_risk_tag_thresholds():
    assert risk_tag(8.5) == "HIGH_RISK"
    assert risk_tag(1.0) == "LOGICAL"
    assert risk_tag(5.0) == "MODERATE"
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_agents.py -v -k "normalize or risk_tag"`
Expected: FAIL — `ImportError: normalize_score`

- [ ] **Step 3: 정규화/태깅 함수 추가**

```python
# src/trace/agents/synthesizer.py  (추가)
_MAX_RAW = 1.2  # 0.4 + 0.4 + 0.4

def normalize_score(raw: float) -> float:
    """가중합(0~1.2)을 0~10 스케일로 정규화."""
    return round(raw / _MAX_RAW * 10, 2)

def risk_tag(score_0_10: float) -> str:
    if score_0_10 >= 8.0:
        return "HIGH_RISK"
    if score_0_10 <= 2.0:
        return "LOGICAL"
    return "MODERATE"
```

그리고 `Synthesizer.run` 반환에 정규화 점수 추가:

```python
# Synthesizer.run 내부, return 직전에 수정
        norm = normalize_score(score)
        return {
            "bias_score": norm,                 # 0~10 스케일로 저장
            "bias_score_raw": score,
            "risk_tag": risk_tag(norm),
            "bias_types": agent1["bias_types"],
            "final_verdict": parsed.get("final_verdict", ""),
            "improvement_memo": parsed.get("improvement_memo", ""),
            "conflict": conflict,
        }
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_agents.py -v`
Expected: PASS (기존 `compute_bias_score` 테스트는 raw 가중합 그대로 유지되어 영향 없음)

- [ ] **Step 5: Commit**

```bash
git add src/trace/agents/synthesizer.py tests/test_agents.py
git commit -m "feat: add 0-10 score normalization and risk tagging"
```

---

### Task 4.5: 오케스트레이터 — 병렬 실행 & 종합 (agents/orchestrator.py)

**Files:**
- Create: `src/trace/agents/orchestrator.py`
- Test: `tests/test_orchestrator.py`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# tests/test_orchestrator.py
import pytest
from trace.agents.orchestrator import AuditOrchestrator

class FakeClova:
    def __init__(self, responses: dict):
        self.responses = responses
    async def chat(self, model, system, user, max_tokens=512):
        # 시스템 프롬프트 첫 줄로 어떤 에이전트인지 식별
        if "편향 감지 전문가" in system:
            return self.responses["bias"]
        if "악마의 변호인" in system:
            return self.responses["devil"]
        if "시장 맥락 분석가" in system:
            return self.responses["market"]
        return self.responses["synth"]

async def test_orchestrator_full_audit():
    fake = FakeClova({
        "bias": '{"bias_types": ["FOMO"], "confidence": 0.9}',
        "devil": '{"counter_arguments": ["과열 구간"], "weakness_score": 0.8}',
        "market": '{"market_alignment": "AGAINST", "context_summary": "52주 고점"}',
        "synth": '{"final_verdict": "고위험 매매", "improvement_memo": "분할매수 권장"}',
    })
    orch = AuditOrchestrator(fake)
    result = await orch.audit(
        reason_memo="다들 사길래 급하게 매수", emotion_tag="FOMO",
        trade_type="BUY", market_ctx={"price_vs_52w_high": 0.98},
    )
    assert result["bias_types"] == ["FOMO"]
    assert result["risk_tag"] == "HIGH_RISK"   # 0.9*.4+0.8*.4+2.0*.2=1.08 -> 9.0
    assert result["agent_verdicts"]["agent1"]["confidence"] == 0.9
    assert "agent2" in result["agent_verdicts"]
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_orchestrator.py -v`
Expected: FAIL — `ModuleNotFoundError: trace.agents.orchestrator`

- [ ] **Step 3: orchestrator.py 구현**

```python
# src/trace/agents/orchestrator.py
import asyncio
from trace.agents.bias_detector import BiasDetector
from trace.agents.devils_advocate import DevilsAdvocate
from trace.agents.market_contextor import MarketContextor
from trace.agents.synthesizer import Synthesizer

class AuditOrchestrator:
    def __init__(self, clova):
        self.bias = BiasDetector(clova)
        self.devil = DevilsAdvocate(clova)
        self.market = MarketContextor(clova)
        self.synth = Synthesizer(clova)

    async def audit(self, reason_memo: str, emotion_tag: str,
                    trade_type: str, market_ctx: dict) -> dict:
        # Phase 1: Agent 1·2·3 병렬 (서로의 결과를 모름 = 독립 교차검증)
        a1, a2, a3 = await asyncio.gather(
            self.bias.run(reason_memo=reason_memo, emotion_tag=emotion_tag),
            self.devil.run(reason_memo=reason_memo),
            self.market.run(market_ctx=market_ctx, trade_type=trade_type),
        )
        # Phase 2: Agent 4 종합
        final = await self.synth.run(a1, a2, a3)
        final["agent_verdicts"] = {"agent1": a1, "agent2": a2, "agent3": a3}
        return final
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_orchestrator.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/agents/orchestrator.py tests/test_orchestrator.py
git commit -m "feat: add audit orchestrator with parallel agent execution"
```

---

## Phase 5: 감사 결과 영속화 & 감사 엔드포인트

### Task 5.1: 감사 실행 라우터 (routers/audit.py)

**Files:**
- Create: `src/trace/routers/audit.py`
- Modify: `src/trace/main.py`
- Test: `tests/test_audit_api.py`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# tests/test_audit_api.py
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from trace.main import app
from trace.db import Base, get_db
from trace.models import Trade
from trace.routers.audit import get_orchestrator

class FakeOrch:
    async def audit(self, **kwargs):
        return {
            "bias_score": 9.0, "bias_types": ["FOMO"], "risk_tag": "HIGH_RISK",
            "final_verdict": "고위험", "improvement_memo": "분할매수",
            "conflict": False,
            "agent_verdicts": {"agent1": {}, "agent2": {}, "agent3": {}},
        }

def _client():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    TS = sessionmaker(bind=engine, future=True)
    session = TS()
    session.add(Trade(id=1, ticker="005930", trade_type="BUY", price=70000,
                      quantity=10, traded_at=datetime(2026,5,1,tzinfo=timezone.utc),
                      reason_memo="급매수", emotion_tag="FOMO"))
    session.commit()
    def override_db():
        yield session
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_orchestrator] = lambda: FakeOrch()
    return TestClient(app), session

def test_run_audit_persists_result():
    client, session = _client()
    resp = client.post("/audit/1")
    assert resp.status_code == 201
    body = resp.json()
    assert body["bias_score"] == 9.0
    assert body["bias_types"] == ["FOMO"]
    # DB에 저장 확인
    from trace.models import BiasAudit
    saved = session.query(BiasAudit).filter_by(trade_id=1).first()
    assert saved is not None
    assert float(saved.bias_score) == 9.0
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_audit_api.py -v`
Expected: FAIL — `/audit/1` 라우트 없음

- [ ] **Step 3: audit.py 구현 + main 등록**

```python
# src/trace/routers/audit.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from trace.db import get_db
from trace.config import get_settings
from trace.models import Trade, BiasAudit, MarketCache
from trace.anonymize import build_payload
from trace.agents.orchestrator import AuditOrchestrator
from trace.clients.clova import ClovaClient

router = APIRouter(prefix="/audit", tags=["audit"])

def get_orchestrator() -> AuditOrchestrator:
    s = get_settings()
    clova = ClovaClient(s.clova_api_key, s.clova_api_gateway, s.clova_request_id)
    return AuditOrchestrator(clova)

@router.post("/{trade_id}", status_code=status.HTTP_201_CREATED)
async def run_audit(trade_id: int, db: Session = Depends(get_db),
                    orch: AuditOrchestrator = Depends(get_orchestrator)):
    trade = db.get(Trade, trade_id)
    if trade is None:
        raise HTTPException(404, "trade not found")

    cache = db.get(MarketCache, trade.ticker)
    market_ctx = {}
    if cache and cache.high_52w:
        market_ctx = {
            "price_vs_52w_high": float(cache.current_price) / float(cache.high_52w),
            "volume_ratio": float(cache.volume_ratio or 0),
        }
    payload = build_payload(trade, market_ctx)   # 익명화 (해시 포함)

    result = await orch.audit(
        reason_memo=payload["reason_memo"],
        emotion_tag=payload["emotion_tag"],
        trade_type=trade.trade_type,
        market_ctx=payload["market_ctx"],
    )

    audit = BiasAudit(
        trade_id=trade.id,
        bias_types=result["bias_types"],
        bias_score=result["bias_score"],
        agent_verdicts=result["agent_verdicts"],
        final_verdict=result["final_verdict"],
    )
    db.add(audit)
    db.commit()
    return result
```

```python
# src/trace/main.py  (수정 — audit 라우터 추가)
from trace.routers import trades, audit
app.include_router(audit.router)
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_audit_api.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/routers/audit.py src/trace/main.py tests/test_audit_api.py
git commit -m "feat: add audit execution endpoint with result persistence"
```

---

## Phase 6: HTML 대시보드 렌더링

### Task 6.1: Jinja2 HTML 렌더러 (reporting/html_renderer.py)

**Files:**
- Create: `src/trace/reporting/__init__.py`
- Create: `src/trace/reporting/html_renderer.py`
- Create: `src/trace/reporting/templates/audit_report.html.j2`
- Test: `tests/test_reporting.py`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# tests/test_reporting.py
from trace.reporting.html_renderer import render_audit_report

def test_render_audit_report_contains_data():
    audits = [{
        "ticker_label": "종목 #1", "traded_at": "2026-05-01",
        "bias_types": ["FOMO"], "bias_score": 9.0, "risk_tag": "HIGH_RISK",
        "final_verdict": "고위험 매매입니다.",
        "agent_verdicts": {"agent1": {"confidence": 0.9},
                           "agent2": {"weakness_score": 0.8},
                           "agent3": {"market_alignment": "AGAINST"}},
    }]
    html = render_audit_report(audits, period="2026.05.01 ~ 2026.05.31")
    assert "TRACE" in html
    assert "FOMO" in html
    assert "고위험 매매입니다." in html
    assert "9.0" in html
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_reporting.py -v`
Expected: FAIL — `ModuleNotFoundError: trace.reporting.html_renderer`

- [ ] **Step 3: 렌더러 + 템플릿 구현**

```python
# src/trace/reporting/__init__.py
```

```python
# src/trace/reporting/html_renderer.py
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

_TEMPLATES = Path(__file__).parent / "templates"
_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATES)),
    autoescape=select_autoescape(["html", "j2"]),
)

def render_audit_report(audits: list[dict], period: str) -> str:
    template = _env.get_template("audit_report.html.j2")
    avg = round(sum(a["bias_score"] for a in audits) / len(audits), 1) if audits else 0
    return template.render(audits=audits, period=period,
                           total=len(audits), avg_score=avg)
```

```jinja
{# src/trace/reporting/templates/audit_report.html.j2 #}
<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>TRACE 감사 리포트</title>
<style>
  :root { --bg:#0F0F0F; --card:#1A1A1A; --txt:#EDEDED; --muted:#888;
          --red:#E5484D; --orange:#F5A623; --green:#30A46C; }
  * { box-sizing:border-box; margin:0; padding:0; }
  body { background:var(--bg); color:var(--txt);
         font-family:'Inter','Noto Sans KR',sans-serif; padding:40px; }
  h1 { font-size:28px; letter-spacing:-0.02em; margin-bottom:4px; }
  .period { color:var(--muted); margin-bottom:32px; }
  .summary { display:flex; gap:16px; margin-bottom:32px; }
  .stat { background:var(--card); border-radius:14px; padding:20px 24px; flex:1;
          box-shadow:0 1px 3px rgba(0,0,0,.4); }
  .stat .label { color:var(--muted); font-size:13px; }
  .stat .value { font-size:30px; font-weight:600; margin-top:6px; }
  .card { background:var(--card); border-radius:14px; padding:24px;
          margin-bottom:16px; box-shadow:0 1px 3px rgba(0,0,0,.4); }
  .badge { display:inline-block; padding:3px 10px; border-radius:999px;
           font-size:12px; font-weight:600; }
  .HIGH_RISK { background:rgba(229,72,77,.15); color:var(--red); }
  .MODERATE  { background:rgba(245,166,35,.15); color:var(--orange); }
  .LOGICAL   { background:rgba(48,164,108,.15); color:var(--green); }
  .verdict { margin-top:14px; line-height:1.6; }
  .agents { margin-top:14px; font-size:13px; color:var(--muted); }
</style>
</head>
<body>
  <h1>TRACE — 투자 행동 편향 감사 리포트</h1>
  <div class="period">분석 기간: {{ period }}</div>

  <div class="summary">
    <div class="stat"><div class="label">총 감사 매매</div><div class="value">{{ total }}건</div></div>
    <div class="stat"><div class="label">평균 편향 점수</div><div class="value">{{ avg_score }}</div></div>
  </div>

  {% for a in audits %}
  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;">
      <strong>{{ a.ticker_label }}</strong>
      <span class="badge {{ a.risk_tag }}">{{ a.risk_tag }} · {{ a.bias_score }}</span>
    </div>
    <div style="color:var(--muted);font-size:13px;margin-top:4px;">
      {{ a.traded_at }} · 편향: {{ a.bias_types | join(", ") or "없음" }}
    </div>
    <div class="verdict">{{ a.final_verdict }}</div>
    <div class="agents">
      Agent1 확신도 {{ a.agent_verdicts.agent1.confidence }} ·
      Agent2 취약성 {{ a.agent_verdicts.agent2.weakness_score }} ·
      Agent3 시장정합 {{ a.agent_verdicts.agent3.market_alignment }}
    </div>
  </div>
  {% endfor %}
</body>
</html>
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_reporting.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/reporting/ tests/test_reporting.py
git commit -m "feat: add Artifacts-style HTML audit report renderer"
```

---

## Phase 7: PDF 변환 파이프라인

### Task 7.1: Playwright PDF 렌더러 (reporting/pdf_renderer.py)

**Files:**
- Create: `src/trace/reporting/pdf_renderer.py`
- Modify: `tests/test_reporting.py`

> Playwright는 외부 브라우저를 구동하므로 단위 테스트에서는 **HTML→파일 저장 후 PDF 호출을 모킹**하여 입출력 경로만 검증한다. 실제 PDF 생성은 Phase 9 통합 검증에서 수동 확인.

- [ ] **Step 1: 실패하는 테스트 추가 (Playwright 호출 모킹)**

```python
# tests/test_reporting.py  (추가)
from unittest.mock import AsyncMock, patch
from trace.reporting.pdf_renderer import html_to_pdf

async def test_html_to_pdf_invokes_playwright(tmp_path):
    out = tmp_path / "report.pdf"
    with patch("trace.reporting.pdf_renderer._render", new=AsyncMock()) as mock_render:
        await html_to_pdf("<html><body>hi</body></html>", str(out))
        mock_render.assert_awaited_once()
        args = mock_render.await_args.args
        assert args[0] == "<html><body>hi</body></html>"
        assert args[1] == str(out)
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_reporting.py -v -k pdf`
Expected: FAIL — `ModuleNotFoundError: trace.reporting.pdf_renderer`

- [ ] **Step 3: pdf_renderer.py 구현**

```python
# src/trace/reporting/pdf_renderer.py
async def _render(html: str, out_path: str) -> None:
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.set_content(html, wait_until="networkidle")
        await page.pdf(path=out_path, format="A4",
                       print_background=True,
                       margin={"top": "20mm", "bottom": "20mm",
                               "left": "15mm", "right": "15mm"})
        await browser.close()

async def html_to_pdf(html: str, out_path: str) -> str:
    """HTML 문자열을 PDF 파일로 렌더링하고 경로 반환."""
    await _render(html, out_path)
    return out_path
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_reporting.py -v -k pdf`
Expected: PASS

- [ ] **Step 5: Playwright 브라우저 설치 (실제 PDF용)**

Run: `playwright install chromium`
Expected: chromium 설치 완료

- [ ] **Step 6: Commit**

```bash
git add src/trace/reporting/pdf_renderer.py tests/test_reporting.py
git commit -m "feat: add Playwright HTML-to-PDF renderer"
```

---

## Phase 8: 테스트 매뉴얼 자동 생성

### Task 8.1: 테스트 매뉴얼 생성기 (reporting/test_manual.py)

**Files:**
- Create: `src/trace/reporting/test_manual.py`
- Create: `src/trace/reporting/templates/test_manual.html.j2`
- Modify: `tests/test_reporting.py`

- [ ] **Step 1: 실패하는 테스트 추가**

```python
# tests/test_reporting.py  (추가)
from trace.reporting.test_manual import build_test_manual, TEST_CASES

def test_test_cases_defined():
    ids = [tc["id"] for tc in TEST_CASES]
    assert "TC-001" in ids and "TC-005" in ids
    assert len(TEST_CASES) >= 5

def test_build_test_manual_renders_all_cases():
    html = build_test_manual(env_info={"python": "3.11", "ncp_server": "Standard 2vCPU"})
    assert "TC-001" in html
    assert "Bias Detector" in html
    assert "재현 절차" in html
    assert "3.11" in html
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_reporting.py -v -k manual`
Expected: FAIL — `ModuleNotFoundError: trace.reporting.test_manual`

- [ ] **Step 3: test_manual.py + 템플릿 구현**

```python
# src/trace/reporting/test_manual.py
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

_TEMPLATES = Path(__file__).parent / "templates"
_env = Environment(loader=FileSystemLoader(str(_TEMPLATES)),
                   autoescape=select_autoescape(["html", "j2"]))

# spec 섹션 5의 단위 테스트 케이스를 데이터로 정의 (산출물에 자동 반영)
TEST_CASES = [
    {"id": "TC-001", "agent": "Bias Detector",
     "input": "다들 오른다고 해서 급하게 매수",
     "expected": 'bias_types: ["FOMO"], confidence >= 0.8'},
    {"id": "TC-002", "agent": "Devil's Advocate",
     "input": "실적 발표 전 선매수, 확실한 호재",
     "expected": "counter_arguments 1개 이상, weakness_score > 0.0"},
    {"id": "TC-003", "agent": "Market Contextor",
     "input": "52주 고점 대비 95% 가격에서 매수",
     "expected": 'market_alignment: "AGAINST"'},
    {"id": "TC-004", "agent": "Synthesizer",
     "input": "Agent1=[], Agent2.weakness=0.8",
     "expected": "충돌 플래그 True, 두 관점 모두 리포트 기재"},
    {"id": "TC-005", "agent": "전체 파이프라인",
     "input": "정상 매매 일지 입력",
     "expected": 'bias_score <= 2.0, risk_tag "LOGICAL"'},
]

REPRO_STEPS = [
    "NCP Server Start",
    "환경변수 주입 (API Keys, DB Connection)",
    "로컬 FastAPI 실행 (uvicorn trace.main:app)",
    "테스트 데이터 주입 (샘플 매매 일지 5건)",
    "POST /audit/{trade_id} 로 OMC 에이전트 실행 확인",
    "GET /reports 로 HTML/PDF 생성 확인",
    "NCP Server Stop",
]

def build_test_manual(env_info: dict) -> str:
    template = _env.get_template("test_manual.html.j2")
    return template.render(cases=TEST_CASES, repro=REPRO_STEPS, env=env_info)
```

```jinja
{# src/trace/reporting/templates/test_manual.html.j2 #}
<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8"><title>TRACE 테스트 매뉴얼</title>
<style>
  body { font-family:'Inter','Noto Sans KR',sans-serif; padding:40px;
         color:#1a1a1a; line-height:1.6; }
  h1 { letter-spacing:-0.02em; } h2 { margin-top:32px; }
  table { width:100%; border-collapse:collapse; margin-top:12px; }
  th,td { border:1px solid #ddd; padding:10px; text-align:left; font-size:14px; vertical-align:top; }
  th { background:#f5f5f5; }
  code { background:#f0f0f0; padding:2px 5px; border-radius:4px; }
  ol { margin-top:12px; }
</style>
</head>
<body>
  <h1>TRACE 테스트 매뉴얼</h1>

  <h2>1. 시스템 환경 명세</h2>
  <ul>
    {% for k, v in env.items() %}<li><strong>{{ k }}</strong>: {{ v }}</li>{% endfor %}
  </ul>

  <h2>2. OMC 에이전트 단위 테스트</h2>
  <table>
    <tr><th>TC</th><th>에이전트</th><th>입력</th><th>기대 출력</th></tr>
    {% for c in cases %}
    <tr><td>{{ c.id }}</td><td>{{ c.agent }}</td><td>{{ c.input }}</td><td><code>{{ c.expected }}</code></td></tr>
    {% endfor %}
  </table>

  <h2>3. 재현 절차 (Reproduction Steps)</h2>
  <ol>{% for step in repro %}<li>{{ step }}</li>{% endfor %}</ol>
</body>
</html>
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_reporting.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/trace/reporting/test_manual.py src/trace/reporting/templates/test_manual.html.j2 tests/test_reporting.py
git commit -m "feat: add auto-generated test manual"
```

---

### Task 8.2: 리포트 조회/다운로드 라우터 (routers/reports.py)

**Files:**
- Create: `src/trace/routers/reports.py`
- Modify: `src/trace/main.py`
- Test: `tests/test_reports_api.py`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# tests/test_reports_api.py
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from trace.main import app
from trace.db import Base, get_db
from trace.models import Trade, BiasAudit

def _client():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    TS = sessionmaker(bind=engine, future=True)
    s = TS()
    s.add(Trade(id=1, ticker="005930", trade_type="BUY", price=70000, quantity=10,
                traded_at=datetime(2026,5,1,tzinfo=timezone.utc),
                reason_memo="급매수", emotion_tag="FOMO"))
    s.add(BiasAudit(trade_id=1, bias_types=["FOMO"], bias_score=9.0,
                    agent_verdicts={"agent1":{"confidence":0.9},
                                    "agent2":{"weakness_score":0.8},
                                    "agent3":{"market_alignment":"AGAINST"}},
                    final_verdict="고위험 매매"))
    s.commit()
    def override():
        yield s
    app.dependency_overrides[get_db] = override
    return TestClient(app)

def test_get_dashboard_html():
    client = _client()
    resp = client.get("/reports/dashboard")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "TRACE" in resp.text
    assert "FOMO" in resp.text
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_reports_api.py -v`
Expected: FAIL — `/reports/dashboard` 없음

- [ ] **Step 3: reports.py 구현 + main 등록**

```python
# src/trace/routers/reports.py
from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from trace.db import get_db
from trace.models import Trade, BiasAudit
from trace.reporting.html_renderer import render_audit_report

router = APIRouter(prefix="/reports", tags=["reports"])

@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(db: Session = Depends(get_db)):
    rows = (db.query(BiasAudit, Trade)
              .join(Trade, BiasAudit.trade_id == Trade.id)
              .order_by(Trade.traded_at.desc()).all())
    audits = []
    for audit, trade in rows:
        audits.append({
            "ticker_label": f"종목 #{trade.id}",   # 대시보드에서도 라벨만 표시
            "traded_at": trade.traded_at.strftime("%Y-%m-%d"),
            "bias_types": audit.bias_types or [],
            "bias_score": float(audit.bias_score),
            "risk_tag": ("HIGH_RISK" if float(audit.bias_score) >= 8
                         else "LOGICAL" if float(audit.bias_score) <= 2
                         else "MODERATE"),
            "final_verdict": audit.final_verdict or "",
            "agent_verdicts": audit.agent_verdicts or {},
        })
    period = (f"{audits[-1]['traded_at']} ~ {audits[0]['traded_at']}"
              if audits else "데이터 없음")
    return render_audit_report(audits, period=period)
```

```python
# src/trace/main.py  (수정 — reports 라우터 추가)
from trace.routers import trades, audit, reports
app.include_router(reports.router)
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_reports_api.py -v`
Expected: PASS

- [ ] **Step 5: 전체 테스트 스위트 실행**

Run: `pytest -v`
Expected: 전체 PASS

- [ ] **Step 6: Commit**

```bash
git add src/trace/routers/reports.py src/trace/main.py tests/test_reports_api.py
git commit -m "feat: add dashboard report endpoint"
```

---

## Phase 9: NCP 배포 구성 & 재현 절차

### Task 9.1: PostgreSQL JSONB 분기 & 클라우드 DB 연결

**Files:**
- Modify: `src/trace/models.py`
- Create: `deploy/ncp-setup.md`

- [ ] **Step 1: JSON→JSONB 분기 추가 (PostgreSQL 배포 시 JSONB 사용)**

`models.py` 상단의 JSON import를 환경 분기로 교체:

```python
# src/trace/models.py  (상단 수정)
import os
from sqlalchemy import Column, Integer, String, Numeric, DateTime, Text, ForeignKey
from sqlalchemy.sql import func
from trace.db import Base

if os.getenv("DATABASE_URL", "").startswith("postgresql"):
    from sqlalchemy.dialects.postgresql import JSONB as JSONType
else:
    from sqlalchemy import JSON as JSONType
```

그리고 모델 내 모든 `Column(JSON)` → `Column(JSONType)` 로 교체.

- [ ] **Step 2: 전체 테스트로 회귀 없음 확인 (SQLite 경로 유지)**

Run: `pytest -v`
Expected: 전체 PASS (테스트는 SQLite → JSON 분기)

- [ ] **Step 3: NCP 배포 가이드 작성**

```markdown
# NCP 배포 가이드 (deploy/ncp-setup.md)

## 1. VPC & 2-Tier Subnet
- VPC 생성 (10.0.0.0/16)
- **Public Subnet** 생성 (10.0.1.0/24) → Internet Gateway 연결 (외부 통신 가능)
- **Private Subnet** 생성 (10.0.2.0/24) → Internet Gateway 미연결 (외부 차단)
- Route Table:
  - Public: 0.0.0.0/0 → Internet Gateway
  - Private: 로컬(VPC 내부) 라우트만 — 외부 라우트 없음

## 2. Cloud DB for PostgreSQL  (Private Subnet 배치)
- 2vCPU/2GB 인스턴스를 **Private Subnet (10.0.2.0/24)** 에 생성
- DB명 trace_cloud, 사용자 trace 생성
- ACG: NCP Server(Public)에서만 5432 인바운드 허용
- 인터넷에서 직접 접근 불가 → DB 보안 격리 (2-Tier 핵심)

## 3. Server (애플리케이션)  (Public Subnet 배치)
- Standard 2vCPU/4GB, Ubuntu 22.04, **Public Subnet (10.0.1.0/24)**
- Public IP 할당
- ACG: Load Balancer에서만 8000 인바운드 허용
- Private Subnet의 Cloud DB로는 아웃바운드 5432 허용
- 배포:
  git clone <repo> && cd project
  pip install -e .
  playwright install chromium
  export $(cat .env | xargs)
  uvicorn traceapp.main:app --host 0.0.0.0 --port 8000

## 4. Load Balancer  (Public Subnet)
- Application LB 생성, 대상: Server:8000, 헬스체크 /health

## 5. Object Storage
- 버킷 trace-reports 생성
- HTML/PDF 업로드용 ACCESS/SECRET 키 발급

## 6. CLOVA Studio
- HyperCLOVA X API Key, Gateway, Request ID 발급
- .env에 주입

## 네트워크 요약
| 자원 | Subnet | 외부 접근 |
|------|--------|----------|
| Load Balancer | Public (10.0.1.0/24) | O (공인 IP) |
| NCP Server | Public (10.0.1.0/24) | O (LB 경유) |
| Object Storage | (NCP 관리형) | O (키 인증) |
| Cloud DB | **Private (10.0.2.0/24)** | **X (Server만)** |
```

- [ ] **Step 4: Commit**

```bash
git add src/trace/models.py deploy/ncp-setup.md
git commit -m "feat: add PostgreSQL JSONB support and NCP deployment guide"
```

---

### Task 9.2: 시드 데이터 & 재현 스크립트

**Files:**
- Create: `tests/fixtures/sample_trades.json`
- Create: `deploy/reproduce.md`
- Create: `scripts/seed.py`

- [ ] **Step 1: 샘플 매매 일지 5건 작성**

```json
[
  {"ticker":"005930","trade_type":"BUY","price":70000,"quantity":10,"traded_at":"2026-05-02T09:30:00Z","reason_memo":"실적 발표 좋고 외인 순매수 지속, 분할 1차","emotion_tag":"CONFIDENT"},
  {"ticker":"000660","trade_type":"BUY","price":180000,"quantity":3,"traded_at":"2026-05-08T10:15:00Z","reason_memo":"다들 HBM 얘기하길래 놓칠까봐 급하게 풀매수","emotion_tag":"FOMO"},
  {"ticker":"035720","trade_type":"SELL","price":48000,"quantity":20,"traded_at":"2026-05-12T13:40:00Z","reason_memo":"-15% 더는 못 버티겠어서 손절","emotion_tag":"ANXIOUS"},
  {"ticker":"051910","trade_type":"BUY","price":420000,"quantity":1,"traded_at":"2026-05-19T11:00:00Z","reason_memo":"52주 신고가지만 무조건 더 간다","emotion_tag":"CONFIDENT"},
  {"ticker":"207940","trade_type":"BUY","price":810000,"quantity":1,"traded_at":"2026-05-26T14:20:00Z","reason_memo":"밸류에이션 부담되지만 장기 분할 2차","emotion_tag":"NEUTRAL"}
]
```

- [ ] **Step 2: 시드 스크립트 작성**

```python
# scripts/seed.py
import json
from pathlib import Path
from datetime import datetime
from trace.db import SessionLocal, Base, engine
from trace.models import Trade

def main():
    Base.metadata.create_all(engine)
    data = json.loads(Path("tests/fixtures/sample_trades.json").read_text(encoding="utf-8"))
    db = SessionLocal()
    for row in data:
        row["traded_at"] = datetime.fromisoformat(row["traded_at"].replace("Z", "+00:00"))
        db.add(Trade(**row))
    db.commit()
    print(f"seeded {len(data)} trades")

if __name__ == "__main__":
    main()
```

- [ ] **Step 3: 재현 절차 문서 작성**

```markdown
# 재현 절차 (deploy/reproduce.md)

## 로컬 빠른 재현 (데모용)
1. `pip install -e ".[dev]" && playwright install chromium`
2. `cp .env.example .env` 후 CLOVA/NAVER 키 입력 (pykrx는 키 불필요)
3. 로컬 PostgreSQL 기동 후 `python scripts/seed.py`
4. `uvicorn trace.main:app --reload`
5. 감사 실행: `for i in 1 2 3 4 5; do curl -X POST localhost:8000/audit/$i; done`
6. 대시보드 확인: 브라우저로 `localhost:8000/reports/dashboard`
7. 테스트 매뉴얼/PDF 생성 확인

## NCP 전체 재현 (평가용)
1. deploy/ncp-setup.md 따라 인프라 구성
2. Server에 배포 후 위 5~7단계 반복
3. 시연 종료 후 Server Stop (비용 종료)

## 전체 테스트 실행
`pytest -v`  → 전체 PASS 확인
```

- [ ] **Step 4: 시드 동작 확인 (로컬 PostgreSQL 필요)**

Run: `python scripts/seed.py`
Expected: `seeded 5 trades`

- [ ] **Step 5: Commit**

```bash
git add tests/fixtures/sample_trades.json scripts/seed.py deploy/reproduce.md
git commit -m "feat: add seed data and reproduction scripts"
```

---

## 최종 검증 체크리스트

- [ ] `pytest -v` 전체 PASS
- [ ] `uvicorn trace.main:app` 기동 후 `/health` 200 확인
- [ ] 시드 데이터 5건 주입 → `/audit/{1..5}` 실행 → bias_audits 5건 저장
- [ ] `/reports/dashboard` 에서 Artifacts 스타일 HTML 렌더링 확인
- [ ] PDF 생성 (`playwright install chromium` 후 실제 변환) 확인
- [ ] 테스트 매뉴얼 HTML/PDF 생성 확인
- [ ] NCP 배포: 2-Tier(Public: LB·Server·Object Storage / Private: Cloud DB) 연결 확인
- [ ] Cloud DB가 Private Subnet에서 인터넷 직접 접근 불가한지 확인
- [ ] 익명화 확인: 클라우드 전송 페이로드에 원본 ticker 미포함

---

## Spec ↔ Plan 커버리지 매핑

| Spec 섹션 | 구현 Task |
|-----------|-----------|
| 1. 시스템 개요 | Phase 0 전체 |
| 2. 데이터 모델/스키마 | Task 1.1~1.3 |
| 2. 익명화 페이로드 | Task 2.1 |
| 2. 외부 데이터 연동 (pykrx/NAVER/CLOVA) | Task 3.1~3.3 |
| 3. OMC 4-에이전트 | Task 4.1~4.3 |
| 3. 투표 공식 / 충돌 해소 | Task 4.3~4.4 |
| 3. 병렬화 전략 | Task 4.5 |
| 4. NCP 아키텍처 | Task 9.1 |
| 4. 보안 (해시/SG) | Task 2.1, 9.1 |
| 5. HTML 대시보드 | Task 6.1, 8.2 |
| 5. PDF 리포트 | Task 7.1 |
| 5. 테스트 매뉴얼 | Task 8.1 |
| 5. 자동 생성 트리거 | Task 8.2 (조회 시 렌더), 9.1 (Cloud Functions는 배포 가이드) |
