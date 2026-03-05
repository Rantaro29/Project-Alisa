# 📄 bot/services/telegram_interaction_service.py

import asyncio
from telethon.tl.functions.messages import SetTypingRequest
from telethon.tl.types import SendMessageTypingAction, PeerUser
from bot.utils.timeing import estimate_reading_time, estimate_typing_time

class TelegramInteractionService:
    def __init__(self, client, TelegramBot):
        self.client = client
        self.bot = TelegramBot

    def is_online(self):
        return self.bot.is_online

    async def mark_as_read(self, message):
        try:
            # Получаем ID сообщения
            msg_id = getattr(message, 'id', None)
            if msg_id is None:
                print("[⚠️] Нет ID сообщения — невозможно отметить как прочитанное.")
                return

            # Определяем peer (кому/куда читать)
            peer = None
            if hasattr(message, 'peer_id'):
                peer = message.peer_id
            elif hasattr(message, 'chat_id'):
                # костыль для приватных чатов
                peer = PeerUser(user_id=message.chat_id)

            if not peer:
                print("[⚠️] Не удалось определить peer для read_acknowledge")
                return

            await self.client.send_read_acknowledge(peer, max_id=msg_id)
            print(f"[✅] Отмечено как прочитанное: {msg_id}")
        except Exception as e:
            print(f"[⚠️] Ошибка при отметке как прочитанное: {e}")
                
    async def simulate_typing(self, chat_id: int, message: str):
        duration = estimate_typing_time(message)
        interval = 4.5  # Telegram гасит typing через 5 сек
        elapsed = 0.0

        print(f"[⌨️] Имитация печати ~{duration:.2f} сек")

        while elapsed < duration:
            await self.client(SetTypingRequest(
                peer=PeerUser(chat_id),
                action=SendMessageTypingAction()
            ))
            await asyncio.sleep(interval)
            elapsed += interval