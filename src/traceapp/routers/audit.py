from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from traceapp.db import get_db
from traceapp.config import get_settings
from traceapp.models import Trade, BiasAudit, MarketCache
from traceapp.anonymize import build_payload
from traceapp.agents.orchestrator import AuditOrchestrator
from traceapp.clients.clova import ClovaClient

router = APIRouter(prefix="/audit", tags=["audit"])

def get_orchestrator() -> AuditOrchestrator:
    s = get_settings()
    clova = ClovaClient(s.clova_api_key, s.clova_api_gateway, s.clova_request_id)
    return AuditOrchestrator(clova)

@router.post("/{trade_id}", status_code=status.HTTP_201_CREATED)
async def run_audit(trade_id: int, db: Session = Depends(get_db),
                    orch: AuditOrchestrator = Depends(get_orchestrator)):
    trade = db.get(Trade, trade_id)
    if trade is None:
        raise HTTPException(404, "trade not found")

    cache = db.get(MarketCache, trade.ticker)
    market_ctx = {}
    if cache and cache.high_52w:
        market_ctx = {
            "price_vs_52w_high": float(cache.current_price) / float(cache.high_52w),
            "volume_ratio": float(cache.volume_ratio or 0),
        }
    payload = build_payload(trade, market_ctx)

    result = await orch.audit(
        reason_memo=payload["reason_memo"],
        emotion_tag=payload["emotion_tag"],
        trade_type=trade.trade_type,
        market_ctx=payload["market_ctx"],
    )

    audit = BiasAudit(
        trade_id=trade.id,
        bias_types=result["bias_types"],
        bias_score=result["bias_score"],
        agent_verdicts=result["agent_verdicts"],
        final_verdict=result["final_verdict"],
    )
    db.add(audit)
    db.commit()
    return result
