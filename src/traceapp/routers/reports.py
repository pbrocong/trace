import os
import sys
import tempfile
from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse, FileResponse
from starlette.background import BackgroundTask
from sqlalchemy.orm import Session
from traceapp.db import get_db
from traceapp.models import Trade, BiasAudit
from traceapp.reporting.html_renderer import render_audit_report
from traceapp.reporting.pdf_renderer import html_to_pdf
from traceapp.reporting.test_manual import build_test_manual

router = APIRouter(prefix="/reports", tags=["reports"])


def _collect_audits(db: Session) -> list[dict]:
    rows = (db.query(BiasAudit, Trade)
              .join(Trade, BiasAudit.trade_id == Trade.id)
              .order_by(Trade.traded_at.desc()).all())
    audits = []
    for audit, trade in rows:
        audits.append({
            "ticker_label": f"종목 #{trade.id}",
            "traded_at": trade.traded_at.strftime("%Y-%m-%d"),
            "bias_types": audit.bias_types or [],
            "bias_score": float(audit.bias_score),
            "risk_tag": ("HIGH_RISK" if float(audit.bias_score) >= 8
                         else "LOGICAL" if float(audit.bias_score) <= 2
                         else "MODERATE"),
            "final_verdict": audit.final_verdict or "",
            "improvement_memo": audit.improvement_memo or "",
            "conflict": bool(audit.conflict),
            "agent_verdicts": audit.agent_verdicts or {},
        })
    return audits


def _period(audits: list[dict]) -> str:
    return (f"{audits[-1]['traded_at']} ~ {audits[0]['traded_at']}"
            if audits else "데이터 없음")


def _env_info() -> dict:
    return {"python": sys.version.split()[0], "app": "TRACE 0.1.0"}


async def _pdf_response(html: str, filename: str) -> FileResponse:
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    tmp.close()
    await html_to_pdf(html, tmp.name)
    return FileResponse(tmp.name, media_type="application/pdf", filename=filename,
                        background=BackgroundTask(os.remove, tmp.name))


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(db: Session = Depends(get_db)):
    audits = _collect_audits(db)
    return render_audit_report(audits, period=_period(audits))


@router.get("/pdf")
async def report_pdf(db: Session = Depends(get_db)):
    audits = _collect_audits(db)
    html = render_audit_report(audits, period=_period(audits))
    return await _pdf_response(html, "trace_audit_report.pdf")


@router.get("/test-manual", response_class=HTMLResponse)
def test_manual():
    return build_test_manual(env_info=_env_info())


@router.get("/test-manual/pdf")
async def test_manual_pdf():
    html = build_test_manual(env_info=_env_info())
    return await _pdf_response(html, "trace_test_manual.pdf")
