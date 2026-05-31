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
