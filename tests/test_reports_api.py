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


async def _fake_pdf(html, path):
    # stand in for Playwright so the API can be tested without Chromium
    with open(path, "wb") as f:
        f.write(b"%PDF-1.4 fake-render")
    return path


def test_get_report_pdf(monkeypatch):
    client = _client()
    monkeypatch.setattr("traceapp.routers.reports.html_to_pdf", _fake_pdf)
    resp = client.get("/reports/pdf")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")
    assert "attachment" in resp.headers.get("content-disposition", "")


def test_get_test_manual_html():
    client = _client()
    resp = client.get("/reports/test-manual")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "TC-001" in resp.text
    assert "재현 절차" in resp.text


def test_get_test_manual_pdf(monkeypatch):
    client = _client()
    monkeypatch.setattr("traceapp.routers.reports.html_to_pdf", _fake_pdf)
    resp = client.get("/reports/test-manual/pdf")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")
