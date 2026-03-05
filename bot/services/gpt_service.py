import aiohttp
import os
import os
import json
import requests
import random
import base64

promt_img_analis = """Проанализируй это изображение и составь как можно более полное и детальное описание. 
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

def convert_to_chat_roles(messages_list):
    chat_messages = []

    for msg in messages_list:
        msg_type = msg.get("type")
        
        # Пропускаем всё, кроме нужного
        if msg_type not in {"message", "reply", "emoji", "img", "sticker"}:
            continue  

        if msg_type == "emoji":
            # Это реакция от Алисы на конкретное сообщение
            role = os.getenv("NAME_BOT")
            target_id = msg.get("target_index")
            emoji = msg.get("emoji", "❓")
            content = f"(реакция на сообщение {target_id}): {emoji}"

            chat_messages.append({
                "role": role,
                "content": content,
                "message_id": f"reaction_to_{target_id}",
                "timestamp": msg["timestamp"]
            })

        elif msg_type == "sticker":
            role = "user" if msg["sender"] == "user" else os.getenv("NAME_BOT")
            chat_messages.append({
                "role": role,
                "content": role + " отправил эмодзи " + msg["emojy"],
                "message_id": msg["message_id"],
                "timestamp": msg["timestamp"]
            })

        elif msg_type == "img":
            # Это изображение
            role = "user" if msg["sender"] == "user" else os.getenv("NAME_BOT")
            chat_messages.append({
                "role": role,
                "content": f"user скинул фотографию/фотографии, с припиской {msg["text"]} на нем видит: " + msg["image_description"],
                "message_id": msg["message_id"],
                "timestamp": msg["timestamp"]
            })

        elif msg_type == "reply":
            # Это ответ на сообщение
            role = "user" if msg["sender"] == "user" else os.getenv("NAME_BOT")
            chat_messages.append({
                "role": role,
                "content": f"Ответ на сообщение {msg["reply_to"]}: " + msg["text"],
                "message_id": msg["message_id"],
                "timestamp": msg["timestamp"]
            })

        else:
            # message или reply
            role = "user" if msg["sender"] == "user" else os.getenv("NAME_BOT")
            chat_messages.append({
                "role": role,
                "content": msg["text"],
                "message_id": msg["message_id"],
                "timestamp": msg["timestamp"]
            })

    return chat_messages

def load_user_context(user_id: int, base_dir: str = "logs") -> list:
    filename = os.path.join(base_dir, f"{user_id}.json")
    
    if not os.path.isfile(filename):
        print(f"[⚠] Файл для пользователя {user_id} не найден.")
        return []

    with open(filename, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            if isinstance(data, list):
                return data
            else:
                print("[⚠] Файл загружен, но данные не список.")
                return []
        except json.JSONDecodeError as e:
            print(f"[⚠] Ошибка разбора JSON: {e}")
            return []

def build_prompt_from_txt():
    # Получаем имя бота из env
    name_bot = os.getenv("NAME_BOT", "Алиса")  # запасной вариант на случай отсутствия

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    prompts_folder = os.path.join(project_root, "prompts")

    parts = []

    for name in [
        "context_decoder_system_prompt.txt",
        "constraints.txt",
        "goal.txt",
        "Alisa/biography.txt",
        "Alisa/personality.txt",
        "Alisa/behavior.txt",
        "Alisa/style_mirroring.txt",
        "Alisa/style.txt",
        "boundaries.txt",
        "filters.txt",
        "Alisa/response_scenarios.txt",
        "system_reply.txt",
        "first_contact_prompt.txt"
    ]:
        path = os.path.join(prompts_folder, name)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                content = f.read().strip()
                # Замена плейсхолдера {{character}} на имя бота
                content = content.replace("{{character}}", name_bot)
                parts.append(content)
        else:
            print(f"[❌ Нет файла]: {name}")

    return "\n\n".join(parts)

class OpenRouterService:
    def __init__(self, api_key: str, model: str = "openai/gpt-5-mini", model_img: str = "openai/gpt-5-mini"):
        
        self.api_key = api_key
        self.model = model
        self.model_img = model_img
    async def ask(self, event) -> str:
        prompt = build_prompt_from_txt()

        # Универсальный user_id
        user_id = getattr(event, 'user_id', None) or \
                getattr(getattr(event, 'from_id', None), 'user_id', None) or \
                getattr(event, 'sender_id', None)

        if not user_id:
            raise Exception("[⚠️] user_id не определён: event не содержит from_id/sender_id/user_id")

        message_history = load_user_context(user_id)

        chat_history = convert_to_chat_roles(message_history)

        chat_history_str = ""
        for msg in chat_history:
            chat_history_str += (
                f"{msg['role']} (id: {msg['message_id']}, time: {msg['timestamp']}): {msg['content']}\n"
            )

        print(chat_history_str)

        full_prompt = (
            "‼️ ТЫ — логика телеграм собеседника. Отвечай СТРОГО В ФОРМАТЕ JSON.\n\n"
            f"{prompt.strip()}\n\n"
            "📥 ИСТОРИЯ ПЕРЕПИСКИ С ПОЛЬЗОВАТЕЛЕМ:\n"
            '''Ты обязана учитывать память (старые сообщения и факты) при ответах. 
                Если собеседник ссылается на прошлое, ищи это в памяти. 
                Никогда не отвечай "не помню" — вместо этого используй факты из памяти 
                или признайся, что сомневаешься.
            '''
            f"{chat_history_str.strip()}\n\n"
            "📏 ПРАВИЛА ДЛЯ ОТВЕТА:\n"
            "- ОТВЕЧАЙ ТОЛЬКО НА ПОСЛЕНДНИЕ СООБЩЕНИЯ СОБЕСЕДНИКА, ТЕ ЧТО ОСТАЛИСЬ БЕЗ ОТВЕТА\n"
            "- НИКОГДА не выдумывай ID и не заменяй их на текст\n"
            "- ЕСЛИ ответ не короткий, разбей его на несколько сообщений, желательно чтобы каждое сообщение было 1-2 предложения в длину\n"
            "- ВСЕГДА возвращай JSON вида: {{ \"actions\": [...] }}\n"
        )


        messages = [
            {"role": "system", "content": full_prompt},
            {"role": "user", "content": "Продолжай диалог от лица " + os.getenv("NAME_BOT") + "Внимательно прочти все сообщения и учитывай весь контекст переписки. Это самая главная задача. История переписки:" + chat_history_str }
        ]

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.95,
            "max_tokens": 4096,
            "top_p": 0.95,
            "response_format": {"type": "json_object"}
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://openrouter.ai/api/v1/chat/completions",
                json=data,
                headers=headers
            ) as resp:
                result = await resp.json()
                #print("[📤] Ответ от GPT:", result)

        if "choices" not in result:
            error_msg = result.get("error", {}).get("message", "Неизвестная ошибка")
            raise Exception(f"[OpenRouter ошибка] {error_msg}")

        return result['choices'][0]['message']['content']
    async def describe(self, image_bytes: bytes, image_description: str) -> str:
        image_base64 = base64.b64encode(image_bytes).decode("utf-8")

        payload = {
            "model": self.model_img,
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
                            "text": f"Фото с подписью: {image_description}.\nДоп. инструкция: {promt_img_analis}"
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
