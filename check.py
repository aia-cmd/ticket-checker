import os
import requests
from playwright.sync_api import sync_playwright

URL = os.environ["EVENT_URL"]
BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

def send_telegram(message):
    api_url = f"https://api.telegram.org{BOT_TOKEN}/sendMessage"
    requests.post(api_url, json={"chat_id": CHAT_ID, "text": message})

def check_tickets():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto(URL, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(5000) # Ждем прогрузки схемы зала

        content = page.content().lower()
        
        # Фразы, которые обычно означают, что мест нет
        sold_out_phrases = [
            "билетов нет",
            "продажа завершена",
            "нет в наличии",
            "все билеты проданы"
        ]
        
        # Проверяем, исчезли ли надписи об отсутствии билетов или появились активные места
        is_sold_out = any(phrase in content for phrase in sold_out_phrases)
        
        # Дополнительно проверяем наличие кликабельных мест на схеме (обычно svg/canvas элементы или кнопки)
        has_buy_button = page.locator("text=/купить|оформить|в корзину/i").count() > 0

        if not is_sold_out or has_buy_button:
            send_telegram(f"🎭 Появились билеты на «Цветы для Элджернона»!\nБыстрее переходите по ссылке:\n{URL}")
        else:
            print("Билетов пока нет.")

        browser.close()

if __name__ == "__main__":
    check_tickets()
