from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

_TEMPLATES = Path(__file__).parent / "templates"
_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATES)),
    autoescape=select_autoescape(["html", "j2"]),
)

def render_audit_report(audits: list[dict], period: str, stats: dict | None = None) -> str:
    template = _env.get_template("audit_report.html.j2")
    if stats is None:
        avg = round(sum(a["bias_score"] for a in audits) / len(audits), 1) if audits else 0
        stats = {
            "total": len(audits),
            "avg_score": avg,
            "high_risk": sum(1 for a in audits if a.get("risk_tag") == "HIGH_RISK"),
            "total_return_pct": None, "total_pl": None,
            "valuation": None, "cost": None, "priced": 0,
            "bias_pattern": [],
        }
    return template.render(audits=audits, period=period, stats=stats)
