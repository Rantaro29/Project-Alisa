import os
import json
from bot.loggers.events import LogEvent


class Logger:
    def __init__(self, user_id: int, log_dir: str = "logs"):
        self.user_id = user_id
        self.file_path = os.path.join(log_dir, f"{user_id}.json")
        os.makedirs(log_dir, exist_ok=True)
        if not os.path.exists(self.file_path):
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump([], f, ensure_ascii=False, indent=2)

    def log(self, event: LogEvent):
        """
        Добавляет событие в лог. Индекс должен быть указан в объекте `event`.
        """
        try:
            if os.path.getsize(self.file_path) == 0:
                logs = []
            else:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    logs = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            logs = []

        logs.append(event.to_dict())

        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(logs, f, ensure_ascii=False, indent=2)
