"""'내 편향 패턴' 카드 시각 확인용 일회성 스크린샷 (라이브 API 불필요).

여러 편향 유형을 가진 합성 감사 데이터를 html_renderer로 직접 렌더해
순위 막대 카드가 내림차순·정규화돼 보이는지 확인한다.
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, "src")

from playwright.async_api import async_playwright
from traceapp.reporting.html_renderer import render_audit_report
from traceapp.routers.reports import _aggregate, _risk_tag

# 합성 감사: 편향 유형 빈도 FOMO5 / 추격매수3 / 확증 편향2 / 손절 회피1
_BIAS_SEQ = (
    ["FOMO"] * 5 + ["추격매수"] * 3 + ["확증 편향"] * 2 + ["손절 회피"] * 1
)
audits = []
for i, b in enumerate(_BIAS_SEQ):
    score = 8.0 if b in ("FOMO", "추격매수") else 4.0
    audits.append({
        "company": "데모종목", "ticker": "000000",
        "traded_at": f"2026-05-{(i % 28) + 1:02d}", "trade_type": "BUY",
        "quantity": 0, "entry_price": 0.0, "current_price": None, "return_pct": None,
        "bias_types": [b], "bias_score": score, "risk_tag": _risk_tag(score),
        "final_verdict": "데모용 합성 감사입니다.", "improvement_memo": "",
        "conflict": False, "agent_verdicts": {},
    })

stats = _aggregate(audits)
html = render_audit_report(audits, period="2026-05-01 ~ 2026-05-28", stats=stats)
print("bias_pattern:", stats["bias_pattern"])

OUT = Path("Claude_Design/_verify_app/dashboard_bias_pattern.png")


async def shoot():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 560, "height": 1200})
        await page.set_content(html, wait_until="networkidle")
        await page.screenshot(path=str(OUT), full_page=True)
        await browser.close()
    print("wrote", OUT)


asyncio.run(shoot())
