"""누적 리포트 스크린샷 (일회성): 라이브 서버의 /reports/dashboard 캡처."""
import asyncio
from playwright.async_api import async_playwright


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 560, "height": 1200})
        await page.goto("http://127.0.0.1:8000/reports/dashboard", wait_until="networkidle")
        await page.wait_for_timeout(600)
        await page.screenshot(path="ui_dashboard.png", full_page=True)
        print("captured: ui_dashboard.png")


asyncio.run(main())
