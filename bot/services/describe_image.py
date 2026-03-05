import base64
import requests

text = """Проанализируй это изображение и составь как можно более полное и детальное описание. 
Твоя задача — описать всё, что действительно видно на изображении, без домыслов. 
Ответь строго на русском языке. Не используй английский или другие языки.

Если на изображении есть человек или люди:
– Опиши их внешность максимально подробно: пол, возраст (приблизительно), телосложение, цвет кожи, прическу, одежду, обувь, аксессуары, позу, выражение лица, направление взгляда.
– Укажи, чем они заняты (если это понятно), их настроение или эмоции.
– Если в кадре несколько людей — опиши каждого отдельно.

Если на изображении нет людей:
– Опиши объекты, животных, текст, фон, композицию, действия (если есть движение), атмосферу.
– Уточни, где находится каждый элемент (на переднем/заднем плане, слева/справа и т.п.)
– Если присутствует текст — процитируй его.
– Если есть логотипы, интерфейсы, бренды — укажи их.

Не упускай ни одной важной детали. Если изображение нечёткое или неоднозначное, честно об этом сообщи.
Если не можешь что-то определить точно, просто опиши, что именно вызывает сомнения.
Избегай общих фраз и предположений. Твоя цель — максимально точное и полное описание того, что видно на изображении."""

class ClaudeImageDescriber:
    def __init__(self, api_key: str, model: str = "anthropic/claude-3-haiku"):
        self.api_key = api_key
        self.model = model
        self.prompt = text

    def describe(self, image_bytes: bytes) -> str:
        image_base64 = base64.b64encode(image_bytes).decode("utf-8")

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_base64}"
                            }
                        },
                        {
                            "type": "text",
                            "text": self.prompt
                        }
                    ]
                }
            ]
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost",
            "X-Title": "Userbot Claude Describer"
        }

        response = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload)

        if response.ok:
            return response.json()["choices"][0]["message"]["content"]
        else:
            raise RuntimeError(f"Ошибка OpenRouter: {response.status_code}: {response.text}")
