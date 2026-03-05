# bot/loggers/events.py

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict

class LogEvent(ABC):
    def __init__(self, event_type: str):
        self.type = event_type
        self.timestamp = datetime.utcnow().isoformat()

    @abstractmethod
    def to_dict(self) -> Dict: pass

class MessageLog(LogEvent):
    def __init__(self, index: int, sender: str, text: str):
        super().__init__("message")
        self.index = index
        self.sender = sender
        self.text = text

    def to_dict(self):
        return {
            "type": self.type,
            "message_id": self.index,
            "sender": self.sender,
            "timestamp": self.timestamp,
            "text": self.text
        }

class ReplyLog(MessageLog):
    def __init__(self, index: int, sender: str, text: str, reply_to: int):
        super().__init__(index, sender, text)
        self.type = "reply"
        self.reply_to = reply_to

    def to_dict(self):
        data = super().to_dict()
        data["type"] = self.type
        data["reply_to"] = self.reply_to
        return data

class EmojiLog(LogEvent):
    def __init__(self, emoji: str, target_index: int):
        super().__init__("emoji")
        self.emoji = emoji
        self.target_index = target_index

    def to_dict(self):
        return {
            "type": self.type,
            "timestamp": self.timestamp,
            "emoji": self.emoji,
            "target_index": self.target_index
        }

class ImageLog(LogEvent):
    def __init__(self, index: int, sender: str, text: str, image_description: str, timestamp: str = None):
        super().__init__("img")
        self.index = index
        self.sender = sender
        self.text = text  # подпись (caption)
        self.image_description = image_description  # описание фото

        if timestamp:
            self.timestamp = timestamp

    def to_dict(self):
        return {
            "type": self.type,
            "message_id": self.index,
            "sender": self.sender,
            "timestamp": self.timestamp,
            "text": self.text,
            "image_description": self.image_description
        }

class StickerLog(LogEvent):
    def __init__(self, index: int, sender: str, emojy: str):
        super().__init__("sticker")
        self.index = index
        self.sender = sender
        self.emojy = emojy

    def to_dict(self):
        return {
            "type": self.type,
            "message_id": self.index,
            "sender": self.sender,
            "timestamp": self.timestamp,
            "emojy": self.emojy
        }