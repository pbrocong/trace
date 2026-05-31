from fastapi import FastAPI
from traceapp import models  # noqa: F401 — registers ORM classes on Base.metadata
from traceapp.routers import trades, audit, reports

app = FastAPI(title="TRACE", version="0.1.0")
app.include_router(trades.router)
app.include_router(audit.router)
app.include_router(reports.router)

@app.get("/health")
def healthcheck():
    return {"status": "ok"}
