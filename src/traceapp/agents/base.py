import json
import re

_JSON_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
_BARE_OBJ = re.compile(r"(\{.*\})", re.DOTALL)

def parse_json_block(text: str) -> dict:
    """LLM 응답에서 JSON 객체를 추출. 실패 시 빈 dict."""
    m = _JSON_FENCE.search(text)
    candidate = m.group(1) if m else None
    if candidate is None:
        m2 = _BARE_OBJ.search(text)
        candidate = m2.group(1) if m2 else None
    if candidate is None:
        return {}
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return {}
