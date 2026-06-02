"""사용자 UI 전체 흐름 구동 (일회성): 종목명 자동완성 → 입력 → 분석 → 결과 캡처."""
import asyncio
from playwright.async_api import async_playwright

URL = "http://127.0.0.1:8000/"


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 840, "height": 1100})
        await page.goto(URL, wait_until="networkidle")

        # 종목명 자동완성: "삼성" 타이핑 → 드롭다운 표시
        await page.fill("#company", "삼성")
        await page.wait_for_selector("#ac:not(.hidden)", timeout=8000)
        await page.screenshot(path="ui_1_autocomplete.png", full_page=True)
        print("captured: ui_1_autocomplete.png (자동완성 드롭다운)")

        # 삼성전자 선택
        await page.click("#ac .item:has-text('삼성전자')")
        await page.fill("#price", "280000")        # 28만에 매수 (현재가 36만 → +28%)
        await page.fill("#quantity", "10")
        await page.fill("#traded_at", "2026-05-08T10:15")
        await page.select_option("#emotion_tag", "CONFIDENT")
        await page.fill("#reason_memo", "HBM 실적 좋아 보여서 분할 매수 1차")

        await page.click("#btn")
        await page.wait_for_selector("#result:not(.hidden)", timeout=90000)
        await page.wait_for_timeout(500)
        await page.screenshot(path="ui_2_result.png", full_page=True)
        print("captured: ui_2_result.png (분석 결과)")

        txt = await page.inner_text("#result")
        print("--- 결과 텍스트(앞 500자) ---")
        print(txt[:500])
        await browser.close()


asyncio.run(main())
