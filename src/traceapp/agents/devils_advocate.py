from pathlib import Path
from traceapp.agents.base import parse_json_block

_PROMPT = (Path(__file__).parent.parent / "prompts" / "devils_advocate.txt").read_text(encoding="utf-8")

class DevilsAdvocate:
    model = "HCX-003"
    def __init__(self, clova):
        self.clova = clova
    async def run(self, reason_memo: str) -> dict:
        user = f"이 매매 근거에 반대 논거를 제시하세요: {reason_memo}"
        raw = await self.clova.chat(self.model, _PROMPT, user, max_tokens=1024)
        parsed = parse_json_block(raw)
        return {
            "counter_arguments": parsed.get("counter_arguments", []),
            "weakness_score": float(parsed.get("weakness_score", 0.0)),
            "comment": parsed.get("comment", ""),
        }
