import html
import re
import httpx

_TAG = re.compile(r"<[^>]+>")


def _clean(text: str) -> str:
    """NAVER 응답의 <b> 등 태그 제거 후 &quot;/&amp; 등 HTML 엔티티를 디코딩."""
    return html.unescape(_TAG.sub("", text))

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
                params={"query": query, "display": display, "sort": "sim"},
            )
            resp.raise_for_status()
            items = resp.json().get("items", [])
        for it in items:
            it["title"] = _clean(it["title"])
            it["description"] = _clean(it.get("description", ""))
        # 관련성 필터: 검색어(회사명)가 제목/본문에 실제 등장하는 기사만 유지.
        # 회사명만으로 검색하면 본문에 스쳐 언급된 무관 기사(타사 AI 기사, 정치
        # 기사 등)까지 반환되어 감사 판결문을 오염시키므로 여기서 걸러낸다.
        return [it for it in items
                if query in it["title"] or query in it["description"]]
