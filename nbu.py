import time
import httpx

NBU_URL = "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json"
CACHE_TTL_SECONDS = 3600  # 1 година

_cache = {
    "rates": None,
    "fetched_at": 0.0,
}


def get_nbu_rates() -> dict:
    now = time.time()

    # Кеш свіжий, не навантажуємо API НБУ зайвими запитами
    if _cache["rates"] and (now - _cache["fetched_at"] < CACHE_TTL_SECONDS):
        return {
            "rates": _cache["rates"],
            "source": "cache",
            "fetched_at": int(_cache["fetched_at"]),
        }

    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(NBU_URL)
            resp.raise_for_status()
            data = resp.json()

        rates = {}
        for item in data:
            if item.get("cc") in ("USD", "EUR"):
                rates[item["cc"]] = item["rate"]

        if "USD" not in rates or "EUR" not in rates:
            raise ValueError("Missing USD or EUR in NBU response")

        _cache["rates"] = rates
        _cache["fetched_at"] = now
        return {
            "rates": rates,
            "source": "nbu_live",
            "fetched_at": int(now),
        }
    except Exception:
        # НБУ недоступний, повертаєм старий курс із памяті
        if _cache["rates"]:
            return {
                "rates": _cache["rates"],
                "source": "stale_cache",
                "fetched_at": int(_cache["fetched_at"]),
            }
        raise