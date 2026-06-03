from traceapp.reporting.html_renderer import render_audit_report

def test_render_audit_report_contains_data():
    audits = [{
        "company": "삼성전자", "ticker": "005930", "traded_at": "2026-05-01",
        "trade_type": "BUY", "quantity": 10, "entry_price": 70000.0,
        "current_price": 90000.0, "return_pct": 28.57,
        "bias_types": ["FOMO"], "bias_score": 9.0, "risk_tag": "HIGH_RISK",
        "final_verdict": "고위험 매매입니다.", "improvement_memo": "",
        "agent_verdicts": {"agent1": {"confidence": 0.9, "comment": "급하게 들어갔어요."},
                           "agent2": {"weakness_score": 0.8},
                           "agent3": {"market_alignment": "AGAINST"}},
    }]
    stats = {"total": 1, "avg_score": 9.0, "high_risk": 1, "priced": 1,
             "total_return_pct": 28.57, "total_pl": 200000, "valuation": 900000, "cost": 700000}
    html = render_audit_report(audits, period="2026.05.01 ~ 2026.05.31", stats=stats)
    assert "TRACE" in html
    assert "삼성전자" in html          # 실제 종목명 노출
    assert "005930" in html            # 로고 URL/티커
    assert "FOMO" in html
    assert "고위험 매매입니다." in html
    assert "급하게 들어갔어요." in html  # 에이전트 코멘트 노출
    assert "+28.57%" in html           # 전체 수익률


def test_render_audit_report_tolerates_missing_agent_keys():
    # a row with an incomplete agent_verdicts dict must not 500 the whole report
    audits = [{
        "company": "삼성전자", "ticker": "005930", "traded_at": "2026-05-01",
        "trade_type": "BUY", "quantity": 1, "entry_price": 70000.0,
        "current_price": None, "return_pct": None,
        "bias_types": [], "bias_score": 1.0, "risk_tag": "LOGICAL",
        "final_verdict": "정상", "improvement_memo": "",
        "agent_verdicts": {"agent3": {"market_alignment": "WITH"}},
    }]
    html = render_audit_report(audits, period="2026.05.01 ~ 2026.05.01")
    assert "정상" in html
    assert "흐름 일치" in html          # WITH -> 한국어 라벨
    assert "-" in html  # missing agent1/agent2 degrade to placeholder


def test_render_audit_report_empty():
    html = render_audit_report([], period="데이터 없음")
    assert "아직 감사한 매매가 없어요" in html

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
