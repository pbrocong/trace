from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from traceapp.db import get_db
from traceapp.config import get_settings
from traceapp.models import Trade, BiasAudit
from traceapp.anonymize import build_payload, redact_result
from traceapp.agents.orchestrator import AuditOrchestrator
from traceapp.agents.news_analyzer import NewsAnalyzer
from traceapp.clients.clova import ClovaClient
from traceapp.clients.krx import KrxMarketProvider
from traceapp.clients.naver_news import NaverNewsClient
from traceapp.clients import ticker_directory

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

    # 실시간(최신 거래일) 시세 + 진입가 대비 수익률.
    # 과거: end=매매일 기준이라 '매매 당시' 가격만 봤음 → 현재가/손익 미반영.
    entry_price = float(trade.price)
    market_ctx = {}
    try:
        market_ctx = market.current_context(trade.ticker, entry_price=entry_price) or {}
    except Exception:
        market_ctx = {}  # graceful: 시세 없이 텍스트 편향만 분석 (spec fallback)

    payload = build_payload(trade, market_ctx)

    news_ctx = None
    company = ticker_directory.name_of(trade.ticker) or trade.ticker
    redact_terms: list[str] = []
    if news is not None:
        try:
            name = market.ticker_name(trade.ticker) or company
            company = name
            news_ctx = await news.analyze(name) or None
            if news_ctx:
                # 뉴스 경유로 실제 종목명/티커가 결과 텍스트에 섞일 수 있음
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

    # 영속화: 익명화(클라우드 일관성) — 뉴스 경유로 들어온 실제 종목명을
    # 제거해 SHA-256 trade_hash 익명화를 유지한다.
    persisted = redact_result(result, redact_terms) if redact_terms else result
    audit = BiasAudit(
        trade_id=trade.id,
        bias_types=persisted["bias_types"],
        bias_score=persisted["bias_score"],
        agent_verdicts=persisted["agent_verdicts"],
        final_verdict=persisted["final_verdict"],
        improvement_memo=persisted.get("improvement_memo", ""),
        conflict=persisted.get("conflict", False),
    )
    db.add(audit)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    # 사용자 응답: 본인 매매이므로 실명 + 실시간 시세 + 뉴스를 그대로 표시.
    rich = dict(result)
    rich["ticker"] = trade.ticker
    rich["company"] = company
    rich["market"] = market_ctx
    rich["news"] = news_ctx
    return rich
