import copy
import hashlib

_PLACEHOLDER = "[종목]"


def redact_text(text: str, terms: list[str], placeholder: str = _PLACEHOLDER) -> str:
    """자유 텍스트에서 지정 용어(종목명·티커)를 placeholder로 치환."""
    if not text:
        return text
    for term in terms:
        if term:
            text = text.replace(term, placeholder)
    return text


def redact_result(result: dict, terms: list[str]) -> dict:
    """감사 결과의 영속화 대상 자유 텍스트에서 식별 용어를 제거한 사본 반환.

    뉴스 요약 경로로 실제 종목명이 agent_verdicts/판결문에 섞여 trade_hash
    익명화를 무력화하는 것을 막는다 (원본은 변경하지 않음)."""
    out = copy.deepcopy(result)
    for field in ("final_verdict", "improvement_memo"):
        if isinstance(out.get(field), str):
            out[field] = redact_text(out[field], terms)
    verdicts = out.get("agent_verdicts", {})
    for key in ("agent1", "agent2", "agent3"):
        agent = verdicts.get(key)
        if not isinstance(agent, dict):
            continue
        for field in ("comment", "context_summary"):
            if isinstance(agent.get(field), str):
                agent[field] = redact_text(agent[field], terms)
    return out


def build_payload(trade, market_ctx: dict) -> dict:
    raw = f"{trade.ticker}{trade.traded_at.isoformat()}"
    trade_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return {
        "trade_hash": trade_hash,
        "reason_memo": trade.reason_memo or "",
        "emotion_tag": trade.emotion_tag or "NEUTRAL",
        "market_ctx": market_ctx,
    }
