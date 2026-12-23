import os
import json
import requests
from playwright.sync_api import sync_playwright

URL = os.environ["EVENT_URL"].strip()
BOT_TOKEN = os.environ["BOT_TOKEN"].strip()
CHAT_ID = os.environ["CHAT_ID"].strip()

def send_telegram(message):
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    resp = requests.post(api_url, json={"chat_id": CHAT_ID, "text": message})
    resp.raise_for_status()

def check_tickets():
    print(f"Проверяю страницу: {URL}")
    api_responses = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        # Перехватываем все фоновые JSON-ответы от сервера ticketpro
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
        page.goto(URL, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(5000)

        # Проверяем видимый текст на странице (без скрытого HTML-кода)
        visible_text = page.inner_text("body").lower()
        print("Видимый текст (первые 300 символов):", visible_text[:300].replace("\n", " "))

        # Ищем признаки реальных билетов: наличие валюты BYN / руб. рядом с ценой или ненулевое кол-во мест в JSON
        has_byn_price = "byn" in visible_text or "руб." in visible_text
        
        found_seats_in_api = False
        for req_url, data in api_responses:
            raw_str = json.dumps(data, ensure_ascii=False).lower()
            print(f"API ответ от {req_url}: длина {len(raw_str)} симв.")
            # В виджете ticketpro свободные места или тарифы обычно содержат price > 0 или free/available > 0
            if '"free":' in raw_str or '"available":' in raw_str or '"prices":[' in raw_str:
                # Проверяем, не пустые ли списки и не нули ли там
                if '"free":0' not in raw_str and '"available":0' not in raw_str and '"prices":[]' not in raw_str:
                    found_seats_in_api = True
                    print("Найдены данные о местах в API:", raw_str[:300])

        browser.close()

    print(f"Результат: has_byn_price={has_byn_price}, found_seats_in_api={found_seats_in_api}")

    if has_byn_price or found_seats_in_api:
        print("Билеты найдены! Отправляю сообщение в Telegram...")
        send_telegram(f"🎭 Появились билеты на «Цветы для Элджернона»!\nБыстрее переходите по ссылке:\n{URL}")
    else:
        print("Свободных билетов пока нет. Уведомление не отправляется.")

if __name__ == "__main__":
    check_tickets()
