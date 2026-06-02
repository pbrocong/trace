from datetime import datetime, timezone
from traceapp.models import Trade

def test_create_trade(db_session):
    t = Trade(
        ticker="005930", trade_type="BUY", price=70000, quantity=10,
        traded_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
        reason_memo="실적 좋아서 매수", emotion_tag="CONFIDENT",
    )
    db_session.add(t)
    db_session.commit()
    fetched = db_session.query(Trade).first()
    assert fetched.ticker == "005930"
    assert fetched.trade_type == "BUY"
    assert fetched.id is not None
