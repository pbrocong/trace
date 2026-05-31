import httpx
import respx
import pytest
from traceapp.clients.clova import ClovaClient
from traceapp.clients.krx import KrxMarketProvider

@respx.mock
async def test_clova_chat_returns_text():
    route = respx.post("https://clovastudio.example/v1/chat-completions/HCX-003").mock(
        return_value=httpx.Response(
            200,
            json={"result": {"message": {"content": "편향: FOMO 감지"}}},
        )
    )
    client = ClovaClient(
        api_key="k", gateway="https://clovastudio.example", request_id="r"
    )
    text = await client.chat("HCX-003", "시스템", "사용자 입력", max_tokens=512)
    assert "FOMO" in text
    assert route.called

def test_krx_fetch_quote_computes_market_ctx():
    fake = lambda t, s, e: [
        {"close": 60000, "high": 62000, "low": 59000, "volume": 100},
        {"close": 70000, "high": 80000, "low": 50000, "volume": 200},
    ]
    provider = KrxMarketProvider(raw_fetcher=fake)
    ctx = provider.fetch_quote("005930", start="20250601", end="20260531")
    assert ctx["current_price"] == 70000.0
    assert ctx["high_52w"] == 80000.0
    assert ctx["low_52w"] == 50000.0
    assert ctx["price_vs_52w_high"] == 70000 / 80000
    assert ctx["volume_ratio"] == 200 / 150

def test_krx_fetch_quote_empty_returns_empty_dict():
    provider = KrxMarketProvider(raw_fetcher=lambda t, s, e: [])
    assert provider.fetch_quote("005930", start="20250601", end="20260531") == {}
