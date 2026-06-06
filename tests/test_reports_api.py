from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from traceapp.main import app
from traceapp.db import Base, get_db
from traceapp.models import Trade, BiasAudit
from traceapp.routers.reports import get_market_provider, _aggregate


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


def _audit(bias_types, score=5.0):
    # _aggregate가 참조하는 키만 채운 최소 dict (시세 없음 → cost/valuation 스킵)
    return {"bias_types": bias_types, "bias_score": score,
            "entry_price": 0.0, "quantity": 0, "current_price": None,
            "risk_tag": "MODERATE"}


def test_aggregate_bias_pattern_counts_and_order():
    audits = [
        _audit(["FOMO", "추격매수"]),
        _audit(["FOMO"]),
        _audit(["확증 편향", "FOMO"]),
    ]
    pattern = _aggregate(audits)["bias_pattern"]
    counts = {p["type"]: p["count"] for p in pattern}
    assert counts == {"FOMO": 3, "추격매수": 1, "확증 편향": 1}
    # 최다 빈도가 맨 앞, ratio는 max 기준 정규화(FOMO 3 → 1.0)
    assert pattern[0]["type"] == "FOMO"
    assert pattern[0]["count"] == 3 and pattern[0]["ratio"] == 1.0
    # 동점(count=1)은 type 유니코드 오름차순 → 결정적
    tied = [p["type"] for p in pattern if p["count"] == 1]
    assert tied == sorted(tied)


def test_aggregate_bias_pattern_empty_when_no_bias():
    assert _aggregate([_audit([])])["bias_pattern"] == []
    assert _aggregate([])["bias_pattern"] == []


def test_dashboard_shows_bias_pattern_card():
    client, _ = _client()
    resp = client.get("/reports/dashboard")
    assert "내 편향 패턴" in resp.text
    assert "1회" in resp.text          # FOMO 1건 → "1회"
    assert "bp-bar" in resp.text       # 막대 요소 렌더 확인
    assert "width: 100%" in resp.text  # FOMO ratio 1.0 → 100% 막대 폭
