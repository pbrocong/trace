import contextlib
import io
from datetime import datetime, timedelta
from typing import Callable, Optional


def _silenced_pykrx():
    """pykrx 1.2.8 prints a benign "KRX 로그인 실패" banner to stdout on import;
    anonymous OHLCV / name lookups work without credentials, so swallow it."""
    with contextlib.redirect_stdout(io.StringIO()):
        from pykrx import stock
    return stock


class KrxMarketProvider:
    """pykrx 기반 KRX 시세 프로바이더. raw_fetcher 주입으로 테스트 가능."""

    def __init__(self, raw_fetcher: Optional[Callable] = None):
        self._raw_fetcher = raw_fetcher or self._pykrx_fetch

    @staticmethod
    def _pykrx_fetch(ticker: str, start: str, end: str) -> list[dict]:
        df = _silenced_pykrx().get_market_ohlcv(start, end, ticker)
        records = []
        for idx, row in df.iterrows():
            records.append({
                "date": idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx),
                "close": float(row["종가"]),
                "high": float(row["고가"]),
                "low": float(row["저가"]),
                "volume": float(row["거래량"]),
            })
        return records

    @staticmethod
    def ticker_name(ticker: str) -> str:
        # pykrx returns a non-str (empty DataFrame) for unknown/invalid tickers
        # instead of raising; coerce to "" so callers can `name or ticker`.
        name = _silenced_pykrx().get_market_ticker_name(ticker)
        return name if isinstance(name, str) else ""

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
            "as_of": records[-1].get("date"),
            "volume_ratio": (last_vol / avg_vol) if avg_vol else 0.0,
            "price_vs_52w_high": (current / high_52w) if high_52w else 0.0,
        }

    def latest_price(self, ticker: str, today: Optional[str] = None) -> Optional[float]:
        """최신 거래일 종가만 빠르게 조회 (누적 리포트 전체 수익률 집계용)."""
        end = today or datetime.now().strftime("%Y%m%d")
        start = (datetime.strptime(end, "%Y%m%d") - timedelta(days=14)).strftime("%Y%m%d")
        records = self._raw_fetcher(ticker, start, end)
        return records[-1]["close"] if records else None

    def current_context(self, ticker: str, entry_price: Optional[float] = None,
                        lookback_days: int = 400, today: Optional[str] = None) -> dict:
        """오늘(최신 거래일) 기준 실시간 시세 맥락 + 진입가 대비 수익률.

        기존 fetch_quote 는 호출부가 end=매매일 을 주면 '매매 당시' 가격만 봤다.
        여기서는 end 를 오늘로 고정해 최신 종가를 현재가로 쓰고, 진입가 대비
        수익률을 함께 계산한다. (KRX 시계열은 미래 end 를 줘도 최신까지 반환)
        """
        end = today or datetime.now().strftime("%Y%m%d")
        start = (datetime.strptime(end, "%Y%m%d") - timedelta(days=lookback_days)).strftime("%Y%m%d")
        q = self.fetch_quote(ticker, start=start, end=end)
        if not q:
            return {}
        if entry_price:
            entry = float(entry_price)
            q["entry_price"] = entry
            q["return_pct"] = round((q["current_price"] - entry) / entry * 100, 2) if entry else None
        return q
