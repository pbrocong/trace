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
            user += f"\n뉴스 감성: {news_ctx}"
        raw = await self.clova.chat(self.model, _PROMPT, user, max_tokens=512)
        parsed = parse_json_block(raw)
        alignment = parsed.get("market_alignment", "NEUTRAL")
        if alignment not in ("WITH", "AGAINST", "NEUTRAL"):
            alignment = "NEUTRAL"
        return {
            "market_alignment": alignment,
            "context_summary": parsed.get("context_summary", ""),
        }
