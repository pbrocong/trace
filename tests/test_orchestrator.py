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
