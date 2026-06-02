import pytest
from pydantic import ValidationError
from traceapp.schemas import TradeCreate

def test_trade_create_valid():
    t = TradeCreate(
        ticker="005930", trade_type="BUY", price=70000,
        quantity=10, traded_at="2026-05-01T00:00:00Z",
        reason_memo="실적 호조", emotion_tag="CONFIDENT",
    )
    assert t.ticker == "005930"

def test_trade_create_rejects_bad_type():
    with pytest.raises(ValidationError):
        TradeCreate(
            ticker="005930", trade_type="HOLD", price=70000,
            quantity=10, traded_at="2026-05-01T00:00:00Z",
        )
