from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from traceapp.db import get_db
from traceapp.models import Trade, BiasAudit
from traceapp.reporting.html_renderer import render_audit_report

router = APIRouter(prefix="/reports", tags=["reports"])

@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(db: Session = Depends(get_db)):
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
    period = (f"{audits[-1]['traded_at']} ~ {audits[0]['traded_at']}"
              if audits else "데이터 없음")
    return render_audit_report(audits, period=period)
