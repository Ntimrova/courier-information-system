"""Геокодування адрес через Nominatim (OpenStreetMap) - безкоштовно, без ключа.

Якщо сервіс недоступний або адресу не розпізнано, повертаємо None: замовлення
все одно створюється, просто без точки на карті. Геокодування - зручність,
а не умова роботи системи.
"""

from __future__ import annotations

import logging
import re
import time

import httpx

logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
# HTTP-заголовки мають бути ASCII: кирилиця тут ламала запит і геокодування мовчки не працювало.
USER_AGENT = "courier-information-system-student-project/1.0 (contact: admin@courier.ua)"

#: Політика Nominatim - не частіше за один запит на секунду.
MIN_INTERVAL_S = 1.1
_last_request_at = 0.0
REQUEST_TIMEOUT_S = 5.0

#: Кеш успішних відповідей: одна адреса не мусить щоразу ходити в Nominatim
#: (політика сервісу - не частіше за 1 запит на секунду).
_cache: dict[str, tuple[float, float]] = {}

#: Адреси, яких не знайшли: не смикаємо сервіс повторно наступні кілька хвилин.
_misses: dict[str, float] = {}
MISS_TTL_S = 600.0


_ABBREVIATIONS = (
    (re.compile(r"\bвул\.?\s", re.I), "вулиця "),
    (re.compile(r"\bпр-т\.?\s|\bпр\.\s|\bпросп\.?\s", re.I), "проспект "),
    (re.compile(r"\bбул\.?\s|\bб-р\.?\s", re.I), "бульвар "),
    (re.compile(r"\bпров\.?\s", re.I), "провулок "),
    (re.compile(r"\bпл\.?\s", re.I), "площа "),
)
#: Частини адреси, які не допомагають знайти будинок на карті.
_UNIT = re.compile(r",?\s*(кв|квартира|оф|офіс|під'їзд|підїзд|поверх|п)\.?\s*\d+\w*", re.I)
_CITY_PREFIX = re.compile(r"^\s*(м|місто)\.?\s+", re.I)


def normalize_address(address: str) -> str:
    """Розкриває скорочення й прибирає квартиру/офіс: Nominatim краще знаходить повну форму."""
    result = _UNIT.sub("", address.strip())
    result = _CITY_PREFIX.sub("", result)
    for pattern, replacement in _ABBREVIATIONS:
        result = pattern.sub(replacement, result)
    return re.sub(r"\s+", " ", result).strip(" ,")


def geocode_address(address: str, *, country: str = "ua") -> tuple[float, float] | None:
    """Повертає (lat, lng) для адреси або None."""
    key = f"{country}:{address.strip().casefold()}"
    if key in _cache:
        return _cache[key]
    if time.monotonic() - _misses.get(key, -MISS_TTL_S) < MISS_TTL_S:
        return None
    global _last_request_at
    wait = MIN_INTERVAL_S - (time.monotonic() - _last_request_at)
    if wait > 0:
        time.sleep(wait)
    _last_request_at = time.monotonic()
    try:
        response = httpx.get(
            NOMINATIM_URL,
            params={
                "q": normalize_address(address),
                "format": "json",
                "limit": 1,
                "countrycodes": country,
            },
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT_S,
        )
        response.raise_for_status()
        results = response.json()
        if not results:
            _misses[key] = time.monotonic()
            return None
        coords = float(results[0]["lat"]), float(results[0]["lon"])
        _cache[key] = coords
        return coords
    except Exception:  # noqa: BLE001
        logger.warning("Не вдалося геокодувати адресу: %s", address, exc_info=True)
        _misses[key] = time.monotonic()
        return None
