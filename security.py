import os
import time
from collections import defaultdict
from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

RATE_LIMIT_REQUESTS = 30
RATE_LIMIT_WINDOW_SEC = 60

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

# Завантаження ключів із змінної середовища або дефолтних значень
def _load_api_keys() -> dict[str, str]:
    raw = os.getenv("API_KEYS", "maxym-secret-key-2026:admin,teacher-test-key:reviewer")
    keys = {}
    for pair in raw.split(","):
        if ":" in pair:
            k, owner = pair.strip().split(":", 1)
            keys[k.strip()] = owner.strip()
    return keys


API_KEYS = _load_api_keys()

# Зберігає часові мітки (timestamps) запитів для кожного ключа
_request_timestamps: dict[str, list[float]] = defaultdict(list)


def get_key_owner(api_key: str | None) -> str:
    if not api_key:
        return "anonymous"
    return API_KEYS.get(api_key, "invalid_key")


def verify_api_key(api_key: str | None = Security(api_key_header)) -> str:
    # 1. Перевірка наявності та валідності ключа -> 401
    if not api_key or api_key not in API_KEYS:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key")

    # 2. Перевірка Rate Limit -> 429
    now = time.time()
    timestamps = _request_timestamps[api_key]
    # Залишаємо лише запити за останні 60 секунд
    _request_timestamps[api_key] = [t for t in timestamps if now - t < RATE_LIMIT_WINDOW_SEC]

    if len(_request_timestamps[api_key]) >= RATE_LIMIT_REQUESTS:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded: max {RATE_LIMIT_REQUESTS} requests per {RATE_LIMIT_WINDOW_SEC}s",
        )

    _request_timestamps[api_key].append(now)
    return API_KEYS[api_key]