from telethon.tl.functions.messages import SendReactionRequest
from telethon.tl.types import ReactionEmoji
from bot.loggers.logger import Logger
from bot.loggers.events import MessageLog, ReplyLog, EmojiLog
from dotenv import load_dotenv
import os

class MessageService:

    
    def __init__(self, client):
        self.client = client
        load_dotenv()

    async def send(self, chat_id: int, text: str):
        logger = Logger(user_id=chat_id)
        text = transform_text(text)
        message = await self.client.send_message(chat_id, text)
        log_message = MessageLog(index=message.id, sender=os.getenv("NAME_BOT"), text=text)
        
        logger.log(log_message)
        
        return message

    async def reply(self, chat_id: int, reply_to_msg_id: int, text: str):
        logger = Logger(user_id=chat_id)
        text = transform_text(text)
        reply = await self.client.send_message(chat_id, text, reply_to=reply_to_msg_id)
        log_reply = ReplyLog(index=reply.id, sender=os.getenv("NAME_BOT"), text=text, reply_to=reply_to_msg_id)

        logger.log(log_reply)
        return reply

    async def react(self, chat_id: int, msg_id: int, emoji: str):
        await self.client(SendReactionRequest(
            peer=chat_id,
            msg_id=msg_id,
            reaction=[ReactionEmoji(emoticon=emoji)],
            big=True
        ))

        logger = Logger(user_id=chat_id)
        log_emoji = EmojiLog(emoji=emoji, target_index=msg_id)
        logger.log(log_emoji)


import re


def transform_text(s: str) -> str:
    if not s:
        return s

    # Функция для замены первой буквы на строчную
    def lower_first_letter(sentence: str) -> str:
        sentence = sentence.strip()
        if not sentence:
            return sentence
        return sentence[0].lower() + sentence[1:]

    # Разбиваем по знакам конца предложений, сохраняя разделители
    parts = re.split(r'([.!?])', s)

    transformed = []
    for i in range(0, len(parts), 2):
        sentence = parts[i].strip()
        delimiter = parts[i+1] if i+1 < len(parts) else ''
        if sentence:
            transformed.append(lower_first_letter(sentence) + delimiter + " ")
        else:
            transformed.append(delimiter + " ")

    s = "".join(transformed).strip()

    # Убираем точку в конце
    if s.endswith('.'):
        s = s[:-1]

    # Все замены
    replacements = {
            '—': '-',      # длинное тире
            '–': '-',      # среднее тире
            '−': '-',      # минус
            '«': '"',      # ёлочки в обычные кавычки
            '»': '"',
            '“': '"',
            '”': '"',
            '‘': "'",
            '’': "'",
            '. . .': '...',  # многоточие
            'TikTok': 'тт',
            'Telegram': 'тг',
            'WhatsApp': 'вацап',
            'Instagram': 'инста',
            'YouTube': 'ютуб',
            'Facebook': 'фб',
            'ВКонтакте': 'вк',
            'ВК': 'вк'
        }

    for old, new in replacements.items():
        s = s.replace(old, new)

    return s