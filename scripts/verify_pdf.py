"""PDF 생성 검증 (일회성): 기존 live_e2e.db의 감사 데이터로
/reports/pdf 와 /reports/test-manual/pdf 를 실제 렌더해 유효성 확인.
"""
import sys
from pathlib import Path

sys.path.insert(0, "src")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from traceapp.main import app
from traceapp.db import get_db

engine = create_engine("sqlite:///./live_e2e.db", future=True)
session = sessionmaker(bind=engine, future=True)()


def override_db():
    yield session


app.dependency_overrides[get_db] = override_db
client = TestClient(app)


def check(path: str, out: str) -> None:
    r = client.get(path)
    ct = r.headers.get("content-type", "")
    body = r.content
    Path(out).write_bytes(body)
    is_pdf = body[:5] == b"%PDF-"
    pages = body.count(b"/Type /Page") + body.count(b"/Type/Page")
    print(f"{path}: HTTP {r.status_code} | ct={ct} | {len(body)} bytes "
          f"| magic={'%PDF' if is_pdf else body[:8]!r} | page-ish markers={pages} | -> {out}")
    assert r.status_code == 200, f"{path} status {r.status_code}"
    assert is_pdf, f"{path} not a PDF (header={body[:8]!r})"
    assert len(body) > 1000, f"{path} suspiciously small ({len(body)} bytes)"


check("/reports/pdf", "trace_audit_report.pdf")
check("/reports/test-manual/pdf", "trace_test_manual.pdf")
print("OK: both PDFs generated and validated")
