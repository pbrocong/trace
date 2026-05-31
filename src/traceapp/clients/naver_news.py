import re
import httpx

_TAG = re.compile(r"<[^>]+>")

class NaverNewsClient:
    def __init__(self, client_id: str, client_secret: str):
        self.client_id = client_id
        self.client_secret = client_secret

    async def search(self, query: str, display: int = 5) -> list[dict]:
        async with httpx.AsyncClient(timeout=15) as ac:
            resp = await ac.get(
                "https://openapi.naver.com/v1/search/news.json",
                headers={
                    "X-Naver-Client-Id": self.client_id,
                    "X-Naver-Client-Secret": self.client_secret,
                },
                params={"query": query, "display": display, "sort": "date"},
            )
            resp.raise_for_status()
            items = resp.json().get("items", [])
        for it in items:
            it["title"] = _TAG.sub("", it["title"])
            it["description"] = _TAG.sub("", it.get("description", ""))
        return items
