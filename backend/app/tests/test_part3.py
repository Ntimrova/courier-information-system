"""Тести частини 3: тарифи, оплата, сповіщення, підтвердження доставки,
напівавтоматичне призначення, аналітика й маршрутизація по дорогах."""

from __future__ import annotations

from datetime import time
from decimal import Decimal

import httpx
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.enums import DeliveryType, PackageSize, VehicleType
from app.models.courier_profile import CourierProfile
from app.models.order import Order
from app.models.tariff import Tariff
from app.schemas.billing import luhn_valid
from app.services.pricing import calculate_price
from app.tests.conftest import auth_headers
from app.tests.test_delivery import advance_to_waiting, create_order_as

PNG = "data:image/png;base64,iVBORw0KGgo="
BASE = "/api/v1"


def make_tariff() -> Tariff:
    return Tariff(
        id=1,
        base_fee=Decimal("50"),
        per_kg=Decimal("5"),
        per_km=Decimal("8"),
        size_small_multiplier=Decimal("1.0"),
        size_medium_multiplier=Decimal("1.2"),
        size_large_multiplier=Decimal("1.5"),
        express_multiplier=Decimal("1.5"),
        min_price=Decimal("60"),
    )


def add_profile(
    session: Session, user, vehicle=VehicleType.CAR, zone="Київ", limit=20  # noqa: ANN001
) -> None:
    session.add(
        CourierProfile(
            user_id=user.id,
            vehicle_type=vehicle,
            work_zone=zone,
            shift_start=time(9, 0),
            shift_end=time(18, 0),
            max_daily_orders=limit,
        )
    )
    session.commit()


def to_in_transit(client: TestClient, order_id: int, dispatcher, courier) -> None:  # noqa: ANN001
    advance_to_waiting(client, order_id, dispatcher.email)
    r = client.post(
        f"{BASE}/orders/{order_id}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, dispatcher.email),
    )
    assert r.status_code == 200, r.text
    headers = auth_headers(client, courier.email)
    for target in ("PICKED_UP", "IN_TRANSIT"):
        r = client.post(
            f"{BASE}/orders/{order_id}/status", json={"status": target}, headers=headers
        )
        assert r.status_code == 200, r.text


# ---------------------------------------------------------------------------
# Тарифи
# ---------------------------------------------------------------------------


def test_price_formula_standard() -> None:
    result = calculate_price(
        make_tariff(),
        weight_kg=Decimal("2"),
        size=PackageSize.SMALL,
        delivery_type=DeliveryType.STANDARD,
        distance_km=10,
    )
    # 50 + 2*5 + 10*8 = 140
    assert result.total == Decimal("140.00")
    assert not result.distance_estimated


def test_price_formula_express_large() -> None:
    result = calculate_price(
        make_tariff(),
        weight_kg=Decimal("10"),
        size=PackageSize.LARGE,
        delivery_type=DeliveryType.EXPRESS,
        distance_km=5,
    )
    # (50 + 50 + 40) * 1.5 * 1.5 = 315
    assert result.total == Decimal("315.00")


def test_price_uses_default_distance_and_minimum() -> None:
    tariff = make_tariff()
    tariff.base_fee = Decimal("1")
    tariff.per_kg = Decimal("0")
    tariff.per_km = Decimal("1")
    result = calculate_price(
        tariff,
        weight_kg=Decimal("1"),
        size=PackageSize.SMALL,
        delivery_type=DeliveryType.STANDARD,
        distance_km=None,
    )
    assert result.distance_estimated
    assert result.total == Decimal("60.00")  # спрацював мінімум


def test_quote_endpoint(client: TestClient, customer) -> None:  # noqa: ANN001
    response = client.post(
        f"{BASE}/tariffs/quote",
        json={
            "package_weight": "2",
            "package_size": "SMALL",
            "delivery_type": "STANDARD",
            "distance_km": 10,
        },
        headers=auth_headers(client, customer.email),
    )
    assert response.status_code == 200, response.text
    assert Decimal(response.json()["total"]) == Decimal("140.00")


def test_only_admin_changes_tariff(
    client: TestClient, admin, dispatcher, customer  # noqa: ANN001
) -> None:
    for user in (dispatcher, customer):
        response = client.put(
            f"{BASE}/tariffs", json={"per_km": "10"}, headers=auth_headers(client, user.email)
        )
        assert response.status_code == 403

    response = client.put(
        f"{BASE}/tariffs", json={"per_km": "10"}, headers=auth_headers(client, admin.email)
    )
    assert response.status_code == 200
    assert Decimal(response.json()["per_km"]) == Decimal("10")


def test_order_gets_price_and_invoice(client: TestClient, customer) -> None:  # noqa: ANN001
    order = create_order_as(client, customer.email)
    # Координат немає (геокодування вимкнене): відстань оцінена в 5 км.
    # (50 + 1.5*5 + 5*8) * 1.0 = 97.5
    assert Decimal(order["price"]) == Decimal("97.50")
    assert order["invoice"]["status"] == "ISSUED"
    assert order["invoice"]["number"].startswith("INV-")


def test_price_recalculated_on_update_until_paid(client: TestClient, customer) -> None:  # noqa: ANN001
    order = create_order_as(client, customer.email)
    headers = auth_headers(client, customer.email)
    response = client.patch(
        f"{BASE}/orders/{order['id']}", json={"delivery_type": "EXPRESS"}, headers=headers
    )
    assert response.status_code == 200
    assert Decimal(response.json()["price"]) == Decimal("146.25")  # 97.5 * 1.5
    assert Decimal(response.json()["invoice"]["amount"]) == Decimal("146.25")


# ---------------------------------------------------------------------------
# Оплата
# ---------------------------------------------------------------------------

CARD = {
    "method": "CARD",
    "card_number": "4242 4242 4242 4242",
    "card_holder": "OLENA KLIENTENKO",
    "expiry": "12/40",
    "cvv": "123",
}


def test_luhn() -> None:
    assert luhn_valid("4242424242424242")
    assert not luhn_valid("4242424242424241")


def test_customer_pays_by_card(client: TestClient, customer) -> None:  # noqa: ANN001
    order = create_order_as(client, customer.email)
    headers = auth_headers(client, customer.email)
    response = client.post(f"{BASE}/orders/{order['id']}/payment", json=CARD, headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "PAID"
    assert body["card_last4"] == "4242"
    assert body["transaction_id"].startswith("TXN-")
    assert "card_number" not in body

    again = client.post(f"{BASE}/orders/{order['id']}/payment", json=CARD, headers=headers)
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "ALREADY_PAID"


def test_card_validation_errors(client: TestClient, customer) -> None:  # noqa: ANN001
    order = create_order_as(client, customer.email)
    headers = auth_headers(client, customer.email)
    for bad in (
        {**CARD, "card_number": "4242 4242 4242 4241"},
        {**CARD, "expiry": "01/20"},
        {**CARD, "cvv": "1"},
    ):
        response = client.post(f"{BASE}/orders/{order['id']}/payment", json=bad, headers=headers)
        assert response.status_code == 422


def test_declined_card(client: TestClient, customer) -> None:  # noqa: ANN001
    order = create_order_as(client, customer.email)
    headers = auth_headers(client, customer.email)
    response = client.post(
        f"{BASE}/orders/{order['id']}/payment",
        json={**CARD, "card_number": "4000 0000 0000 0002"},
        headers=headers,
    )
    assert response.status_code == 402
    assert response.json()["error"]["code"] == "PAYMENT_DECLINED"
    invoice = client.get(f"{BASE}/orders/{order['id']}/invoice", headers=headers).json()
    assert invoice["status"] == "ISSUED"


def test_cash_only_by_staff(client: TestClient, customer, dispatcher) -> None:  # noqa: ANN001
    order = create_order_as(client, customer.email)
    cash = {"method": "CASH"}
    denied = client.post(
        f"{BASE}/orders/{order['id']}/payment",
        json=cash,
        headers=auth_headers(client, customer.email),
    )
    assert denied.status_code == 403
    ok = client.post(
        f"{BASE}/orders/{order['id']}/payment",
        json=cash,
        headers=auth_headers(client, dispatcher.email),
    )
    assert ok.status_code == 200
    assert ok.json()["payment_method"] == "CASH"


def test_other_customer_cannot_see_invoice(
    client: TestClient, customer, other_customer  # noqa: ANN001
) -> None:
    order = create_order_as(client, customer.email)
    response = client.get(
        f"{BASE}/orders/{order['id']}/invoice", headers=auth_headers(client, other_customer.email)
    )
    assert response.status_code == 403


def test_cancel_paid_order_refunds_invoice(client: TestClient, customer) -> None:  # noqa: ANN001
    order = create_order_as(client, customer.email)
    headers = auth_headers(client, customer.email)
    client.post(f"{BASE}/orders/{order['id']}/payment", json=CARD, headers=headers)
    client.post(f"{BASE}/orders/{order['id']}/cancel", json={}, headers=headers)
    invoice = client.get(f"{BASE}/orders/{order['id']}/invoice", headers=headers).json()
    assert invoice["status"] == "REFUNDED"


def test_cancel_unpaid_order_cancels_invoice(client: TestClient, customer) -> None:  # noqa: ANN001
    order = create_order_as(client, customer.email)
    headers = auth_headers(client, customer.email)
    client.post(f"{BASE}/orders/{order['id']}/cancel", json={}, headers=headers)
    invoice = client.get(f"{BASE}/orders/{order['id']}/invoice", headers=headers).json()
    assert invoice["status"] == "CANCELLED"
    pay = client.post(f"{BASE}/orders/{order['id']}/payment", json=CARD, headers=headers)
    assert pay.status_code == 409


def test_invoice_list_scoped(
    client: TestClient, customer, other_customer, admin  # noqa: ANN001
) -> None:
    create_order_as(client, customer.email)
    create_order_as(client, other_customer.email)
    mine = client.get(f"{BASE}/invoices", headers=auth_headers(client, customer.email)).json()
    assert mine["meta"]["total"] == 1
    everything = client.get(f"{BASE}/invoices", headers=auth_headers(client, admin.email)).json()
    assert everything["meta"]["total"] == 2


# ---------------------------------------------------------------------------
# Сповіщення
# ---------------------------------------------------------------------------


def test_customer_notified_on_status_change(
    client: TestClient, customer, dispatcher  # noqa: ANN001
) -> None:
    order = create_order_as(client, customer.email)
    client.post(
        f"{BASE}/orders/{order['id']}/status",
        json={"status": "CONFIRMED"},
        headers=auth_headers(client, dispatcher.email),
    )
    headers = auth_headers(client, customer.email)
    unread = client.get(f"{BASE}/notifications/unread-count", headers=headers).json()
    assert unread["unread"] == 2  # «створено» і «підтверджено»

    everything = client.get(f"{BASE}/notifications?page_size=50", headers=headers).json()
    channels = {item["channel"] for item in everything["items"]}
    assert channels == {"IN_APP", "EMAIL", "SMS"}
    # Без SMTP-сервера email і SMS записуються як імітація.
    assert {i["status"] for i in everything["items"] if i["channel"] != "IN_APP"} == {"SIMULATED"}

    in_app = client.get(f"{BASE}/notifications?channel=IN_APP", headers=headers).json()
    first = in_app["items"][0]
    read = client.post(f"{BASE}/notifications/{first['id']}/read", headers=headers)
    assert read.json()["is_read"] is True
    assert client.get(f"{BASE}/notifications/unread-count", headers=headers).json()["unread"] == 1

    client.post(f"{BASE}/notifications/read-all", headers=headers)
    assert client.get(f"{BASE}/notifications/unread-count", headers=headers).json()["unread"] == 0


def test_courier_notified_on_assignment(
    client: TestClient, customer, dispatcher, courier  # noqa: ANN001
) -> None:
    order = create_order_as(client, customer.email)
    advance_to_waiting(client, order["id"], dispatcher.email)
    client.post(
        f"{BASE}/orders/{order['id']}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, dispatcher.email),
    )
    items = client.get(
        f"{BASE}/notifications?channel=IN_APP", headers=auth_headers(client, courier.email)
    ).json()["items"]
    assert len(items) == 1
    assert order["tracking_number"] in items[0]["subject"]


def test_cannot_read_foreign_notification(
    client: TestClient, customer, other_customer  # noqa: ANN001
) -> None:
    create_order_as(client, customer.email)
    item = client.get(
        f"{BASE}/notifications", headers=auth_headers(client, customer.email)
    ).json()["items"][0]
    response = client.post(
        f"{BASE}/notifications/{item['id']}/read",
        headers=auth_headers(client, other_customer.email),
    )
    assert response.status_code == 404


def test_payment_notifies_customer(client: TestClient, customer) -> None:  # noqa: ANN001
    order = create_order_as(client, customer.email)
    headers = auth_headers(client, customer.email)
    client.post(f"{BASE}/orders/{order['id']}/payment", json=CARD, headers=headers)
    subjects = [
        i["subject"] for i in client.get(f"{BASE}/notifications", headers=headers).json()["items"]
    ]
    assert any(s.startswith("Оплата замовлення") for s in subjects)


# ---------------------------------------------------------------------------
# Підтвердження доставки
# ---------------------------------------------------------------------------


def test_deliver_requires_signature_or_photo(
    client: TestClient, customer, dispatcher, courier  # noqa: ANN001
) -> None:
    order = create_order_as(client, customer.email)
    to_in_transit(client, order["id"], dispatcher, courier)
    response = client.post(
        f"{BASE}/orders/{order['id']}/deliver", json={}, headers=auth_headers(client, courier.email)
    )
    assert response.status_code == 422


def test_deliver_rejects_non_image(
    client: TestClient, customer, dispatcher, courier  # noqa: ANN001
) -> None:
    order = create_order_as(client, customer.email)
    to_in_transit(client, order["id"], dispatcher, courier)
    response = client.post(
        f"{BASE}/orders/{order['id']}/deliver",
        json={"signature_data": "data:text/html;base64,PHNjcmlwdD4="},
        headers=auth_headers(client, courier.email),
    )
    assert response.status_code == 422


def test_courier_delivers_with_proof(
    client: TestClient, customer, dispatcher, courier  # noqa: ANN001
) -> None:
    order = create_order_as(client, customer.email)
    to_in_transit(client, order["id"], dispatcher, courier)
    response = client.post(
        f"{BASE}/orders/{order['id']}/deliver",
        json={"signature_data": PNG, "photo_data": PNG, "note": "Залишили в консьєржа"},
        headers=auth_headers(client, courier.email),
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "DELIVERED"

    proof = client.get(
        f"{BASE}/orders/{order['id']}/proof", headers=auth_headers(client, customer.email)
    )
    assert proof.status_code == 200
    assert proof.json()["recipient_name"] == "Андрій Бондар"
    assert proof.json()["signature_data"] == PNG

    history = client.get(
        f"{BASE}/orders/{order['id']}/history", headers=auth_headers(client, customer.email)
    ).json()
    assert "підпис і фото" in history[-1]["comment"]


def test_other_courier_cannot_deliver(
    client: TestClient, customer, dispatcher, courier, second_courier  # noqa: ANN001
) -> None:
    order = create_order_as(client, customer.email)
    to_in_transit(client, order["id"], dispatcher, courier)
    response = client.post(
        f"{BASE}/orders/{order['id']}/deliver",
        json={"signature_data": PNG},
        headers=auth_headers(client, second_courier.email),
    )
    assert response.status_code == 403


def test_cannot_deliver_before_in_transit(
    client: TestClient, customer, dispatcher, courier  # noqa: ANN001
) -> None:
    order = create_order_as(client, customer.email)
    advance_to_waiting(client, order["id"], dispatcher.email)
    client.post(
        f"{BASE}/orders/{order['id']}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, dispatcher.email),
    )
    response = client.post(
        f"{BASE}/orders/{order['id']}/deliver",
        json={"signature_data": PNG},
        headers=auth_headers(client, courier.email),
    )
    assert response.status_code == 409


def test_proof_missing_returns_404(client: TestClient, customer) -> None:  # noqa: ANN001
    order = create_order_as(client, customer.email)
    response = client.get(
        f"{BASE}/orders/{order['id']}/proof", headers=auth_headers(client, customer.email)
    )
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Напівавтоматичне призначення
# ---------------------------------------------------------------------------


def test_suggestions_rank_zone_and_flag_unsuitable(
    client: TestClient, db_session, customer, dispatcher, courier, second_courier  # noqa: ANN001
) -> None:
    add_profile(db_session, courier, VehicleType.CAR, zone="Київ")
    add_profile(db_session, second_courier, VehicleType.ON_FOOT, zone="Львів")

    order = create_order_as(client, customer.email, package_weight="25", package_size="LARGE")
    advance_to_waiting(client, order["id"], dispatcher.email)

    items = client.get(
        f"{BASE}/orders/{order['id']}/courier-suggestions",
        headers=auth_headers(client, dispatcher.email),
    ).json()
    assert items[0]["courier"]["id"] == courier.id
    assert items[0]["eligible"] is True
    assert items[1]["courier"]["id"] == second_courier.id
    assert items[1]["eligible"] is False  # пішки з 25 кг велике відправлення не везуть


def test_suggestions_staff_only(client: TestClient, customer, courier) -> None:  # noqa: ANN001
    order = create_order_as(client, customer.email)
    for user in (customer, courier):
        response = client.get(
            f"{BASE}/orders/{order['id']}/courier-suggestions",
            headers=auth_headers(client, user.email),
        )
        assert response.status_code == 403


def test_auto_assign_picks_best(
    client: TestClient, db_session, customer, dispatcher, courier, second_courier  # noqa: ANN001
) -> None:
    add_profile(db_session, courier, VehicleType.CAR, zone="Київ")
    add_profile(db_session, second_courier, VehicleType.CAR, zone="Львів")
    order = create_order_as(client, customer.email)
    advance_to_waiting(client, order["id"], dispatcher.email)

    response = client.post(
        f"{BASE}/orders/{order['id']}/auto-assign", headers=auth_headers(client, dispatcher.email)
    )
    assert response.status_code == 200, response.text
    assert response.json()["courier_id"] == courier.id
    assert response.json()["status"] == "COURIER_ASSIGNED"


def test_auto_assign_respects_daily_limit(
    client: TestClient, db_session, customer, dispatcher, courier  # noqa: ANN001
) -> None:
    add_profile(db_session, courier, VehicleType.CAR, zone="Київ", limit=1)
    first = create_order_as(client, customer.email)
    second = create_order_as(client, customer.email)
    for order in (first, second):
        advance_to_waiting(client, order["id"], dispatcher.email)

    headers = auth_headers(client, dispatcher.email)
    ok = client.post(f"{BASE}/orders/{first['id']}/auto-assign", headers=headers)
    assert ok.status_code == 200
    full = client.post(f"{BASE}/orders/{second['id']}/auto-assign", headers=headers)
    assert full.status_code == 409
    assert full.json()["error"]["code"] == "NO_ELIGIBLE_COURIER"


def test_auto_assign_all_handles_queue(
    client: TestClient, db_session, customer, dispatcher, courier  # noqa: ANN001
) -> None:
    add_profile(db_session, courier, VehicleType.CAR, zone="Київ", limit=2)
    orders = [create_order_as(client, customer.email) for _ in range(3)]
    for order in orders:
        advance_to_waiting(client, order["id"], dispatcher.email)

    response = client.post(
        f"{BASE}/orders/auto-assign-all", headers=auth_headers(client, dispatcher.email)
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["assigned"] == 2
    assert body["skipped"] == 1


def test_auto_assign_all_forbidden_for_customer(client: TestClient, customer) -> None:  # noqa: ANN001
    response = client.post(
        f"{BASE}/orders/auto-assign-all", headers=auth_headers(client, customer.email)
    )
    assert response.status_code == 403


# ---------------------------------------------------------------------------
# Аналітика
# ---------------------------------------------------------------------------


def test_analytics_overview(
    client: TestClient, customer, dispatcher, courier, admin  # noqa: ANN001
) -> None:
    done = create_order_as(client, customer.email)
    to_in_transit(client, done["id"], dispatcher, courier)
    client.post(
        f"{BASE}/orders/{done['id']}/deliver",
        json={"signature_data": PNG},
        headers=auth_headers(client, courier.email),
    )
    cancelled = create_order_as(client, customer.email)
    client.post(
        f"{BASE}/orders/{cancelled['id']}/cancel",
        json={},
        headers=auth_headers(client, customer.email),
    )
    create_order_as(client, customer.email)

    response = client.get(f"{BASE}/analytics/overview", headers=auth_headers(client, admin.email))
    assert response.status_code == 200, response.text
    body = response.json()
    kpi = body["kpi"]
    assert kpi["total_orders"] == 3
    assert kpi["delivered"] == 1
    assert kpi["cancelled"] == 1
    assert kpi["active_orders"] == 1
    assert kpi["success_rate"] == 100.0
    assert Decimal(kpi["revenue_billed"]) == Decimal("195.00")  # два живі рахунки по 97.50
    assert Decimal(kpi["revenue_paid"]) == Decimal("0")
    assert len(body["by_day"]) == 30
    assert sum(point["orders"] for point in body["by_day"]) == 3
    assert len(body["by_hour"]) == 24
    assert sum(point["orders"] for point in body["by_hour"]) == 3
    statuses = {item["key"]: item["count"] for item in body["by_status"]}
    assert statuses["DELIVERED"] == 1 and statuses["CANCELLED"] == 1

    courier_row = next(c for c in body["couriers"] if c["courier_id"] == courier.id)
    assert courier_row["delivered"] == 1
    assert courier_row["assigned_total"] == 1
    assert courier_row["success_rate"] == 100.0


def test_analytics_forbidden_for_non_staff(
    client: TestClient, customer, courier  # noqa: ANN001
) -> None:
    for user in (customer, courier):
        headers = auth_headers(client, user.email)
        assert client.get(f"{BASE}/analytics/overview", headers=headers).status_code == 403
        assert client.get(f"{BASE}/analytics/export/orders", headers=headers).status_code == 403


def test_analytics_period_validation(client: TestClient, admin) -> None:  # noqa: ANN001
    headers = auth_headers(client, admin.email)
    bad = client.get(
        f"{BASE}/analytics/overview?date_from=2026-02-01&date_to=2026-01-01", headers=headers
    )
    assert bad.status_code == 422
    too_long = client.get(
        f"{BASE}/analytics/overview?date_from=2020-01-01&date_to=2026-01-01", headers=headers
    )
    assert too_long.status_code == 422


def test_csv_exports(client: TestClient, customer, admin) -> None:  # noqa: ANN001
    order = create_order_as(client, customer.email)
    headers = auth_headers(client, admin.email)

    orders_csv = client.get(f"{BASE}/analytics/export/orders", headers=headers)
    assert orders_csv.status_code == 200
    assert orders_csv.headers["content-type"].startswith("text/csv")
    assert "attachment" in orders_csv.headers["content-disposition"]
    text = orders_csv.content.decode("utf-8")
    assert text.startswith("﻿Номер;Створено")
    assert order["tracking_number"] in text
    assert "97.50" in text

    couriers_csv = client.get(f"{BASE}/analytics/export/couriers", headers=headers)
    assert couriers_csv.status_code == 200
    assert "Кур'єр;Призначено" in couriers_csv.content.decode("utf-8")


# ---------------------------------------------------------------------------
# Маршрут по дорогах
# ---------------------------------------------------------------------------


def set_coords(session: Session, order_id: int) -> None:
    order = session.get(Order, order_id)
    order.pickup_lat, order.pickup_lng = 50.4501, 30.5234
    order.delivery_lat, order.delivery_lng = 50.4547, 30.5238
    session.commit()


def test_route_straight_when_osrm_disabled(
    client: TestClient, db_session, customer, dispatcher, courier  # noqa: ANN001
) -> None:
    order = create_order_as(client, customer.email)
    set_coords(db_session, order["id"])
    advance_to_waiting(client, order["id"], dispatcher.email)
    client.post(
        f"{BASE}/orders/{order['id']}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, dispatcher.email),
    )
    body = client.get(f"{BASE}/orders/route", headers=auth_headers(client, courier.email)).json()
    assert body["routing_source"] == "straight"
    assert body["road_distance_km"] is None
    assert len(body["geometry"]) == len(body["stops"]) == 1


def test_route_uses_osrm_when_available(
    client: TestClient, db_session, customer, dispatcher, courier, monkeypatch  # noqa: ANN001
) -> None:
    order = create_order_as(client, customer.email)
    set_coords(db_session, order["id"])
    advance_to_waiting(client, order["id"], dispatcher.email)
    client.post(
        f"{BASE}/orders/{order['id']}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, dispatcher.email),
    )

    class FakeResponse:
        def raise_for_status(self) -> None: ...

        def json(self) -> dict:
            return {
                "code": "Ok",
                "routes": [
                    {
                        "distance": 5200.0,
                        "duration": 780.0,
                        "geometry": {"coordinates": [[30.5234, 50.4501], [30.53, 50.46]]},
                    }
                ],
            }

    monkeypatch.setattr(settings, "routing_enabled", True)
    monkeypatch.setattr(httpx, "get", lambda *a, **k: FakeResponse())
    # Одна зупинка - маршрут по дорогах потребує щонайменше двох точок.
    body = client.get(f"{BASE}/orders/route", headers=auth_headers(client, courier.email)).json()
    assert body["routing_source"] == "straight"

    second = create_order_as(client, customer.email)
    set_coords(db_session, second["id"])
    advance_to_waiting(client, second["id"], dispatcher.email)
    client.post(
        f"{BASE}/orders/{second['id']}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, dispatcher.email),
    )
    body = client.get(f"{BASE}/orders/route", headers=auth_headers(client, courier.email)).json()
    assert body["routing_source"] == "osrm"
    assert body["road_distance_km"] == 5.2
    assert body["duration_min"] == 13.0
    assert body["geometry"][0] == [50.4501, 30.5234]  # [lat, lng] для Leaflet


def test_route_falls_back_when_osrm_fails(
    client: TestClient, db_session, customer, dispatcher, courier, monkeypatch  # noqa: ANN001
) -> None:
    for _ in range(2):
        order = create_order_as(client, customer.email)
        set_coords(db_session, order["id"])
        advance_to_waiting(client, order["id"], dispatcher.email)
        client.post(
            f"{BASE}/orders/{order['id']}/assign-courier",
            json={"courier_id": courier.id},
            headers=auth_headers(client, dispatcher.email),
        )

    def boom(*_a: object, **_k: object) -> None:
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(settings, "routing_enabled", True)
    monkeypatch.setattr(httpx, "get", boom)
    response = client.get(f"{BASE}/orders/route", headers=auth_headers(client, courier.email))
    assert response.status_code == 200
    assert response.json()["routing_source"] == "straight"


# ---------------------------------------------------------------------------
# Геокодування
# ---------------------------------------------------------------------------


def test_geocoder_user_agent_is_ascii() -> None:
    from app.services.geocoding import USER_AGENT

    assert USER_AGENT.isascii()


def test_route_backfills_missing_coordinates(
    client: TestClient, db_session, customer, dispatcher, courier, monkeypatch  # noqa: ANN001
) -> None:
    order = create_order_as(client, customer.email)
    advance_to_waiting(client, order["id"], dispatcher.email)
    client.post(
        f"{BASE}/orders/{order['id']}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, dispatcher.email),
    )
    assert db_session.get(Order, order["id"]).pickup_lat is None

    from app.services import order_service

    monkeypatch.setattr(settings, "geocoding_enabled", True)
    monkeypatch.setattr(order_service, "geocode_address", lambda address: (50.45, 30.52))

    body = client.get(f"{BASE}/orders/route", headers=auth_headers(client, courier.email)).json()
    assert len(body["stops"]) == 1
    updated = db_session.get(Order, order["id"])
    db_session.refresh(updated)
    assert updated.pickup_lat == 50.45 and updated.delivery_lat == 50.45


def test_address_normalization() -> None:
    from app.services.geocoding import normalize_address

    assert (
        normalize_address("м. Київ, вул. Хрещатик, 22, кв. 14") == "Київ, вулиця Хрещатик, 22"
    )
    assert normalize_address("м. Київ, пр. Науки, 12, під'їзд 2") == "Київ, проспект Науки, 12"
    assert normalize_address("м. Львів, бул. Шевченка, 5, офіс 3") == "Львів, бульвар Шевченка, 5"
