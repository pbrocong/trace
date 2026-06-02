import pytest
from traceapp.agents.orchestrator import AuditOrchestrator

class FakeClova:
    def __init__(self, responses: dict):
        self.responses = responses
    async def chat(self, model, system, user, max_tokens=512):
        if "편향 감지 전문가" in system:
            return self.responses["bias"]
        if "악마의 변호인" in system:
            return self.responses["devil"]
        if "시장 맥락 분석가" in system:
            return self.responses["market"]
        return self.responses["synth"]

async def test_orchestrator_full_audit():
    fake = FakeClova({
        "bias": '{"bias_types": ["FOMO"], "confidence": 0.9}',
        "devil": '{"counter_arguments": ["과열 구간"], "weakness_score": 0.8}',
        "market": '{"market_alignment": "AGAINST", "context_summary": "52주 고점"}',
        "synth": '{"final_verdict": "고위험 매매", "improvement_memo": "분할매수 권장"}',
    })
    orch = AuditOrchestrator(fake)
    result = await orch.audit(
        reason_memo="다들 사길래 급하게 매수", emotion_tag="FOMO",
        trade_type="BUY", market_ctx={"price_vs_52w_high": 0.98},
    )
    assert result["bias_types"] == ["FOMO"]
    assert result["risk_tag"] == "HIGH_RISK"
    assert result["agent_verdicts"]["agent1"]["confidence"] == 0.9
    assert "agent2" in result["agent_verdicts"]

async def test_orchestrator_degrades_on_agent_failure():
    class FlakyClova:
        async def chat(self, model, system, user, max_tokens=512):
            # synth prompt mentions all three analysts; match it first by its unique role marker
            if "최종 판정관" in system:
                return '{"final_verdict": "v", "improvement_memo": "m"}'
            if "악마의 변호인" in system:
                raise RuntimeError("CLOVA down")
            if "편향 감지 전문가" in system:
                return '{"bias_types": [], "confidence": 0.0}'
            if "시장 맥락 분석가" in system:
                return '{"market_alignment": "NEUTRAL"}'
            return '{"final_verdict": "v", "improvement_memo": "m"}'
    orch = AuditOrchestrator(FlakyClova())
    result = await orch.audit(reason_memo="x", emotion_tag="NEUTRAL", trade_type="BUY", market_ctx={})
    assert result["agent_verdicts"]["agent2"]["weakness_score"] == 0.0
    assert "risk_tag" in result


async def test_orchestrator_passes_news_ctx_to_market_agent():
    captured = {}
    class CapClova:
        async def chat(self, model, system, user, max_tokens=512):
            if "시장 맥락 분석가" in system:
                captured["market_user"] = user
                return '{"market_alignment": "AGAINST", "context_summary": "부정적 뉴스"}'
            if "편향 감지 전문가" in system:
                return '{"bias_types": [], "confidence": 0.0}'
            if "악마의 변호인" in system:
                return '{"counter_arguments": [], "weakness_score": 0.0}'
            return '{"final_verdict": "v", "improvement_memo": "m"}'
    orch = AuditOrchestrator(CapClova())
    await orch.audit(
        reason_memo="x", emotion_tag="NEUTRAL", trade_type="BUY",
        market_ctx={"price_vs_52w_high": 0.9},
        news_ctx={"sentiment_label": "NEGATIVE", "sentiment_score": -0.7},
    )
    # news sentiment must reach Agent 3's prompt
    assert "NEGATIVE" in captured["market_user"]
