# bot/services/online_scheduler.py

import asyncio
import random
from datetime import datetime, time, timedelta

# ========== Конфигурационные переменные ==========
# Временной диапазон "захода/выхода" в режиме online
MIN_ONLINE_DURATION = 3     # Мин. сколько минут бот будет онлайн
MAX_ONLINE_DURATION = 12    # Макс. сколько минут бот будет онлайн

MIN_OFFLINE_BREAK = 1       # Мин. перерыв в минутах в режиме online-блока
MAX_OFFLINE_BREAK = 3      # Макс. перерыв в минутах в режиме online-блока

# Функция определения текущего временного блока с учетом погрешности
def get_adjusted_schedule(day: str) -> tuple[time, time]:
    if day in {"monday", "tuesday", "wednesday", "thursday", "friday"}:
        start = time(0, 0)
        end = time(23, 0)
    else:
        start = time(0, 0)
        end = time(23, 0)  

    # Смещение в пределах погрешности
    early_start_minutes = random.randint(0, 37)  # до 30 минут раньше
    late_end_minutes = random.randint(0, 74)    # до 2 часов позже

    adjusted_start = (datetime.combine(datetime.today(), start) - timedelta(minutes=early_start_minutes)).time()
    end_dt = datetime.combine(datetime.today(), end)
    if end < start:
        end_dt += timedelta(days=1)  # если конец — на следующий день
    adjusted_end = (end_dt + timedelta(minutes=late_end_minutes)).time()

    return adjusted_start, adjusted_end

async def scheduler(bot):  # bot: TelegramBot
    adjusted_times = {}
    next_toggle_time = None
    currently_online = False

    while True:
        now = datetime.now()
        day = now.strftime("%A").lower()
        current_time = now.time()

        # Обновление расписания
        if day not in adjusted_times:
            adjusted_start, adjusted_end = get_adjusted_schedule(day)
            adjusted_times = {day: (adjusted_start, adjusted_end)}
        else:
            adjusted_start, adjusted_end = adjusted_times[day]

        # Проверка нахождения в блоке
        if adjusted_start <= adjusted_end:
            in_block = adjusted_start <= current_time <= adjusted_end
        else:
            in_block = current_time >= adjusted_start or current_time <= adjusted_end

        # Логика поведения в онлайн-блоке
        if in_block:
            if next_toggle_time is None or datetime.now() >= next_toggle_time:
                if currently_online:
                    await bot.set_offline()
                    currently_online = False
                    sleep_minutes = random.randint(MIN_OFFLINE_BREAK, MAX_OFFLINE_BREAK)
                else:
                    sleep_minutes = random.randint(MIN_ONLINE_DURATION, MAX_ONLINE_DURATION)
                    await bot.set_online(sleep_minutes * 60)
                    currently_online = True

                print("sleep_minutes: ", sleep_minutes)
                next_toggle_time = datetime.now() + timedelta(minutes=sleep_minutes)

        else:
            # За пределами онлайнового блока — обязательно оффлайн
            if bot.is_online:
                await bot.set_offline()
            currently_online = False
            next_toggle_time = None

        await asyncio.sleep(60)
