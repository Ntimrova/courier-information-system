"""Геокодування адрес через Nominatim (OpenStreetMap) - безкоштовно, без ключа.

Якщо сервіс недоступний або адресу не розпізнано, повертаємо None: замовлення
все одно створюється, просто без точки на карті. Геокодування - зручність,
а не умова роботи системи.
"""

from __future__ import annotations

import logging

import httpx

logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "courier-information-system-student-project/1.0 (контакт: admin@courier.ua)"
REQUEST_TIMEOUT_S = 5.0


def geocode_address(address: str, *, country: str = "ua") -> tuple[float, float] | None:
    """Повертає (lat, lng) для адреси або None."""
    try:
        response = httpx.get(
            NOMINATIM_URL,
            params={"q": address, "format": "json", "limit": 1, "countrycodes": country},
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT_S,
        )
        response.raise_for_status()
        results = response.json()
        if not results:
            return None
        return float(results[0]["lat"]), float(results[0]["lon"])
    except Exception:  # noqa: BLE001
        logger.warning("Не вдалося геокодувати адресу: %s", address, exc_info=True)
        return None
