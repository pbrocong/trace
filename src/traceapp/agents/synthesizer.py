from pathlib import Path
from traceapp.agents.base import parse_json_block

_PROMPT = (Path(__file__).parent.parent / "prompts" / "synthesizer.txt").read_text(encoding="utf-8")

MISALIGNMENT = {"AGAINST": 2.0, "NEUTRAL": 1.0, "WITH": 0.0}

def compute_bias_score(confidence: float, weakness_score: float,
                       market_alignment: str) -> float:
    bonus = MISALIGNMENT.get(market_alignment, 1.0)
    return round(confidence * 0.4 + weakness_score * 0.4 + bonus * 0.2, 2)

_MAX_RAW = 1.2

def normalize_score(raw: float) -> float:
    return round(raw / _MAX_RAW * 10, 2)

def risk_tag(score_0_10: float) -> str:
    if score_0_10 >= 8.0:
        return "HIGH_RISK"
    if score_0_10 <= 2.0:
        return "LOGICAL"
    return "MODERATE"

class Synthesizer:
    model = "HCX-003"
    def __init__(self, clova):
        self.clova = clova

    async def run(self, agent1: dict, agent2: dict, agent3: dict) -> dict:
        score = compute_bias_score(
            agent1["confidence"], agent2["weakness_score"], agent3["market_alignment"]
        )
        conflict = (not agent1["bias_types"]) and agent2["weakness_score"] > 0.7
        user = (
            f"Agent1(편향): {agent1}\nAgent2(반박): {agent2}\n"
            f"Agent3(시장): {agent3}\n계산된 bias_score: {score}\n"
            f"충돌 여부: {conflict}\n"
            "위 결과를 종합해 최종 판결문과 개선 제안을 작성하세요."
        )
        raw = await self.clova.chat(self.model, _PROMPT, user, max_tokens=2048)
        parsed = parse_json_block(raw)
        norm = normalize_score(score)
        return {
            "bias_score": norm,
            "bias_score_raw": score,
            "risk_tag": risk_tag(norm),
            "bias_types": agent1["bias_types"],
            "final_verdict": parsed.get("final_verdict", ""),
            "improvement_memo": parsed.get("improvement_memo", ""),
            "conflict": conflict,
        }
