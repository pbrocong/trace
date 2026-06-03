from pathlib import Path
from traceapp.agents.base import parse_json_block

_PROMPT = (Path(__file__).parent.parent / "prompts" / "market_contextor.txt").read_text(encoding="utf-8")

class MarketContextor:
    model = "HCX-003"
    def __init__(self, clova):
        self.clova = clova
    async def run(self, market_ctx: dict, trade_type: str, news_ctx: dict | None = None) -> dict:
        user = f"시장 데이터: {market_ctx}\n매매 방향: {trade_type}"
        if news_ctx:
            # 감성 라벨/점수만 전달 — 뉴스 요약/헤드라인 본문(타사·인물명 포함)을
            # 주면 LLM이 그 이름을 끌어와 판정에 섞으므로 의도적으로 제외한다.
            user += (f"\n뉴스 감성: {news_ctx.get('sentiment_label', 'NEUTRAL')}"
                     f" ({news_ctx.get('sentiment_score', 0.0)})")
        raw = await self.clova.chat(self.model, _PROMPT, user, max_tokens=512)
        parsed = parse_json_block(raw)
        alignment = parsed.get("market_alignment", "NEUTRAL")
        if alignment not in ("WITH", "AGAINST", "NEUTRAL"):
            alignment = "NEUTRAL"
        return {
            "market_alignment": alignment,
            "context_summary": parsed.get("context_summary", ""),
        }
