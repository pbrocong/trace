import hashlib

def build_payload(trade, market_ctx: dict) -> dict:
    raw = f"{trade.ticker}{trade.traded_at.isoformat()}"
    trade_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return {
        "trade_hash": trade_hash,
        "reason_memo": trade.reason_memo or "",
        "emotion_tag": trade.emotion_tag or "NEUTRAL",
        "market_ctx": market_ctx,
    }
