"""라이브 E2E 검증 (일회성): SQLite 영속화 + 실 CLOVA/KRX/NAVER.
.env 변경 없이 이 프로세스 내에서만 DB를 SQLite로 사용한다.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, "src")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from traceapp.main import app
from traceapp.db import Base, get_db
from traceapp.models import Trade

engine = create_engine("sqlite:///./live_e2e.db", future=True)
Base.metadata.create_all(engine)
TS = sessionmaker(bind=engine, future=True)
session = TS()

# seed 5건
data = json.loads(Path("tests/fixtures/sample_trades.json").read_text(encoding="utf-8"))
if session.query(Trade).count() == 0:
    for row in data:
        row["traded_at"] = datetime.fromisoformat(row["traded_at"].replace("Z", "+00:00"))
        session.add(Trade(**row))
    session.commit()
print(f"seeded {session.query(Trade).count()} trades")


def override_db():
    yield session


app.dependency_overrides[get_db] = override_db
client = TestClient(app)

assert client.get("/health").json() == {"status": "ok"}
print("health: OK")

for tid in range(1, 6):
    r = client.post(f"/audit/{tid}")
    if r.status_code != 201:
        print(f"audit {tid}: HTTP {r.status_code} {r.text[:200]}")
        continue
    b = r.json()
    print(f"audit {tid}: score={b['bias_score']} risk={b.get('risk_tag')} "
          f"bias={b['bias_types']} verdict={b['final_verdict'][:50]!r}")

dash = client.get("/reports/dashboard")
print(f"dashboard: HTTP {dash.status_code} len={len(dash.text)} "
      f"has_TRACE={'TRACE' in dash.text}")
Path("live_dashboard.html").write_text(dash.text, encoding="utf-8")
print("wrote live_dashboard.html")
