from playwright.sync_api import sync_playwright
import json
import time
from datetime import datetime
import pandas as pd
import os
from dotenv import load_dotenv
import asyncio
from telegram import Bot
import schedule

load_dotenv()

# ========================= НАСТРОЙКИ =========================
HEADLESS = False
DELAY_BETWEEN_ACCOUNTS = 12

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

if os.path.exists("accounts.json"):
    with open("accounts.json", "r", encoding="utf-8") as f:
        accounts = json.load(f)
    print(f"✅ Загружено аккаунтов: {len(accounts)}")
else:
    print("❌ accounts.json не найден!")
    accounts = []

# ======================== TELEGRAM ========================
async def send_message_async(message):

    bot = Bot(token=TELEGRAM_TOKEN)

    for attempt in range(3):

        try:

            await bot.send_message(
                chat_id=TELEGRAM_CHAT_ID,
                text=message,
                parse_mode="HTML"
            )

            print("✅ Отправлено в Telegram")
            return True

        except Exception as e:

            print(
                f"⚠️ Попытка {attempt + 1}/3 не удалась: "
                f"{type(e).__name__}: {e}"
            )

            if attempt < 2:
                await asyncio.sleep(5)

    print("❌ Сообщение не отправлено после 3 попыток")
    return False


def send_to_telegram(message):

    if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
        return asyncio.run(
            send_message_async(message)
        )

    print("⚠️ Telegram не настроен")
    return False



# ======================== MAIN ========================
def main():
    print(f"\n{'='*70}")
    print(f"🚀 Запуск проверки — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*70}\n")
    
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=HEADLESS)
        
        for i, acc in enumerate(accounts):
            is_first_account = (i == 0)
            print(
                f"Аккаунт {i+1}/{len(accounts)} → "
                f"{acc['name']} ({acc['login']}) "
                f"{'(полная проверка)' if is_first_account else '(крипта пропущена)'}"
            )
            
            context = browser.new_context(viewport={"width": 1440, "height": 1100})
            page = context.new_page()
            
            try:
                # Логин
                page.goto("https://fastpari-43967.info/en", wait_until="domcontentloaded")
                page.wait_for_timeout(8000)

                page.get_by_role("button", name="Log in").click()
                page.wait_for_timeout(4000)
                
                page.get_by_role("textbox", name="E-mail or ID").fill(acc["login"])
                page.wait_for_timeout(2000)
                
                page.get_by_role("textbox", name="Password").fill(acc["password"])
                page.wait_for_timeout(3000)
                
                page.locator('form').get_by_role("button", name="Log in").click()
                page.wait_for_timeout(10000)

                # Бонус
                page.goto("https://fastpari-43967.info/ru/bonus/rules/1st", wait_until="domcontentloaded")
                page.wait_for_timeout(5000)
                
                bonus_amount = "Не найдено"
                for text in page.locator('h2, h1, strong, ._fitTitle_1e8b4_52').all_inner_texts():
                    cleaned = text.strip().replace('\xa0', ' ')
                    if "ПРИВЕТСТВЕННЫЙ БОНУС ДО" in cleaned.upper():
                        bonus_amount = cleaned.split("ДО", 1)[-1].strip()
                        break

                # Депозит
                page.goto("https://fastpari-43967.info/ru/office/recharge", wait_until="domcontentloaded")
                page.wait_for_timeout(10000)
                
                iframe = page.frame_locator('iframe#payments_frame')
                categories = {}

                page.wait_for_timeout(6000)

                sections = iframe.locator("section.group_item")

                sections_count = sections.count()

                print(f"   Найдено секций: {sections_count}")

                for idx in range(sections_count):

                        section = sections.nth(idx)

                        try:
                            category_name = section.locator(
                                ".section_name_method"
                            ).inner_text().strip()

                            section_type = section.get_attribute("data-id")

                            # Только первый аккаунт проверяет крипту
                            if not is_first_account and section_type == "crypto_currency":
                                print(f"   → Крипта пропущена: {category_name}")
                                continue

                            methods = section.locator(
                                ".payment-cell-name__caption"
                            )

                            methods_count = methods.count()

                            method_list = []

                            for m_idx in range(methods_count):

                                method = methods.nth(m_idx)

                                name = (
                                    method.get_attribute("title")
                                    or method.inner_text().strip()
                                )

                                if name:
                                    method_list.append(name)

                            if method_list:
                                categories[category_name] = method_list

                                print(
                                    f"      {category_name}: {len(method_list)}"
                                )

                        except Exception as e:
                            print(f"      Ошибка категории: {e}")

                # ================= ВЫВОД =================

                page.goto(
                    "https://fastpari-43967.info/en/office/deduce",
                    wait_until="domcontentloaded"
                )

                page.wait_for_timeout(10000)

                withdraw_categories = {}

                iframe = page.frame_locator("iframe#payments_frame")

                page.wait_for_timeout(6000)

                sections = iframe.locator("section.group_item")

                sections_count = sections.count()

                print(f"   Найдено секций вывода: {sections_count}")

                for idx in range(sections_count):

                    section = sections.nth(idx)

                    try:
                        category_name = section.locator(
                            ".section_name_method"
                        ).inner_text().strip()

                        section_type = section.get_attribute("data-id")

                        # Крипта только для первого аккаунта
                        if not is_first_account and section_type == "crypto_currency":
                            print(f"   → Крипта вывода пропущена: {category_name}")
                            continue

                        methods = section.locator(
                            ".payment-cell-name__caption"
                        )

                        methods_count = methods.count()

                        method_list = []

                        for m_idx in range(methods_count):

                            method = methods.nth(m_idx)

                            name = (
                                method.get_attribute("title")
                                or method.inner_text().strip()
                            )

                            if name:
                                method_list.append(name)

                        if method_list:
                            withdraw_categories[category_name] = method_list

                            print(
                                f"      Вывод → {category_name}: {len(method_list)}"
                            )

                    except Exception as e:
                        print(f"      Ошибка категории вывода: {e}")

                results.append({
                    "geo": acc["name"],
                    "account": acc["login"],
                    "bonus": bonus_amount,
                    "deposit_categories": categories,
                    "withdraw_categories": withdraw_categories,
                    "total_payments": sum(len(v) for v in categories.values()),
                    "total_withdraw": sum(len(v) for v in withdraw_categories.values()),
                    "status": "OK",
                    "time": datetime.now().strftime("%H:%M")
                })
                
            except Exception as e:
                print(f"   ❌ Ошибка: {str(e)[:100]}")
                results.append({
                    "account": acc["login"],
                    "bonus": "Ошибка",
                    "categories": {},
                    "total_payments": 0,
                    "status": "Ошибка",
                    "time": datetime.now().strftime("%H:%M")
                })
            
            context.close()
            time.sleep(DELAY_BETWEEN_ACCOUNTS)

        browser.close()

    # ======================== ВЫВОД ========================
    df = pd.DataFrame(results)
    print("\n" + "="*200)
    print(df[["account", "bonus", "total_payments"]].to_string(index=False))
    print("="*200)

    df.to_excel("fastpari_status.xlsx", index=False)

    # ======================== TELEGRAM ========================
    summary = f"<b>✅ FastPari Проверка завершена</b>\n"
    summary += f"🕒 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    summary += f"👥 Аккаунтов: {len(results)}\n\n"

    for r in results:

        account_message = ""

        account_message += f"<b>🌍 {r['geo']}</b>\n"
        account_message += f"🔑 {r['account']}\n"
        account_message += f"🎁 Бонус: <b>{r['bonus']}</b>\n\n"

        account_message += "💰 ДЕПОЗИТ\n\n"

        for cat_name, methods in r['deposit_categories'].items():
            account_message += f"<b>{cat_name}</b>\n"

            for method in methods:
                account_message += f"• {method}\n"

            account_message += "\n"

        account_message += "💸 ВЫВОД\n\n"

        for cat_name, methods in r['withdraw_categories'].items():
            account_message += f"<b>{cat_name}</b>\n"

            for method in methods:
                account_message += f"• {method}\n"

            account_message += "\n"

        send_to_telegram(account_message)

    time.sleep(3)
    print("✅ Проверка завершена и отправлена в Telegram\n")

# ======================== ЗАПУСК ========================
if __name__ == "__main__":
    main()
    
    schedule.every().day.at("13:20").do(main)
    schedule.every().day.at("19:20").do(main)
    
    print("⏰ Расписание настроено на 13:20 и 19:20")
    
    while True:
        schedule.run_pending()
        time.sleep(60)