async def _render(html: str, out_path: str) -> None:
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.set_content(html, wait_until="networkidle")
        await page.pdf(path=out_path, format="A4",
                       print_background=True,
                       margin={"top": "20mm", "bottom": "20mm",
                               "left": "15mm", "right": "15mm"})
        await browser.close()

async def html_to_pdf(html: str, out_path: str) -> str:
    await _render(html, out_path)
    return out_path
