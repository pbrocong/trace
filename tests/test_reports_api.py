from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from traceapp.main import app
from traceapp.db import Base, get_db
from traceapp.models import Trade, BiasAudit

def _client():
    engine = create_engine("sqlite:///:memory:", future=True,
                           poolclass=StaticPool, connect_args={"check_same_thread": False})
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
