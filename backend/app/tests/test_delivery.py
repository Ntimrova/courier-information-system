"""Тести частини 2: призначення кур'єра, статуси доставки, маршрут, трекінг."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.tests.conftest import auth_headers, order_payload


def create_order_as(client: TestClient, email: str, **overrides: object) -> dict:
    response = client.post(
        "/api/v1/orders", json=order_payload(**overrides), headers=auth_headers(client, email)
    )
    assert response.status_code == 201, response.text
    return response.json()


def advance_to_waiting(client: TestClient, order_id: int, dispatcher_email: str) -> None:
    headers = auth_headers(client, dispatcher_email)
    for target in ("CONFIRMED", "WAITING_FOR_COURIER"):
        response = client.post(
            f"/api/v1/orders/{order_id}/status", json={"status": target}, headers=headers
        )
        assert response.status_code == 200, response.text


def test_dispatcher_assigns_courier(client: TestClient, dispatcher, courier, customer) -> None:
    order = create_order_as(client, customer.email)
    advance_to_waiting(client, order["id"], dispatcher.email)

    response = client.post(
        f"/api/v1/orders/{order['id']}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, dispatcher.email),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "COURIER_ASSIGNED"
    assert body["courier_id"] == courier.id


def test_cannot_assign_courier_before_waiting(
    client: TestClient, dispatcher, courier, customer
) -> None:
    order = create_order_as(client, customer.email)

    response = client.post(
        f"/api/v1/orders/{order['id']}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, dispatcher.email),
    )
    assert response.status_code == 409


def test_cannot_assign_non_courier_user(
    client: TestClient, dispatcher, customer, other_customer
) -> None:
    order = create_order_as(client, customer.email)
    advance_to_waiting(client, order["id"], dispatcher.email)

    response = client.post(
        f"/api/v1/orders/{order['id']}/assign-courier",
        json={"courier_id": other_customer.id},
        headers=auth_headers(client, dispatcher.email),
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "COURIER_NOT_FOUND"


def test_customer_cannot_assign_courier(client: TestClient, customer, courier) -> None:
    order = create_order_as(client, customer.email)

    response = client.post(
        f"/api/v1/orders/{order['id']}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, customer.email),
    )
    assert response.status_code == 403


def test_courier_can_progress_assigned_order(
    client: TestClient, dispatcher, courier, customer
) -> None:
    order = create_order_as(client, customer.email)
    advance_to_waiting(client, order["id"], dispatcher.email)
    client.post(
        f"/api/v1/orders/{order['id']}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, dispatcher.email),
    )

    headers = auth_headers(client, courier.email)
    for target in ("PICKED_UP", "IN_TRANSIT"):
        response = client.post(
            f"/api/v1/orders/{order['id']}/status", json={"status": target}, headers=headers
        )
        assert response.status_code == 200, response.text
        assert response.json()["status"] == target

    # Кінцевий крок - лише з підтвердженням доставки (підпис або фото).
    blocked = client.post(
        f"/api/v1/orders/{order['id']}/status", json={"status": "DELIVERED"}, headers=headers
    )
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "PROOF_REQUIRED"


def test_courier_cannot_touch_unassigned_order(
    client: TestClient, dispatcher, courier, second_courier, customer
) -> None:
    order = create_order_as(client, customer.email)
    advance_to_waiting(client, order["id"], dispatcher.email)
    client.post(
        f"/api/v1/orders/{order['id']}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, dispatcher.email),
    )

    response = client.post(
        f"/api/v1/orders/{order['id']}/status",
        json={"status": "PICKED_UP"},
        headers=auth_headers(client, second_courier.email),
    )
    assert response.status_code == 403


def test_courier_cannot_set_disallowed_status(
    client: TestClient, dispatcher, courier, customer
) -> None:
    order = create_order_as(client, customer.email)
    advance_to_waiting(client, order["id"], dispatcher.email)
    client.post(
        f"/api/v1/orders/{order['id']}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, dispatcher.email),
    )

    response = client.post(
        f"/api/v1/orders/{order['id']}/status",
        json={"status": "CANCELLED"},
        headers=auth_headers(client, courier.email),
    )
    assert response.status_code == 403


def test_courier_sees_only_assigned_orders(
    client: TestClient, dispatcher, courier, customer
) -> None:
    order_one = create_order_as(client, customer.email)
    create_order_as(client, customer.email)
    advance_to_waiting(client, order_one["id"], dispatcher.email)
    client.post(
        f"/api/v1/orders/{order_one['id']}/assign-courier",
        json={"courier_id": courier.id},
        headers=auth_headers(client, dispatcher.email),
    )

    response = client.get("/api/v1/orders", headers=auth_headers(client, courier.email))
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["total"] == 1
    assert body["items"][0]["id"] == order_one["id"]


def test_courier_dashboard_scope_is_assigned(client: TestClient, courier) -> None:
    response = client.get("/api/v1/dashboard/summary", headers=auth_headers(client, courier.email))
    assert response.status_code == 200
    assert response.json()["scope"] == "assigned"


def test_courier_updates_own_profile(client: TestClient, courier) -> None:
    headers = auth_headers(client, courier.email)
    response = client.patch(
        "/api/v1/users/me/courier-profile",
        json={"vehicle_type": "BIKE", "work_zone": "Київ, Поділ", "max_daily_orders": 12},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    profile = response.json()["courier_profile"]
    assert profile["vehicle_type"] == "BIKE"
    assert profile["work_zone"] == "Київ, Поділ"
    assert profile["max_daily_orders"] == 12


def test_non_courier_cannot_update_courier_profile(client: TestClient, customer) -> None:
    response = client.patch(
        "/api/v1/users/me/courier-profile",
        json={"vehicle_type": "CAR"},
        headers=auth_headers(client, customer.email),
    )
    assert response.status_code == 403


def test_staff_can_list_couriers(client: TestClient, dispatcher, courier) -> None:
    response = client.get("/api/v1/users/couriers", headers=auth_headers(client, dispatcher.email))
    assert response.status_code == 200
    emails = {item["email"] for item in response.json()}
    assert courier.email in emails


def test_customer_cannot_list_couriers(client: TestClient, customer) -> None:
    response = client.get("/api/v1/users/couriers", headers=auth_headers(client, customer.email))
    assert response.status_code == 403


def test_public_tracking_returns_status_and_history(
    client: TestClient, dispatcher, customer
) -> None:
    order = create_order_as(client, customer.email)
    advance_to_waiting(client, order["id"], dispatcher.email)

    response = client.get(f"/api/v1/tracking/{order['tracking_number']}")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["tracking_number"] == order["tracking_number"]
    assert body["status"] == "WAITING_FOR_COURIER"
    assert len(body["history"]) == 3
    # Публічна відповідь не повинна містити персональних даних.
    assert "customer" not in body
    assert "delivery_address" not in body


def test_public_tracking_unknown_number_is_404(client: TestClient) -> None:
    response = client.get("/api/v1/tracking/LDC-2026-999999")
    assert response.status_code == 404


def test_public_tracking_requires_no_auth_header(client: TestClient, customer) -> None:
    order = create_order_as(client, customer.email)
    response = client.get(f"/api/v1/tracking/{order['tracking_number']}")
    assert response.status_code == 200


def test_courier_route_orders_assigned_deliveries(
    client: TestClient, dispatcher, courier, customer
) -> None:
    order_one = create_order_as(
        client,
        customer.email,
        pickup_address="м. Київ, вул. Хрещатик, 22, кв. 14",
        delivery_address="м. Київ, вул. Січових Стрільців, 7, офіс 4",
    )
    order_two = create_order_as(
        client,
        customer.email,
        pickup_address="м. Київ, пр. Науки, 12, під'їзд 2",
        delivery_address="м. Київ, вул. Антоновича, 3, кв. 88",
    )
    for order in (order_one, order_two):
        advance_to_waiting(client, order["id"], dispatcher.email)
        client.post(
            f"/api/v1/orders/{order['id']}/assign-courier",
            json={"courier_id": courier.id},
            headers=auth_headers(client, dispatcher.email),
        )

    response = client.get("/api/v1/orders/route", headers=auth_headers(client, courier.email))
    assert response.status_code == 200, response.text
    body = response.json()
    # Координат немає (GEOCODING_ENABLED=false в тестах), тож маршрут порожній -
    # перевіряємо лише, що ендпоінт доступний кур'єру і повертає коректну форму.
    assert "stops" in body
    assert "total_distance_km" in body


def test_route_forbidden_for_non_courier(client: TestClient, dispatcher) -> None:
    response = client.get("/api/v1/orders/route", headers=auth_headers(client, dispatcher.email))
    assert response.status_code == 403
