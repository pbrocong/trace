import httpx

class ClovaClient:
    def __init__(self, api_key: str, gateway: str, request_id: str):
        self.api_key = api_key
        self.gateway = gateway.rstrip("/")
        self.request_id = request_id

    async def chat(self, model: str, system: str, user: str,
                   max_tokens: int = 512) -> str:
        url = f"{self.gateway}/v1/chat-completions/{model}"
        headers = {
            "X-NCP-CLOVASTUDIO-API-KEY": self.api_key,
            "X-NCP-APIGW-API-KEY": self.api_key,
            "X-NCP-CLOVASTUDIO-REQUEST-ID": self.request_id,
            "Content-Type": "application/json",
        }
        body = {
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "maxTokens": max_tokens,
            "temperature": 0.3,
        }
        async with httpx.AsyncClient(timeout=30) as ac:
            resp = await ac.post(url, headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
        return data["result"]["message"]["content"]
