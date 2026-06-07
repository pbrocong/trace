"""app.html 3개 우선 요소 이식 검증용 일회성 스크린샷.

서버: uvicorn traceapp.main:app --port 8021 (sqlite) 가 떠 있어야 함.
입력/로딩(4-에이전트)/오류(graceful)/결과(3-셀 배지) 상태를 캡처하고 콘솔 에러를 수집.
결과 화면은 데모 데이터 주입(라이브 CLOVA/KRX 불필요, 실제 종목/PII 아님).
"""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

URL = "http://127.0.0.1:8021/"
OUT = Path("Claude_Design/_verify_app")

DEMO_R = {
    "risk_tag": "HIGH_RISK",
    "bias_types": ["추격매수(FOMO)", "확증 편향"],
    "bias_score": 7.2,
    "company": "데모전자",
    "final_verdict": "이번 매매는 ‘추격매수’ 성향이 강하게 나타났어요. 지금은 수익 구간이지만 결정의 근거보다 분위기가 앞섰던 점은 짚어볼 만합니다.",
    "improvement_memo": "다음엔 매수 전에 ‘왜 지금인가’를 한 줄로 적어 보세요.",
    "market": {
        "return_pct": 6.2, "entry_price": 70000, "current_price": 74340,
        "high_52w": 89000, "low_52w": 52000, "price_vs_52w_high": 0.835,
        "volume_ratio": 1.84, "as_of": "2026-06-05",
    },
    "news": {
        "sentiment_label": "POSITIVE", "sentiment_score": 0.6, "article_count": 3,
        "news_summary": "관련 뉴스의 분위기는 대체로 긍정적이나 단기 변동성 경계론도 함께 나옵니다.",
        "headlines": [
            {"title": "거래량 급증 속 변동성 확대… 단기 과열 신호도", "link": "#"},
            {"title": "업종 전반 투자심리 개선, 그러나 ‘쏠림’ 경계론", "link": "#"},
        ],
    },
    "agent_verdicts": {
        "agent1": {"confidence": 0.82, "comment": "급등을 본 뒤 따라 들어간 추격매수 신호가 뚜렷해요."},
        "agent2": {"weakness_score": 0.61, "comment": "지금이 단기 고점이라면 추가 상승 여력은 적을 수 있어요.",
                    "counter_arguments": ["분할 매수·손절 기준을 미리 정해두면 되돌림에 덜 휘둘립니다."]},
        "agent3": {"market_alignment": "AGAINST", "context_summary": "거래량이 평소보다 크게 늘었고 단기 변동성도 커진 상태예요."},
    },
}
DEMO_P = {"ticker": "000000", "trade_type": "BUY", "price": 70000, "quantity": 10}


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    errors = []
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 460, "height": 1100})
        page.on("console", lambda m: errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

        await page.goto(URL, wait_until="networkidle")
        await page.wait_for_selector("#f", timeout=8000)
        await page.screenshot(path=str(OUT / "1_input.png"), full_page=True)

        # 로딩 (4-에이전트 진행) — 2단계 시점 캡처
        await page.evaluate("() => { document.getElementById('loading').classList.remove('hidden'); startLoading(); }")
        await page.wait_for_timeout(1600)
        await page.screenshot(path=str(OUT / "2_loading.png"), full_page=True)
        await page.evaluate("() => { stopLoading(); document.getElementById('loading').classList.add('hidden'); }")

        # 오류 (graceful)
        await page.evaluate("() => showFail()")
        await page.wait_for_timeout(300)
        await page.screenshot(path=str(OUT / "3_error.png"), full_page=True)
        await page.evaluate("() => document.getElementById('errcard').classList.add('hidden')")

        # 결과 (3-셀 배지 + 히어로) — 데모 데이터 주입
        await page.evaluate("([r, p]) => render(r, p)", [DEMO_R, DEMO_P])
        await page.wait_for_timeout(400)
        await page.screenshot(path=str(OUT / "4_result.png"), full_page=True)

        await browser.close()

    print("captured 4 states ->", OUT)
    if errors:
        print("\n--- console/page errors ---")
        for e in errors:
            print(e)
    else:
        print("no console/page errors")


asyncio.run(main())
