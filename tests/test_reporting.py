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


def test_render_audit_report_tolerates_missing_agent_keys():
    # a row with an incomplete agent_verdicts dict must not 500 the whole report
    audits = [{
        "ticker_label": "종목 #1", "traded_at": "2026-05-01",
        "bias_types": [], "bias_score": 1.0, "risk_tag": "LOGICAL",
        "final_verdict": "정상", "improvement_memo": "",
        "agent_verdicts": {"agent3": {"market_alignment": "WITH"}},
    }]
    html = render_audit_report(audits, period="2026.05.01 ~ 2026.05.01")
    assert "정상" in html
    assert "WITH" in html
    assert "-" in html  # missing agent1/agent2 degrade to placeholder

from unittest.mock import AsyncMock, patch
from traceapp.reporting.pdf_renderer import html_to_pdf

async def test_html_to_pdf_invokes_playwright(tmp_path):
    out = tmp_path / "report.pdf"
    with patch("traceapp.reporting.pdf_renderer._render", new=AsyncMock()) as mock_render:
        await html_to_pdf("<html><body>hi</body></html>", str(out))
        mock_render.assert_awaited_once()
        args = mock_render.await_args.args
        assert args[0] == "<html><body>hi</body></html>"
        assert args[1] == str(out)

from traceapp.reporting.test_manual import build_test_manual, TEST_CASES

def test_test_cases_defined():
    ids = [tc["id"] for tc in TEST_CASES]
    assert "TC-001" in ids and "TC-005" in ids
    assert len(TEST_CASES) >= 5

def test_build_test_manual_renders_all_cases():
    html = build_test_manual(env_info={"python": "3.11", "ncp_server": "Standard 2vCPU"})
    assert "TC-001" in html
    assert "Bias Detector" in html
    assert "재현 절차" in html
    assert "3.11" in html
