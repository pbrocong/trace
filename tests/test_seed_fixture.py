import json
from pathlib import Path

def test_sample_trades_fixture_valid():
    data = json.loads(Path("tests/fixtures/sample_trades.json").read_text(encoding="utf-8"))
    assert len(data) == 5
    tickers = {t["ticker"] for t in data}
    assert "005930" in tickers
    for t in data:
        assert t["trade_type"] in ("BUY", "SELL")
        assert t["emotion_tag"] in ("FOMO", "CONFIDENT", "ANXIOUS", "NEUTRAL")
