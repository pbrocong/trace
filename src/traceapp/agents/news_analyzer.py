from pathlib import Path
from traceapp.agents.base import parse_json_block

_PROMPT = (Path(__file__).parent.parent / "prompts" / "news_analyzer.txt").read_text(encoding="utf-8")

_LABELS = ("POSITIVE", "NEGATIVE", "NEUTRAL")


class NewsAnalyzer:
    """NAVER 뉴스 수집 → CLOVA 요약+감성을 한 번의 호출로 산출."""

    model = "HCX-003"

    def __init__(self, naver, clova):
        self.naver = naver
        self.clova = clova

    async def analyze(self, query: str, display: int = 5) -> dict:
        items = await self.naver.search(query, display=display)
        if not items:
            return {}
        headlines = "\n".join(
            f"- {it.get('title', '')}: {it.get('description', '')}" for it in items
        )
        raw = await self.clova.chat(self.model, _PROMPT, headlines, max_tokens=512)
        parsed = parse_json_block(raw)

        try:
            score = float(parsed.get("sentiment_score", 0.0))
        except (TypeError, ValueError):
            score = 0.0
        score = max(-1.0, min(1.0, score))

        label = parsed.get("sentiment_label", "NEUTRAL")
        if label not in _LABELS:
            label = "NEUTRAL"

        headlines = [
            {"title": it.get("title", ""), "link": it.get("link", "")}
            for it in items[:5]
        ]
        return {
            "news_summary": parsed.get("news_summary", ""),
            "sentiment_score": score,
            "sentiment_label": label,
            "article_count": len(items),
            "headlines": headlines,
        }
