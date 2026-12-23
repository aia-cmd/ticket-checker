import os
import json
import requests
from playwright.sync_api import sync_playwright

RAW_URLS = os.environ["EVENT_URL"]
URLS = [u.strip() for u in RAW_URLS.replace("\n", ",").split(",") if u.strip()]

BOT_TOKEN = os.environ["BOT_TOKEN"].strip()
CHAT_ID = os.environ["CHAT_ID"].strip()

def send_telegram(message):
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    resp = requests.post(api_url, json={"chat_id": CHAT_ID, "text": message})
    resp.raise_for_status()

def check_single_event(context, url):
    print(f"\n--- Проверяю страницу: {url} ---")
    api_responses = []
    page = context.new_page()

    def handle_response(response):
        if "ticketpro.by" in response.url and response.status == 200:
            content_type = response.headers.get("content-type", "")
            if "application/json" in content_type:
                try:
                    data = response.json()
                    api_responses.append((response.url, data))
                except Exception:
                    pass

    page.on("response", handle_response)
    page.goto(url, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(5000)

    visible_text = page.inner_text("body").lower()
    print("Видимый текст (первые 200 символов):", visible_text[:200].replace("\n", " "))

    has_byn_price = "byn" in visible_text or "руб." in visible_text

    found_seats_in_api = False
    for req_url, data in api_responses:
        raw_str = json.dumps(data, ensure_ascii=False).lower()
        if '"free":' in raw_str or '"available":' in raw_str or '"prices":[' in raw_str:
            if '"free":0' not in raw_str and '"available":0' not in raw_str and '"prices":[]' not in raw_str:
                found_seats_in_api = True

    page.close()
    print(f"Результат для {url}: has_byn_price={has_byn_price}, found_seats_in_api={found_seats_in_api}")

    if has_byn_price or found_seats_in_api:
        print("Билеты найдены! Отправляю сообщение в Telegram...")
        send_telegram(f"🎭 Появились билеты на «Цветы для Элджернона»!\nБыстрее переходите по ссылке:\n{url}")
    else:
        print("Свободных билетов пока нет.")

def check_all_tickets():
    print(f"Всего ссылок для проверки: {len(URLS)}")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        for url in URLS:
            try:
                check_single_event(context, url)
            except Exception as e:
                print(f"Ошибка при проверке {url}: {e}")
        browser.close()

if __name__ == "__main__":
    check_all_tickets()
