from fastapi.testclient import TestClient
from traceapp.main import app

def test_healthcheck():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
