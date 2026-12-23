import os
import json
from playwright.sync_api import sync_playwright

RAW_URLS = os.environ["EVENT_URL"]
URLS = [u.strip() for u in RAW_URLS.replace("\n", ",").split(",") if u.strip()]

def debug_widgets():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        for url in URLS:
            print(f"\n================ ПРОВЕРКА: {url} ================")
            page = context.new_page()

            def handle_response(response):
                if "ticketpro.by" in response.url and response.status == 200:
                    ct = response.headers.get("content-type", "")
                    if "json" in ct or "text" in ct:
                        try:
                            body = response.text()
                            print(f"[API] {response.url} (len={len(body)})")
                            if "api" in response.url or "event" in response.url or "seat" in response.url or "hall" in response.url:
                                print(" PRE:", body[:400].replace("\n", " "))
                        except Exception as e:
                            print(f"[API ERR] {response.url}: {e}")

            page.on("response", handle_response)
            page.goto(url, wait_until="networkidle", timeout=60000)
            page.wait_for_timeout(5000)

            print("Текст на странице:", page.inner_text("body").replace("\n", " | "))
            print("SVG элементов (circle/rect/path):", page.locator("svg circle, svg rect, svg path").count())
            page.close()

        browser.close()

if __name__ == "__main__":
    debug_widgets()
