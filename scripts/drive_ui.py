"""사용자 UI 전체 흐름 구동 (일회성): 브라우저로 폼 입력 → 분석 → 결과 캡처."""
import asyncio
from playwright.async_api import async_playwright

URL = "http://127.0.0.1:8000/"


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 820, "height": 1000})
        await page.goto(URL, wait_until="networkidle")

        await page.fill("#ticker", "005930")
        await page.select_option("#trade_type", "BUY")
        await page.fill("#price", "70000")
        await page.fill("#quantity", "10")
        await page.fill("#traded_at", "2026-05-08T10:15")
        await page.select_option("#emotion_tag", "FOMO")
        await page.fill("#reason_memo", "다들 HBM 좋다고 하길래 놓칠까봐 급하게 풀매수")

        await page.screenshot(path="ui_1_form.png", full_page=True)
        print("captured: ui_1_form.png (입력 완료 상태)")

        await page.click("#btn")
        # 4개 에이전트 실시간 분석 — 결과 카드가 보일 때까지 대기 (최대 90초)
        await page.wait_for_selector("#result:not(.hidden)", timeout=90000)
        await page.wait_for_timeout(500)
        await page.screenshot(path="ui_2_result.png", full_page=True)
        print("captured: ui_2_result.png (분석 결과)")

        # 콘솔에 결과 텍스트 일부 출력
        verdict = await page.inner_text("#result")
        print("--- 결과 텍스트(앞 300자) ---")
        print(verdict[:300])
        await browser.close()


asyncio.run(main())
