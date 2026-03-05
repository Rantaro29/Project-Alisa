from bot.services.message_service import MessageService
from bot.services.gpt_service import OpenRouterService
from bot.loggers.logger import Logger
from bot.loggers.events import MessageLog, ReplyLog, EmojiLog
import os
import asyncio
from telethon.tl.types import MessageMediaPhoto
import random
from bot.services.telegram_interaction_service import TelegramInteractionService
from bot.utils.split_bot_actions import BotActionParser
from types import SimpleNamespace
from bot.loggers.logger import Logger
from bot.loggers.events import MessageLog, ReplyLog, ImageLog, EmojiLog, StickerLog
from bot.utils.split_bot_actions import BotActionParser
import asyncio
import random
import json
from telethon.tl.types import PeerUser
from types import SimpleNamespace

from telethon import events
from telethon.tl.types import (
    UpdateUserTyping, UpdateChatUserTyping,
    SendMessageTypingAction
)

from telethon.tl.types import (
    MessageMediaDocument,
    DocumentAttributeSticker,
    DocumentAttributeVideo,
)

from telethon.tl.types import (
    Message,
    MessageMediaDocument
)

user_last_message = {

}

import asyncio
from collections import defaultdict

# словари для хранения состояния и таймеров
in_chat = defaultdict(bool)
in_chat_tasks = {}

read_chat = False

typing_users = defaultdict(bool)
ready_answer = defaultdict(bool)

async def update_in_chat(chat_id: int, timeout: int = random.randint(20, 30)):
    """
    Включает режим in_chat для пользователя и сбрасывает через timeout секунд.
    Если вызывается повторно до истечения таймера — таймер обновляется.
    """
    global in_chat, in_chat_tasks

    # включаем in_chat
    in_chat[chat_id] = True
    print(f"[💬] in_chat[{chat_id}] = True (таймер {timeout} сек.)")

    # если таймер уже есть — отменяем его
    if chat_id in in_chat_tasks:
        in_chat_tasks[chat_id].cancel()

    # запускаем новый таймер
    async def reset():
        try:
            await asyncio.sleep(timeout)
            in_chat[chat_id] = False
            print(f"[⏳] in_chat[{chat_id}] сброшен в False")
        except asyncio.CancelledError:
            pass  # если перезапущен

    in_chat_tasks[chat_id] = asyncio.create_task(reset())

class MessageHandler:
    def __init__(self, message_service: MessageService, interaction_service: TelegramInteractionService):
        self.message: MessageService = message_service
        self.interaction = interaction_service
        self.gpt = OpenRouterService(api_key=os.getenv("OPENROUTER_API_KEY"))
        self.typing_users = defaultdict(bool)   # ✅ словарь для статуса «печатает»
        self.ready_answer = defaultdict(bool)  # ✅ словарь для статуса «читаем чат»
        self.typing_reset_tasks = {}   # 👈 словарь для сбросных тасков

    async def read_all_unread_messages(self, interaction, chat_id: int, gpt):
        """
        Читает все непрочитанные сообщения в чате:
        - отмечает их как прочитанные через mark_as_read
        - обрабатывает через new_message
        """
        # получаем диалог
        dialogs = await interaction.client.get_dialogs()
        dialog = next((d for d in dialogs if d.id == chat_id), None)

        if not dialog:
            print(f"[⚠️] Диалог {chat_id} не найден")
            return []

        if dialog.unread_count == 0:
            print(f"[✅] В чате {chat_id} нет непрочитанных сообщений")
            return []

        # достаём все непрочитанные сообщения
        unread_messages = await interaction.client.get_messages(chat_id, limit=dialog.unread_count)

        if not unread_messages:
            print(f"[📭] Не удалось получить сообщения для {chat_id}")
            return []

        # читаем и обрабатываем все сообщения
        for msg in reversed(unread_messages):  # от старых к новым
            await interaction.mark_as_read(msg)
            await new_message(event=msg, gpt=gpt)

        print(f"[✅] Все {len(unread_messages)} сообщений в чате {chat_id} прочитаны и обработаны")

        return unread_messages

    async def handle_typing(self, event):
            user_id = None
            chat_id = None

            if isinstance(event, UpdateUserTyping) and isinstance(event.action, SendMessageTypingAction):
                user_id = event.user_id
                chat_id = user_id

            elif isinstance(event, UpdateChatUserTyping) and isinstance(event.action, SendMessageTypingAction):
                if event.users:
                    user_id = event.users[0]
                    chat_id = event.chat_id

            if user_id:
                self.typing_users[user_id] = True
                print(f"[⌨️] Пользователь {user_id} печатает...")
                if(in_chat[chat_id]):
                    print(f"[💬] Пользователь {user_id} печатает в чате {chat_id}, обновляем in_chat")
                    # обновляем in_chat для этого чата
                    await update_in_chat(chat_id)

                # если уже есть таймер сброса — отменяем его
                if user_id in self.typing_reset_tasks:
                    self.typing_reset_tasks[user_id].cancel()

                # создаём новый таймер
                async def reset_typing():
                    try:
                        await asyncio.sleep(random.randint(7, 12))
                        self.typing_users[user_id] = False
                        print(f"[⌨️] Пользователь {user_id} перестал печатать")
                    except asyncio.CancelledError:
                        pass  # если был перезапущен

                self.typing_reset_tasks[user_id] = asyncio.create_task(reset_typing())
                
    async def handle(self, event):
        global read_chat  

        chat_id = event.chat_id
        if self.interaction.is_online() and in_chat[chat_id]:
            print("[🟢] On chat")

        elif self.interaction.is_online() and not in_chat[chat_id]:
            print("[🟢] Off chat")
            if not read_chat:
                read_chat = True
                delay = random.randint(16, 30)
                print(f"delay: {delay} секунд")
                await asyncio.sleep(delay)
                read_chat = False
            else:
                return
       
        else:
            print("[🔴] Interaction: offline")
            print(self.interaction.is_online(), in_chat[chat_id])
            return

        await update_in_chat(chat_id)
        await self.read_all_unread_messages(self.interaction, chat_id, self.gpt)

        if ready_answer[chat_id]:
            print(f"[🔴] Ответ уже готовится для чата {chat_id}, пропускаем обработку")
            return

        ready_answer[chat_id] = True
        
        await asyncio.sleep(3)  # буферное время, вдруг человек ещё печатает

        async def process_answer():
            try:
                # ждём пока пользователь не печатает
                while typing_users.get(event.sender_id, False):
                    print(f"[⌨️] {event.sender_id} печатает, ждём...")
                    await asyncio.sleep(5)

                # генерируем ответ
                actions = BotActionParser.parse_and_sort(await self.gpt.ask(event))
                await actions_userbot(
                    actions=actions,
                    message=self.message,
                    chat_id=chat_id,
                    interaction=self.interaction
                )
                print(f"[✅] Ответ для {chat_id} отправлен")
            except Exception as e:
                print(f"[⚠️] Ошибка при генерации ответа: {e}")
            finally:
                ready_answer[chat_id] = False  # обязательно сбрасываем флаг

        asyncio.create_task(process_answer())

    async def handle_unread_batch(self, messages: list, chat_id: int):
        if not messages:
            return
        if not chat_id:
            print(f"[⚠️] user_id не определён: event не содержит from_id/sender_id/user_id")
            return

        combined_text = []

        for msg in messages:
            print(msg)
            text = msg.text.strip()
            combined_text.append(text)

            await new_message(msg, gpt=self.gpt)

        user_block = "\n".join(combined_text)

        if not self.interaction.is_online():
            print("[🔴] Interaction: offline")
            return

        last_msg = messages[-1]
        await self.interaction.mark_as_read(last_msg)

        gpt_event = SimpleNamespace(
            id=chat_id,
            chat_id=chat_id,
            text=user_block,
            message=last_msg,
            reply_to_msg_id=getattr(last_msg, 'reply_to_msg_id', None),
            user_id=chat_id
        )

        try:
            raw = await self.gpt.ask(gpt_event)
            actions = BotActionParser.parse_and_sort(raw)

        except Exception as e:
            print(f"[⚠️] Ошибка при запросе к GPT: {e}")
            return

        await actions_userbot(actions=actions, message=self.message, chat_id=chat_id, interaction=self.interaction)

        print(f"[✅] Батч из {len(messages)} сообщений обработан.")


def extract_sticker_emoji(msg: Message) -> str | None:
    """
    Универсально извлекает эмодзи (alt) из стикера Telegram-сообщения.
    
    :param msg: Объект Message из Telethon
    :return: Строка с эмодзи или None
    """
    if not isinstance(msg.media, MessageMediaDocument):
        return None

    document = msg.media.document
    if not document or not hasattr(document, 'attributes'):
        return None

    for attr in document.attributes:
        if isinstance(attr, DocumentAttributeSticker):
            return attr.alt  # может быть None
    return None

async def new_message(event, gpt: OpenRouterService):
    logger = Logger(user_id=event.chat_id)

    if event.photo:
            img_bytes = await event.download_media(bytes)
            img_description = await gpt.describe(image_bytes=img_bytes, image_description=event.text)
            message = ImageLog(index=event.id, sender="user", text=event.text, image_description=img_description)
            logger.log(message)

    elif event.is_reply:
            message = ReplyLog(index=event.id, sender="user", text=event.text, reply_to=event.reply_to_msg_id)
            logger.log(message)

    elif isinstance(event.media, MessageMediaDocument):
            doc = event.media.document
            if doc and any(isinstance(attr, DocumentAttributeSticker) for attr in doc.attributes or []):
                if(extract_sticker_emoji(event) != None and extract_sticker_emoji(event) != ""):
                    log_event = StickerLog(index=event.id, sender="user", emojy=extract_sticker_emoji(event))
                    logger.log(log_event)
                else:
                    return
        
    else:
        print("ELSE")
        message = MessageLog(index=event.id, sender="user", text=event.text)
        logger.log(message)

async def actions_userbot(actions, message, chat_id, interaction):
    for action in actions:
        try:
            act_type = action['action']

            if act_type == 'react':
                await message.react(chat_id=chat_id, msg_id=action['message_id'], emoji=action['emoji'])

            elif act_type == 'reply':
                await interaction.simulate_typing(chat_id=chat_id, message=action['text'])
                await message.reply(chat_id=chat_id, text=action['text'], reply_to_msg_id=action['message_id'])

            elif act_type == 'send':
                await interaction.simulate_typing(chat_id=chat_id, message=action['text'])
                await message.send(chat_id=chat_id, text=action['text'])

            await asyncio.sleep(random.uniform(0.5, 1.5))

        except Exception as e:
            print(f"[⚠️] Ошибка при выполнении действия '{action}': {e}")

        await update_in_chat(chat_id)