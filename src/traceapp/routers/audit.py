from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from traceapp.db import get_db
from traceapp.config import get_settings
from traceapp.models import Trade, BiasAudit, MarketCache
from traceapp.anonymize import build_payload
from traceapp.agents.orchestrator import AuditOrchestrator
from traceapp.clients.clova import ClovaClient
from traceapp.clients.krx import KrxMarketProvider

router = APIRouter(prefix="/audit", tags=["audit"])

def get_orchestrator() -> AuditOrchestrator:
    s = get_settings()
    clova = ClovaClient(s.clova_api_key, s.clova_api_gateway, s.clova_request_id)
    return AuditOrchestrator(clova)

def get_market_provider() -> KrxMarketProvider:
    return KrxMarketProvider()

@router.post("/{trade_id}", status_code=status.HTTP_201_CREATED)
async def run_audit(trade_id: int, db: Session = Depends(get_db),
                    orch: AuditOrchestrator = Depends(get_orchestrator),
                    market: KrxMarketProvider = Depends(get_market_provider)):
    trade = db.get(Trade, trade_id)
    if trade is None:
        raise HTTPException(404, "trade not found")

    market_ctx = {}
    cache = db.get(MarketCache, trade.ticker)
    if cache and cache.high_52w:
        market_ctx = {
            "price_vs_52w_high": float(cache.current_price) / float(cache.high_52w),
            "volume_ratio": float(cache.volume_ratio or 0),
        }
    else:
        try:
            start = (trade.traded_at - timedelta(days=365)).strftime("%Y%m%d")
            end = trade.traded_at.strftime("%Y%m%d")
            quote = market.fetch_quote(trade.ticker, start=start, end=end)
            if quote:
                market_ctx = {
                    "price_vs_52w_high": quote["price_vs_52w_high"],
                    "volume_ratio": quote["volume_ratio"],
                }
                db.merge(MarketCache(
                    ticker=trade.ticker,
                    current_price=quote["current_price"],
                    high_52w=quote["high_52w"],
                    low_52w=quote["low_52w"],
                    volume_ratio=quote["volume_ratio"],
                ))
                db.commit()
        except Exception:
            market_ctx = {}  # graceful: 시세 없이 텍스트 편향만 분석 (spec fallback)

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
        improvement_memo=result.get("improvement_memo", ""),
        conflict=result.get("conflict", False),
    )
    db.add(audit)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    return result
