from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

_TEMPLATES = Path(__file__).parent / "templates"
_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATES)),
    autoescape=select_autoescape(["html", "j2"]),
)

def render_audit_report(audits: list[dict], period: str) -> str:
    template = _env.get_template("audit_report.html.j2")
    avg = round(sum(a["bias_score"] for a in audits) / len(audits), 1) if audits else 0
    return template.render(audits=audits, period=period,
                           total=len(audits), avg_score=avg)
