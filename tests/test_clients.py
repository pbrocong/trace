import httpx
import respx
import pytest
from traceapp.clients.clova import ClovaClient
from traceapp.clients.krx import KrxMarketProvider
from traceapp.clients.naver_news import NaverNewsClient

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

@respx.mock
async def test_naver_news_search_returns_titles():
    respx.get("https://openapi.naver.com/v1/search/news.json").mock(
        return_value=httpx.Response(200, json={"items": [
            {"title": "삼성전자 <b>&quot;실적&quot;</b> 호조 &amp; 신고가",
             "description": "...", "link": "u"},
        ]})
    )
    client = NaverNewsClient(client_id="i", client_secret="s")
    items = await client.search("삼성전자", display=5)
    assert len(items) == 1
    assert "실적" in items[0]["title"]
    assert "<b>" not in items[0]["title"]
    # HTML 엔티티 디코딩 확인 (&quot; -> ", &amp; -> &)
    assert "&quot;" not in items[0]["title"]
    assert "&amp;" not in items[0]["title"]
    assert '"실적"' in items[0]["title"]
    assert "& 신고가" in items[0]["title"]

@respx.mock
async def test_naver_news_filters_irrelevant_articles():
    # NAVER 회사명 검색은 본문에 검색어가 스쳐 언급된 무관 기사까지 반환한다.
    # (실제 사례: "삼성전자" 검색에 앤트로픽/정치 기사가 섞여 감사 판결문을 오염시킴)
    route = respx.get("https://openapi.naver.com/v1/search/news.json").mock(
        return_value=httpx.Response(200, json={"items": [
            {"title": "삼성전자 HBM4E 세계 첫 출하", "description": "차세대 메모리", "link": "u1"},
            {"title": "앤트로픽, 미토스 확대…삼성·SK 포함된듯", "description": "AI 기관 확대", "link": "u2"},
            {"title": "이명박 박근혜 유세 논란", "description": "정치 뉴스", "link": "u3"},
        ]})
    )
    client = NaverNewsClient(client_id="i", client_secret="s")
    items = await client.search("삼성전자", display=5)
    titles = [it["title"] for it in items]
    # 검색어가 제목/본문에 실제 등장하는 기사만 남고 무관 기사는 제거된다
    assert "삼성전자 HBM4E 세계 첫 출하" in titles
    assert all("앤트로픽" not in t for t in titles)
    assert all("이명박" not in t for t in titles)
    # 최신순(date)이 아니라 관련성(sim)으로 검색한다
    assert route.calls.last.request.url.params["sort"] == "sim"
