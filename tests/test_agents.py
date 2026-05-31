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
