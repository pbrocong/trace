import json
from pathlib import Path
from datetime import datetime
from traceapp.db import SessionLocal, Base, engine
from traceapp.models import Trade

def main():
    Base.metadata.create_all(engine)
    data = json.loads(Path("tests/fixtures/sample_trades.json").read_text(encoding="utf-8"))
    db = SessionLocal()
    for row in data:
        row["traded_at"] = datetime.fromisoformat(row["traded_at"].replace("Z", "+00:00"))
        db.add(Trade(**row))
    db.commit()
    print(f"seeded {len(data)} trades")

if __name__ == "__main__":
    main()
