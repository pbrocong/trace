from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from traceapp import models  # noqa: F401 — registers ORM classes on Base.metadata
from traceapp.routers import trades, audit, reports, tickers

app = FastAPI(title="TRACE", version="0.1.0")
app.include_router(trades.router)
app.include_router(audit.router)
app.include_router(reports.router)
app.include_router(tickers.router)

_APP_PAGE = (Path(__file__).parent / "reporting" / "templates" / "app.html").read_text(encoding="utf-8")


@app.get("/", response_class=HTMLResponse)
def index():
    """사용자용 입력 화면: 매매 입력 → 분석 → 결과 표시."""
    return _APP_PAGE


@app.get("/health")
def healthcheck():
    return {"status": "ok"}
