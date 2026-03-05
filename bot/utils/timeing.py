import random

def estimate_reading_time(text: str) -> float:
    chars_per_sec = random.uniform(15, 23)
    return round(len(text) / chars_per_sec, 2)


def estimate_typing_time(text: str) -> float:
    chars_per_sec = random.uniform(5, 7)
    return round(len(text) / chars_per_sec, 2)
