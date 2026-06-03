from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from traceapp.main import app
from traceapp.db import Base, get_db
from traceapp.models import Trade, BiasAudit
from traceapp.routers.reports import get_market_provider


class _FakeMarket:
    def latest_price(self, ticker, today=None):
        return 90000.0   # 진입가 70000 대비 +28.57% (네트워크 없이 결정적)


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
    app.dependency_overrides[get_market_provider] = lambda: _FakeMarket()
    return TestClient(app), s

def test_get_dashboard_html():
    client, _ = _client()
    resp = client.get("/reports/dashboard")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "TRACE" in resp.text
    assert "FOMO" in resp.text
    assert "삼성전자" in resp.text       # 실제 종목명
    assert "+28.57%" in resp.text       # 전체 수익률 집계


def test_reset_clears_reports():
    client, session = _client()
    assert session.query(BiasAudit).count() == 1
    resp = client.post("/reports/reset")
    assert resp.status_code == 200
    assert resp.json()["status"] == "reset"
    assert session.query(BiasAudit).count() == 0
    assert session.query(Trade).count() == 0
    # 초기화 후 대시보드는 빈 상태 안내
    dash = client.get("/reports/dashboard")
    assert "아직 감사한 매매가 없어요" in dash.text


async def _fake_pdf(html, path):
    # stand in for Playwright so the API can be tested without Chromium
    with open(path, "wb") as f:
        f.write(b"%PDF-1.4 fake-render")
    return path


def test_get_report_pdf(monkeypatch):
    client, _ = _client()
    monkeypatch.setattr("traceapp.routers.reports.html_to_pdf", _fake_pdf)
    resp = client.get("/reports/pdf")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")
    assert "attachment" in resp.headers.get("content-disposition", "")


def test_get_test_manual_html():
    client, _ = _client()
    resp = client.get("/reports/test-manual")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "TC-001" in resp.text
    assert "재현 절차" in resp.text


def test_get_test_manual_pdf(monkeypatch):
    client, _ = _client()
    monkeypatch.setattr("traceapp.routers.reports.html_to_pdf", _fake_pdf)
    resp = client.get("/reports/test-manual/pdf")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")
