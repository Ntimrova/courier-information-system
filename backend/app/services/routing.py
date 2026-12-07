"""Маршрутизація по дорогах через OSRM.

Публічний демо-сервер OSRM безкоштовний і не потребує ключа. Якщо він
недоступний (або routing_enabled=false), система не ламається: повертаємо None,
а виклик підставляє відстань по прямій.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx

from app.core.config import settings
from app.services.geo import haversine_km

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT_S = 6.0
USER_AGENT = "courier-information-system-student-project/1.0"

#: Поправка «по дорогах / по прямій», коли реальний маршрут отримати не вдалося.
STRAIGHT_LINE_ROAD_FACTOR = 1.3


@dataclass(frozen=True)
class RoadRoute:
    distance_km: float
    duration_min: float
    geometry: list[tuple[float, float]]


def road_route(points: list[tuple[float, float]]) -> RoadRoute | None:
    """Маршрут по дорогах через усі точки (lat, lng) у заданому порядку."""
    if len(points) < 2 or not settings.routing_enabled:
        return None
    coords = ";".join(f"{lng:.6f},{lat:.6f}" for lat, lng in points)
    url = f"{settings.osrm_url.rstrip('/')}/route/v1/driving/{coords}"
    try:
        response = httpx.get(
            url,
            params={"overview": "full", "geometries": "geojson"},
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT_S,
        )
        response.raise_for_status()
        data = response.json()
        if data.get("code") != "Ok" or not data.get("routes"):
            return None
        route = data["routes"][0]
        # GeoJSON віддає [lng, lat]; Leaflet очікує [lat, lng].
        geometry = [(lat, lng) for lng, lat in route["geometry"]["coordinates"]]
        return RoadRoute(
            distance_km=round(route["distance"] / 1000, 2),
            duration_min=round(route["duration"] / 60, 1),
            geometry=geometry,
        )
    except Exception:  # noqa: BLE001
        logger.warning("OSRM недоступний, використовую пряму лінію", exc_info=True)
        return None


def road_distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Відстань між двома точками по дорогах; без OSRM - по прямій з поправкою."""
    route = road_route([(lat1, lng1), (lat2, lng2)])
    if route is not None:
        return route.distance_km
    return round(haversine_km(lat1, lng1, lat2, lng2) * STRAIGHT_LINE_ROAD_FACTOR, 2)
