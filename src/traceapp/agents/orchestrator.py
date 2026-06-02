import asyncio
from traceapp.agents.bias_detector import BiasDetector
from traceapp.agents.devils_advocate import DevilsAdvocate
from traceapp.agents.market_contextor import MarketContextor
from traceapp.agents.synthesizer import Synthesizer

class AuditOrchestrator:
    def __init__(self, clova):
        self.bias = BiasDetector(clova)
        self.devil = DevilsAdvocate(clova)
        self.market = MarketContextor(clova)
        self.synth = Synthesizer(clova)

    async def audit(self, reason_memo: str, emotion_tag: str,
                    trade_type: str, market_ctx: dict,
                    news_ctx: dict | None = None) -> dict:
        results = await asyncio.gather(
            self.bias.run(reason_memo=reason_memo, emotion_tag=emotion_tag),
            self.devil.run(reason_memo=reason_memo),
            self.market.run(market_ctx=market_ctx, trade_type=trade_type, news_ctx=news_ctx),
            return_exceptions=True,
        )
        a1, a2, a3 = results
        if isinstance(a1, Exception):
            a1 = {"bias_types": [], "confidence": 0.0}
        if isinstance(a2, Exception):
            a2 = {"counter_arguments": [], "weakness_score": 0.0}
        if isinstance(a3, Exception):
            a3 = {"market_alignment": "NEUTRAL", "context_summary": ""}
        final = await self.synth.run(a1, a2, a3)
        final["agent_verdicts"] = {"agent1": a1, "agent2": a2, "agent3": a3}
        return final
