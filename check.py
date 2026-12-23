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
    print(f"\n--- Проверяю: {url} ---")
    available_seats = []
    event_title = "Спектакль"
    event_date = ""

    page = context.new_page()

    def handle_response(response):
        nonlocal available_seats, event_title, event_date
        if response.status != 200:
            return
        try:
            # 1. Получаем название и дату события
            if "/events/by-external-id/" in response.url:
                info = response.json()
                event_title = info.get("title") or event_title
                start_time = info.get("startTime", "")
                if start_time:
                    event_date = start_time.replace("T", " ")[:16]

            # 2. Получаем список всех мест и фильтруем только AVAILABLE
            elif "/places" in response.url and "booking-service" in response.url:
                data = response.json()
                seats = data.get("seats", [])
                available_seats = [s for s in seats if s.get("status") == "AVAILABLE"]
        except Exception as e:
            print(f"Ошибка разбора ответа {response.url}: {e}")

    page.on("response", handle_response)
    page.goto(url, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(4000)
    page.close()

    count = len(available_seats)
    print(f"Событие: {event_title} ({event_date}) | Свободных мест: {count}")

    if count > 0:
        # Берем первые 5 свободных мест для примера в уведомлении
        examples = []
        for s in available_seats[:5]:
            addr = s.get("address", "")
            price_val = s.get("price", {}).get("value", "")
            examples.append(f"• {addr} — {price_val} BYN")
        
        examples_text = "\n".join(examples)
        more_text = f"\n...и ещё {count - 5} шт." if count > 5 else ""

        msg = (
            f"🎭 Появились билеты!\n"
            f"«{event_title}»\n"
            f"📅 Дата: {event_date}\n"
            f"🎟 Свободно мест: {count}\n\n"
            f"{examples_text}{more_text}\n\n"
            f"👉 Купить: {url}"
        )
        print("Отправляю уведомление в Telegram...")
        send_telegram(msg)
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
