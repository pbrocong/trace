import os
import sys
import tempfile
from collections import Counter
from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse, FileResponse
from starlette.background import BackgroundTask
from sqlalchemy.orm import Session
from traceapp.db import get_db
from traceapp.models import Trade, BiasAudit
from traceapp.clients import ticker_directory
from traceapp.clients.krx import KrxMarketProvider
from traceapp.reporting.html_renderer import render_audit_report
from traceapp.reporting.pdf_renderer import html_to_pdf
from traceapp.reporting.test_manual import build_test_manual

router = APIRouter(prefix="/reports", tags=["reports"])


def get_market_provider() -> KrxMarketProvider:
    return KrxMarketProvider()


def _risk_tag(score: float) -> str:
    return "HIGH_RISK" if score >= 8 else "LOGICAL" if score <= 2 else "MODERATE"


def _collect_audits(db: Session, market: KrxMarketProvider) -> list[dict]:
    rows = (db.query(BiasAudit, Trade)
              .join(Trade, BiasAudit.trade_id == Trade.id)
              .order_by(Trade.traded_at.desc()).all())
    price_cache: dict[str, float | None] = {}
    audits = []
    for audit, trade in rows:
        code = trade.ticker
        if code not in price_cache:
            try:
                price_cache[code] = market.latest_price(code)
            except Exception:
                price_cache[code] = None
        cur = price_cache[code]
        entry = float(trade.price)
        ret = round((cur - entry) / entry * 100, 2) if (cur and entry) else None
        score = float(audit.bias_score)
        audits.append({
            "company": ticker_directory.name_of(code) or code,
            "ticker": code,
            "traded_at": trade.traded_at.strftime("%Y-%m-%d"),
            "trade_type": trade.trade_type,
            "quantity": trade.quantity,
            "entry_price": entry,
            "current_price": cur,
            "return_pct": ret,
            "bias_types": audit.bias_types or [],
            "bias_score": score,
            "risk_tag": _risk_tag(score),
            "final_verdict": audit.final_verdict or "",
            "improvement_memo": audit.improvement_memo or "",
            "conflict": bool(audit.conflict),
            "agent_verdicts": audit.agent_verdicts or {},
        })
    return audits


def _aggregate(audits: list[dict]) -> dict:
    total = len(audits)
    avg_score = round(sum(a["bias_score"] for a in audits) / total, 1) if total else 0
    cost = sum(a["entry_price"] * a["quantity"] for a in audits if a["current_price"])
    valuation = sum(a["current_price"] * a["quantity"] for a in audits if a["current_price"])
    total_return = round((valuation - cost) / cost * 100, 2) if cost else None

    counter: Counter[str] = Counter()
    for a in audits:
        counter.update(a.get("bias_types") or [])
    max_count = max(counter.values(), default=0)
    bias_pattern = [
        {"type": t, "count": c, "ratio": (c / max_count) if max_count else 0.0}
        for t, c in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))
    ]

    return {
        "total": total,
        "avg_score": avg_score,
        "high_risk": sum(1 for a in audits if a["risk_tag"] == "HIGH_RISK"),
        "priced": sum(1 for a in audits if a["current_price"]),
        "total_return_pct": total_return,
        "total_pl": round(valuation - cost) if cost else None,
        "valuation": round(valuation) if cost else None,
        "cost": round(cost) if cost else None,
        "bias_pattern": bias_pattern,
    }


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
def dashboard(db: Session = Depends(get_db),
              market: KrxMarketProvider = Depends(get_market_provider)):
    audits = _collect_audits(db, market)
    return render_audit_report(audits, period=_period(audits), stats=_aggregate(audits))


@router.post("/reset")
def reset_reports(db: Session = Depends(get_db)):
    """누적 리포트 초기화: 모든 매매일지와 감사 결과 삭제."""
    audits = db.query(BiasAudit).delete()
    trades = db.query(Trade).delete()
    db.commit()
    return {"status": "reset", "deleted_audits": audits, "deleted_trades": trades}


@router.get("/pdf")
async def report_pdf(db: Session = Depends(get_db),
                     market: KrxMarketProvider = Depends(get_market_provider)):
    audits = _collect_audits(db, market)
    html = render_audit_report(audits, period=_period(audits), stats=_aggregate(audits))
    return await _pdf_response(html, "trace_audit_report.pdf")


@router.get("/test-manual", response_class=HTMLResponse)
def test_manual():
    return build_test_manual(env_info=_env_info())


@router.get("/test-manual/pdf")
async def test_manual_pdf():
    html = build_test_manual(env_info=_env_info())
    return await _pdf_response(html, "trace_test_manual.pdf")
