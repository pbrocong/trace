from datetime import datetime, timezone
from traceapp.anonymize import build_payload
from traceapp.models import Trade

def test_build_payload_hashes_ticker():
    t = Trade(
        ticker="005930", trade_type="BUY", price=70000, quantity=10,
        traded_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
        reason_memo="실적 호조", emotion_tag="CONFIDENT",
    )
    market_ctx = {"price_vs_52w_high": 0.85, "volume_ratio": 1.4}
    payload = build_payload(t, market_ctx)
    assert "ticker" not in payload
    assert len(payload["trade_hash"]) == 64
    assert payload["reason_memo"] == "실적 호조"
    assert payload["emotion_tag"] == "CONFIDENT"
    assert payload["market_ctx"] == market_ctx

def test_same_trade_produces_same_hash():
    t = Trade(ticker="005930", trade_type="BUY", price=70000, quantity=10,
              traded_at=datetime(2026, 5, 1, tzinfo=timezone.utc))
    p1 = build_payload(t, {})
    p2 = build_payload(t, {})
    assert p1["trade_hash"] == p2["trade_hash"]
