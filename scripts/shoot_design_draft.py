"""Claude_Design 화면 초안 정상 렌더 검증용 일회성 스크린샷.

서버: python -m http.server 8777 (Claude_Design/ 기준) 가 떠 있어야 함.
브라우저 내 Babel 컴파일이 끝날 때까지 기다린 뒤 데모 흐름 버튼별로 캡처.
"""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

URL = "http://127.0.0.1:8777/TRACE%20%ED%99%94%EB%A9%B4%20%EC%B4%88%EC%95%88.html"
OUT = Path("Claude_Design/_verify")
SCREENS = ["입력", "처리 중", "결과", "오류", "빈 상태"]


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 460, "height": 1000})
        errors = []
        page.on("console", lambda m: errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

        await page.goto(URL, wait_until="networkidle")
        # Babel standalone compiles after load — wait for real content to mount.
        await page.wait_for_selector("text=분석하기", timeout=15000)
        await page.wait_for_timeout(600)

        for i, label in enumerate(SCREENS, 1):
            btn = page.get_by_role("button", name=label, exact=True).first
            await btn.click()
            await page.wait_for_timeout(900)  # loading screen animates ~3s; capture mid-state
            path = OUT / f"render_{i}_{label.replace(' ', '')}.png"
            await page.screenshot(path=str(path), full_page=True)
            print(f"captured: {path}")

        await browser.close()

        if errors:
            print("\n--- console/page errors ---")
            for e in errors:
                print(e)
        else:
            print("\nno console/page errors")


asyncio.run(main())
