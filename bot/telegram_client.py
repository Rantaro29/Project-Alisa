import os
from dotenv import load_dotenv
from telethon import TelegramClient, events, functions
from bot.services.telegram_interaction_service import TelegramInteractionService
from bot.handlers import MessageHandler
from bot.services.message_service import MessageService
from telethon.tl.types import UpdateUserTyping, UpdateChatUserTyping
import asyncio
import random
from collections import defaultdict
from bot.services.online_scheduler import scheduler  # импортируем планировщик


class TelegramBot:
    def __init__(self):
        load_dotenv()

        self.phone = os.getenv("TELEGRAM_PHONE")
        self.api_id = int(os.getenv("API_ID"))
        self.api_hash = os.getenv("API_HASH")
        self.session_name = os.getenv("SESSION_NAME")

        self.is_online = False
        self._is_ready = False


        self.client = TelegramClient(self.session_name, self.api_id, self.api_hash)

        self.message = MessageService(self.client)
        self.interaction = TelegramInteractionService(self.client, self)  # ✅ добавили

        self.handler = MessageHandler(
            message_service=self.message,
            interaction_service=self.interaction  # ✅ передали
        )
    async def start(self):
        if not self._is_ready:
            await self.client.start(phone=self.phone)
            self._register_handlers()
            self._is_ready = True
            print("[✅] Авторизация выполнена")

        asyncio.create_task(scheduler(self))  # 🕒 запуск расписани  
    
    async def set_online(self, online_duration_sec: int = 10):
        # online_duration_sec — сколько секунд бот будет онлайн (по умолчанию максимум 5 минут)
        
        self.is_online = True
        await self.client(functions.account.UpdateStatusRequest(offline=False))
        print("[🟢] Бот онлайн")

        # Сохраняем время входа и длительность онлайн-сессии
        self._online_start_time = asyncio.get_event_loop().time()
        self._online_duration_sec = online_duration_sec

        # Получаем собственный ID для фильтрации
        me = await self.client.get_me()

        # Получаем все диалоги
        dialogs = await self.client.get_dialogs()

        # Группируем непрочитанные сообщения по чатам
        unread_by_chat = defaultdict(list)

        for dialog in dialogs:
            if dialog.unread_count == 0:
                continue

            messages = await self.client.get_messages(dialog.entity, limit=dialog.unread_count)

            for msg in reversed(messages):
                if not (msg.message or msg.media):  # ← вот это ключевое условие
                    continue
                if msg.sender_id == me.id:
                    continue

                unread_by_chat[dialog.id].append(msg)

        # Для каждого чата запускаем обработку с задержкой параллельно
        async def process_chat_with_delay(chat_id, messages):
            now = asyncio.get_event_loop().time()
            elapsed = now - getattr(self, '_online_start_time', now)
            remaining = max(0, getattr(self, '_online_duration_sec', 10) - elapsed)
            max_delay = min(10, remaining)
            delay = random.uniform(0, max_delay) if max_delay > 0 else 0
            print(f"[⏳] Задержка перед обработкой чата {chat_id}: {delay:.1f} сек.")
            await asyncio.sleep(delay)
            print(f"[📥] Обработка {len(messages)} непрочитанных сообщений из чата {chat_id}")
            try:
                await self.handler.handle_unread_batch(messages, chat_id)
            except Exception as e:
                print(f"[⚠️] Ошибка при обработке сообщений из чата {chat_id}: {e}")

        tasks = [asyncio.create_task(process_chat_with_delay(chat_id, messages)) for chat_id, messages in unread_by_chat.items()]
        # Можно не await asyncio.gather(tasks), чтобы не блокировать set_online

    async def set_offline(self):
        await self.client(functions.account.UpdateStatusRequest(offline=True))
        self.is_online = False
        print("[🔴] Бот оффлайн")

    def is_online(self):
        return self.is_online

    async def run_until_disconnect(self):
        await self.client.run_until_disconnected()

    def _register_handlers(self):
        @self.client.on(events.NewMessage(incoming=True))
        async def handle_message(event):
            await self.handler.handle(event)

        # ⌨️ Подписываемся на сырые апдейты "печатает..."
        @self.client.on(events.Raw())
        async def handle_typing_event(event):
            if isinstance(event, (UpdateUserTyping, UpdateChatUserTyping)):
                await self.handler.handle_typing(event)
            