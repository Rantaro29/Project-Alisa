import asyncio
from bot.telegram_client import TelegramBot

async def bot_cycle():
    bot = TelegramBot()
    await bot.start()  # авторизация + подключение
    await bot.run_until_disconnect()

if __name__ == "__main__":
    try:
        asyncio.run(bot_cycle())
        
    except KeyboardInterrupt:
        print("[❌] Завершение по Ctrl+C")
