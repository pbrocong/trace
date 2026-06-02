from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from traceapp.main import app
from traceapp.db import Base, get_db

def _client_with_db():
    engine = create_engine(
        "sqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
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
