"""대시보드 UI 스크린샷 (일회성): live_e2e.db 데이터로 HTML 렌더 후 PNG 캡처."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, "src")

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from playwright.async_api import async_playwright

from traceapp.routers.reports import _collect_audits, _period
from traceapp.reporting.html_renderer import render_audit_report

engine = create_engine("sqlite:///./live_e2e.db", future=True)
session = sessionmaker(bind=engine, future=True)()

audits = _collect_audits(session)
html = render_audit_report(audits, period=_period(audits))
Path("live_dashboard.html").write_text(html, encoding="utf-8")
print(f"rendered dashboard: {len(audits)} audits, {len(html)} bytes")


async def shoot():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1100, "height": 900})
        await page.set_content(html, wait_until="networkidle")
        await page.screenshot(path="dashboard_ui.png", full_page=True)
        await browser.close()
    print("wrote dashboard_ui.png")


asyncio.run(shoot())
