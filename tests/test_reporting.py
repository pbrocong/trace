from traceapp.reporting.html_renderer import render_audit_report

def test_render_audit_report_contains_data():
    audits = [{
        "ticker_label": "종목 #1", "traded_at": "2026-05-01",
        "bias_types": ["FOMO"], "bias_score": 9.0, "risk_tag": "HIGH_RISK",
        "final_verdict": "고위험 매매입니다.",
        "agent_verdicts": {"agent1": {"confidence": 0.9},
                           "agent2": {"weakness_score": 0.8},
                           "agent3": {"market_alignment": "AGAINST"}},
    }]
    html = render_audit_report(audits, period="2026.05.01 ~ 2026.05.31")
    assert "TRACE" in html
    assert "FOMO" in html
    assert "고위험 매매입니다." in html
    assert "9.0" in html
