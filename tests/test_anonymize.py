from datetime import datetime, timezone
from traceapp.anonymize import build_payload, redact_text, redact_result
from traceapp.models import Trade

def test_build_payload_hashes_ticker():
    t = Trade(
        ticker="005930", trade_type="BUY", price=70000, quantity=10,
        traded_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
        reason_memo="실적 호조", emotion_tag="CONFIDENT",
    )
    market_ctx = {"price_vs_52w_high": 0.85, "volume_ratio": 1.4}
    payload = build_payload(t, market_ctx)
    assert "ticker" not in payload
    assert len(payload["trade_hash"]) == 64
    assert payload["reason_memo"] == "실적 호조"
    assert payload["emotion_tag"] == "CONFIDENT"
    assert payload["market_ctx"] == market_ctx

def test_same_trade_produces_same_hash():
    t = Trade(ticker="005930", trade_type="BUY", price=70000, quantity=10,
              traded_at=datetime(2026, 5, 1, tzinfo=timezone.utc))
    p1 = build_payload(t, {})
    p2 = build_payload(t, {})
    assert p1["trade_hash"] == p2["trade_hash"]


def test_redact_text_replaces_terms():
    out = redact_text("삼성전자(005930)가 신고가를 경신", ["삼성전자", "005930"])
    assert "삼성전자" not in out
    assert "005930" not in out
    assert "[종목]" in out


def test_redact_text_ignores_empty_terms_and_text():
    assert redact_text("", ["삼성전자"]) == ""
    assert redact_text("내용", ["", None]) == "내용"


def test_redact_result_scrubs_persisted_free_text():
    result = {
        "bias_score": 6.0,
        "bias_types": ["FOMO"],
        "final_verdict": "삼성전자 매수는 위험",
        "improvement_memo": "005930 비중을 줄이세요",
        "agent_verdicts": {
            "agent1": {"confidence": 0.9},
            "agent3": {"market_alignment": "WITH",
                       "context_summary": "삼성전자 관련 긍정 뉴스 다수"},
        },
    }
    out = redact_result(result, ["삼성전자", "005930"])
    assert "삼성전자" not in out["final_verdict"]
    assert "005930" not in out["improvement_memo"]
    assert "삼성전자" not in out["agent_verdicts"]["agent3"]["context_summary"]
    # untouched structured fields preserved
    assert out["bias_types"] == ["FOMO"]
    assert out["agent_verdicts"]["agent3"]["market_alignment"] == "WITH"
    # original not mutated in place
    assert "삼성전자" in result["final_verdict"]
