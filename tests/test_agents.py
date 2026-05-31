import json
import pytest
from traceapp.agents.base import parse_json_block

def test_parse_json_block_extracts_object():
    raw = '설명입니다.\n```json\n{"bias_types": ["FOMO"], "confidence": 0.9}\n```'
    parsed = parse_json_block(raw)
    assert parsed["bias_types"] == ["FOMO"]
    assert parsed["confidence"] == 0.9

def test_parse_json_block_handles_plain_json():
    parsed = parse_json_block('{"weakness_score": 0.5}')
    assert parsed["weakness_score"] == 0.5

def test_parse_json_block_returns_empty_on_garbage():
    assert parse_json_block("판단 불가") == {}

from traceapp.agents.bias_detector import BiasDetector

class FakeClova:
    def __init__(self, response: str):
        self._response = response
    async def chat(self, model, system, user, max_tokens=512):
        return self._response

async def test_bias_detector_returns_structured_result():
    fake = FakeClova('```json\n{"bias_types": ["FOMO"], "confidence": 0.85}\n```')
    agent = BiasDetector(fake)
    result = await agent.run(reason_memo="다들 사길래 급하게 매수", emotion_tag="FOMO")
    assert result["bias_types"] == ["FOMO"]
    assert result["confidence"] == 0.85

async def test_bias_detector_defaults_on_empty():
    fake = FakeClova("판단 불가")
    agent = BiasDetector(fake)
    result = await agent.run(reason_memo="", emotion_tag="NEUTRAL")
    assert result["bias_types"] == []
    assert result["confidence"] == 0.0

from traceapp.agents.synthesizer import compute_bias_score, MISALIGNMENT

def test_compute_bias_score_with_alignment():
    score = compute_bias_score(
        confidence=1.0, weakness_score=1.0, market_alignment="AGAINST"
    )
    assert score == pytest.approx(0.4 + 0.4 + 0.4)

def test_compute_bias_score_clean_trade():
    score = compute_bias_score(
        confidence=0.0, weakness_score=0.0, market_alignment="WITH"
    )
    assert score == 0.0

def test_misalignment_mapping():
    assert MISALIGNMENT["AGAINST"] == 2.0
    assert MISALIGNMENT["NEUTRAL"] == 1.0
    assert MISALIGNMENT["WITH"] == 0.0

from traceapp.agents.synthesizer import normalize_score, risk_tag

def test_normalize_score_to_0_10():
    assert normalize_score(1.2) == 10.0
    assert normalize_score(0.0) == 0.0
    assert normalize_score(0.6) == 5.0

def test_risk_tag_thresholds():
    assert risk_tag(8.5) == "HIGH_RISK"
    assert risk_tag(1.0) == "LOGICAL"
    assert risk_tag(5.0) == "MODERATE"
