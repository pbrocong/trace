from typing import Callable, Optional

class KrxMarketProvider:
    """pykrx 기반 KRX 시세 프로바이더. raw_fetcher 주입으로 테스트 가능."""

    def __init__(self, raw_fetcher: Optional[Callable] = None):
        self._raw_fetcher = raw_fetcher or self._pykrx_fetch

    @staticmethod
    def _pykrx_fetch(ticker: str, start: str, end: str) -> list[dict]:
        import contextlib, io
        # pykrx 1.2.8 prints a benign "KRX 로그인 실패" banner to stdout on import;
        # OHLCV fetch works fine without credentials, so swallow the misleading line.
        with contextlib.redirect_stdout(io.StringIO()):
            from pykrx import stock
        df = stock.get_market_ohlcv(start, end, ticker)
        records = []
        for _, row in df.iterrows():
            records.append({
                "close": float(row["종가"]),
                "high": float(row["고가"]),
                "low": float(row["저가"]),
                "volume": float(row["거래량"]),
            })
        return records

    def fetch_quote(self, ticker: str, start: str, end: str) -> dict:
        records = self._raw_fetcher(ticker, start, end)
        if not records:
            return {}
        current = records[-1]["close"]
        high_52w = max(r["high"] for r in records)
        low_52w = min(r["low"] for r in records)
        vols = [r["volume"] for r in records]
        avg_vol = sum(vols) / len(vols) if vols else 0.0
        last_vol = vols[-1]
        return {
            "current_price": current,
            "high_52w": high_52w,
            "low_52w": low_52w,
            "volume_ratio": (last_vol / avg_vol) if avg_vol else 0.0,
            "price_vs_52w_high": (current / high_52w) if high_52w else 0.0,
        }
