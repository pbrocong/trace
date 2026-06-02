from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from traceapp.db import get_db
from traceapp.config import get_settings
from traceapp.models import Trade, BiasAudit, MarketCache
from traceapp.anonymize import build_payload, redact_result
from traceapp.agents.orchestrator import AuditOrchestrator
from traceapp.agents.news_analyzer import NewsAnalyzer
from traceapp.clients.clova import ClovaClient
from traceapp.clients.krx import KrxMarketProvider
from traceapp.clients.naver_news import NaverNewsClient

router = APIRouter(prefix="/audit", tags=["audit"])

def get_orchestrator() -> AuditOrchestrator:
    s = get_settings()
    clova = ClovaClient(s.clova_api_key, s.clova_api_gateway, s.clova_request_id)
    return AuditOrchestrator(clova)

def get_market_provider() -> KrxMarketProvider:
    return KrxMarketProvider()

def get_news_analyzer() -> NewsAnalyzer | None:
    s = get_settings()
    if not (s.naver_client_id and s.naver_client_secret and s.clova_api_key):
        return None  # 뉴스 키 미설정 시 뉴스 단계 건너뜀 (graceful)
    naver = NaverNewsClient(s.naver_client_id, s.naver_client_secret)
    clova = ClovaClient(s.clova_api_key, s.clova_api_gateway, s.clova_request_id)
    return NewsAnalyzer(naver, clova)

@router.post("/{trade_id}", status_code=status.HTTP_201_CREATED)
async def run_audit(trade_id: int, db: Session = Depends(get_db),
                    orch: AuditOrchestrator = Depends(get_orchestrator),
                    market: KrxMarketProvider = Depends(get_market_provider),
                    news: NewsAnalyzer | None = Depends(get_news_analyzer)):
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

    news_ctx = None
    redact_terms: list[str] = []
    if news is not None:
        try:
            name = market.ticker_name(trade.ticker) or trade.ticker
            news_ctx = await news.analyze(name) or None
            if news_ctx:
                # 뉴스가 실제로 붙은 경우에만 실제 종목명/티커가 결과 텍스트에 섞일 수 있음
                redact_terms = [name, trade.ticker]
        except Exception:
            news_ctx = None  # graceful: 뉴스 없이 시세만으로 맥락 분석

    result = await orch.audit(
        reason_memo=payload["reason_memo"],
        emotion_tag=payload["emotion_tag"],
        trade_type=trade.trade_type,
        market_ctx=payload["market_ctx"],
        news_ctx=news_ctx,
    )

    if redact_terms:
        # 영속화 전 익명화: 뉴스 경유로 들어온 실제 종목명을 제거해 trade_hash 익명화 유지
        result = redact_result(result, redact_terms)

    audit = BiasAudit(
        trade_id=trade.id,
        bias_types=result["bias_types"],
        bias_score=result["bias_score"],
        # PRIVACY: result is run through redact_result() above when news ran,
        # stripping the real company name/ticker from agent_verdicts and the
        # verdict text so the persisted (and cloud-uploadable) bias_audits row
        # stays consistent with the SHA-256 trade_hash. Residual indirect
        # signals in news content are out of scope (see spec §익명화).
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
