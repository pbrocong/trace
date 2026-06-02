from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from traceapp.main import app
from traceapp.db import Base, get_db
from traceapp.models import Trade
from traceapp.routers.audit import get_orchestrator, get_market_provider, get_news_analyzer

class FakeOrch:
    async def audit(self, **kwargs):
        return {
            "bias_score": 9.0, "bias_types": ["FOMO"], "risk_tag": "HIGH_RISK",
            "final_verdict": "고위험", "improvement_memo": "분할매수",
            "conflict": False,
            "agent_verdicts": {"agent1": {}, "agent2": {}, "agent3": {}},
        }

def _client():
    engine = create_engine("sqlite:///:memory:", future=True,
                           poolclass=StaticPool, connect_args={"check_same_thread": False})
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
    app.dependency_overrides[get_market_provider] = lambda: _EmptyMarket()
    app.dependency_overrides[get_news_analyzer] = lambda: None
    return TestClient(app), session


class _EmptyMarket:
    def current_context(self, ticker, entry_price=None):
        return {}
    def ticker_name(self, ticker):
        return None

def test_run_audit_persists_result():
    client, session = _client()
    resp = client.post("/audit/1")
    assert resp.status_code == 201
    body = resp.json()
    assert body["bias_score"] == 9.0
    assert body["bias_types"] == ["FOMO"]
    from traceapp.models import BiasAudit
    saved = session.query(BiasAudit).filter_by(trade_id=1).first()
    assert saved is not None
    assert float(saved.bias_score) == 9.0
    assert saved.improvement_memo == "분할매수"
    assert saved.conflict is False

class FakeMarket:
    def current_context(self, ticker, entry_price=None):
        return {"current_price": 90000.0, "high_52w": 95000.0, "low_52w": 50000.0,
                "volume_ratio": 1.4, "price_vs_52w_high": 0.947, "as_of": "2026-06-02",
                "entry_price": entry_price, "return_pct": 28.57}

def test_audit_feeds_realtime_market_with_return_to_orchestrator():
    from datetime import datetime, timezone
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from traceapp.main import app
    from traceapp.db import Base, get_db
    from traceapp.models import Trade
    engine = create_engine("sqlite:///:memory:", future=True, poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    TS = sessionmaker(bind=engine, future=True)
    session = TS()
    session.add(Trade(id=1, ticker="005930", trade_type="BUY", price=70000, quantity=10,
                      traded_at=datetime(2026,5,1,tzinfo=timezone.utc), reason_memo="x", emotion_tag="FOMO"))
    session.commit()
    captured = {}
    class CapOrch:
        async def audit(self, **kw):
            captured.update(kw)
            return {"bias_score":1.0,"bias_types":[],"risk_tag":"LOGICAL","final_verdict":"v",
                    "improvement_memo":"m","conflict":False,
                    "agent_verdicts":{"agent1":{},"agent2":{},"agent3":{}}}
    def override_db():
        yield session
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_orchestrator] = lambda: CapOrch()
    app.dependency_overrides[get_market_provider] = lambda: FakeMarket()
    app.dependency_overrides[get_news_analyzer] = lambda: None
    client = TestClient(app)
    resp = client.post("/audit/1")
    assert resp.status_code == 201
    # 실시간 시세 + 진입가 대비 수익률이 시장 에이전트로 전달된다
    assert captured["market_ctx"]["price_vs_52w_high"] == 0.947
    assert captured["market_ctx"]["return_pct"] == 28.57
    # 응답에 사용자용 시세/종목 정보가 포함된다
    body = resp.json()
    assert body["market"]["current_price"] == 90000.0
    assert body["company"] == "삼성전자"


class FakeNews:
    async def analyze(self, query, display=5):
        return {"news_summary": "악재 보도", "sentiment_score": -0.6,
                "sentiment_label": "NEGATIVE", "article_count": 3}

def test_audit_wires_news_ctx_into_orchestrator():
    from datetime import datetime, timezone
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from traceapp.main import app
    from traceapp.db import Base, get_db
    from traceapp.models import Trade
    engine = create_engine("sqlite:///:memory:", future=True, poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    TS = sessionmaker(bind=engine, future=True)
    session = TS()
    session.add(Trade(id=1, ticker="005930", trade_type="BUY", price=70000, quantity=10,
                      traded_at=datetime(2026,5,1,tzinfo=timezone.utc), reason_memo="x", emotion_tag="FOMO"))
    session.commit()
    captured = {}
    class CapOrch:
        async def audit(self, **kw):
            captured.update(kw)
            return {"bias_score":1.0,"bias_types":[],"risk_tag":"LOGICAL","final_verdict":"v",
                    "improvement_memo":"m","conflict":False,
                    "agent_verdicts":{"agent1":{},"agent2":{},"agent3":{}}}
    class NameMarket:
        def ticker_name(self, ticker): return "삼성전자"
        def current_context(self, ticker, entry_price=None): return {}
    def override_db():
        yield session
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_orchestrator] = lambda: CapOrch()
    app.dependency_overrides[get_market_provider] = lambda: NameMarket()
    app.dependency_overrides[get_news_analyzer] = lambda: FakeNews()
    client = TestClient(app)
    resp = client.post("/audit/1")
    assert resp.status_code == 201
    assert captured["news_ctx"]["sentiment_label"] == "NEGATIVE"
    assert captured["news_ctx"]["sentiment_score"] == -0.6


def test_audit_redacts_company_name_when_news_runs():
    from datetime import datetime, timezone
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from traceapp.main import app
    from traceapp.db import Base, get_db
    from traceapp.models import Trade, BiasAudit
    engine = create_engine("sqlite:///:memory:", future=True, poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    TS = sessionmaker(bind=engine, future=True)
    session = TS()
    session.add(Trade(id=1, ticker="005930", trade_type="BUY", price=70000, quantity=10,
                      traded_at=datetime(2026,5,1,tzinfo=timezone.utc), reason_memo="x", emotion_tag="FOMO"))
    session.commit()
    class LeakyOrch:
        async def audit(self, **kw):
            return {"bias_score":6.0,"bias_types":["FOMO"],"risk_tag":"MODERATE",
                    "final_verdict":"삼성전자 매수 위험","improvement_memo":"005930 비중 축소",
                    "conflict":False,
                    "agent_verdicts":{"agent1":{},"agent2":{},
                                      "agent3":{"market_alignment":"WITH",
                                                "context_summary":"삼성전자 긍정 뉴스"}}}
    class NameMarket:
        def ticker_name(self, ticker): return "삼성전자"
        def current_context(self, ticker, entry_price=None): return {}
    def override_db():
        yield session
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_orchestrator] = lambda: LeakyOrch()
    app.dependency_overrides[get_market_provider] = lambda: NameMarket()
    app.dependency_overrides[get_news_analyzer] = lambda: FakeNews()
    client = TestClient(app)
    resp = client.post("/audit/1")
    assert resp.status_code == 201
    saved = session.query(BiasAudit).filter_by(trade_id=1).first()
    assert "삼성전자" not in saved.final_verdict
    assert "005930" not in saved.improvement_memo
    assert "삼성전자" not in saved.agent_verdicts["agent3"]["context_summary"]
    assert "[종목]" in saved.agent_verdicts["agent3"]["context_summary"]
