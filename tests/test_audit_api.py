from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from traceapp.main import app
from traceapp.db import Base, get_db
from traceapp.models import Trade
from traceapp.routers.audit import get_orchestrator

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
    return TestClient(app), session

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
