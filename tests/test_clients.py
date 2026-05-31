import httpx
import respx
import pytest
from traceapp.clients.clova import ClovaClient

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
