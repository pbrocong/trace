from fastapi.testclient import TestClient
from traceapp.main import app

def test_healthcheck():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_index_serves_input_form():
    client = TestClient(app)
    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    body = resp.text
    # 사용자 입력 UI가 서빙되는지 — 폼 핵심 요소 확인
    assert "TRACE" in body
    assert 'id="company"' in body      # 종목명 입력(자동완성)
    assert 'id="trade_type"' in body
    assert "분석하기" in body
