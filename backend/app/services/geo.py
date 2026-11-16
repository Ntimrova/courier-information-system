"""Геометрія для маршруту кур'єра: відстань і порядок зупинок.

Повноцінна оптимізація маршруту (TSP) для денного навантаження локальної
компанії - зайва складність. Евристика найближчого сусіда дає прийнятний
маршрут за прості обчислення, без зовнішніх картографічних API.
"""

from __future__ import annotations

from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Відстань між двома точками по прямій (велике коло)."""
    phi1, phi2 = radians(lat1), radians(lat2)
    d_phi = radians(lat2 - lat1)
    d_lambda = radians(lng2 - lng1)
    a = sin(d_phi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(a))


def nearest_neighbor_order(points: list[tuple[int, float, float]]) -> list[int]:
    """Порядок індексів `points` за евристикою найближчого сусіда.

    Починає з першого елемента списку (найстаріше замовлення) і щоразу
    обирає найближчу ще не відвідану точку.
    """
    if not points:
        return []

    remaining = list(points)
    order: list[int] = []

    current = remaining.pop(0)
    order.append(current[0])

    while remaining:
        nearest_idx = min(
            range(len(remaining)),
            key=lambda i: haversine_km(current[1], current[2], remaining[i][1], remaining[i][2]),
        )
        current = remaining.pop(nearest_idx)
        order.append(current[0])

    return order


def route_total_distance_km(points_in_order: list[tuple[float, float]]) -> float:
    """Сумарна довжина маршруту між послідовними точками."""
    total = 0.0
    for (lat1, lng1), (lat2, lng2) in zip(points_in_order, points_in_order[1:], strict=False):
        total += haversine_km(lat1, lng1, lat2, lng2)
    return round(total, 2)
