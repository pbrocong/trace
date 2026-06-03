from pathlib import Path
from traceapp.agents.base import parse_json_block

_PROMPT = (Path(__file__).parent.parent / "prompts" / "bias_detector.txt").read_text(encoding="utf-8")

class BiasDetector:
    model = "HCX-003"
    def __init__(self, clova):
        self.clova = clova
    async def run(self, reason_memo: str, emotion_tag: str) -> dict:
        user = f"매매 근거: {reason_memo}\n감정 태그: {emotion_tag}"
        raw = await self.clova.chat(self.model, _PROMPT, user, max_tokens=512)
        parsed = parse_json_block(raw)
        return {
            "bias_types": parsed.get("bias_types", []),
            "confidence": float(parsed.get("confidence", 0.0)),
            "comment": parsed.get("comment", ""),
        }
