"""Ендпоінти замовлень."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status

from app.api.deps import CurrentUser, DbSession, PageParamsDep, make_sort_dependency
from app.core.enums import DeliveryType, OrderStatus
from app.core.pagination import SortParams
from app.repositories.order_repository import ORDER_SORT_FIELDS
from app.schemas.assignment import AutoAssignAllResult, CourierSuggestion
from app.schemas.billing import InvoiceRead, PaymentRequest
from app.schemas.common import ErrorResponse, PageMeta, PaginatedResponse
from app.schemas.order import (
    OrderAssignCourier,
    OrderCancel,
    OrderCreate,
    OrderListItem,
    OrderRead,
    OrderStatusChange,
    OrderStatusHistoryRead,
    OrderUpdate,
    RouteResponse,
)
from app.schemas.proof import DeliveryProofCreate, DeliveryProofRead
from app.services.assignment_service import AssignmentService
from app.services.invoice_service import InvoiceService
from app.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["Orders"])

OrderSortDep = Annotated[
    SortParams,
    Depends(make_sort_dependency(set(ORDER_SORT_FIELDS), "created_at")),
]


@router.get(
    "",
    response_model=PaginatedResponse[OrderListItem],
    summary="Список замовлень",
    description="ADMIN і DISPATCHER бачать усі замовлення, CUSTOMER - лише власні. "
    "Пошук за tracking number, телефоном або ім'ям, фільтри за статусом, типом доставки "
    "і датою, серверна пагінація та сортування.",
)
def list_orders(
    session: DbSession,
    current_user: CurrentUser,
    page_params: PageParamsDep,
    sort: OrderSortDep,
    search: Annotated[
        str | None, Query(max_length=120, description="Tracking number, телефон або ім'я")
    ] = None,
    order_status: Annotated[
        OrderStatus | None, Query(alias="status", description="Фільтр за статусом")
    ] = None,
    delivery_type: Annotated[
        DeliveryType | None, Query(description="Фільтр за типом доставки")
    ] = None,
    date_from: Annotated[date | None, Query(description="Бажана дата доставки від")] = None,
    date_to: Annotated[date | None, Query(description="Бажана дата доставки до")] = None,
    customer_id: Annotated[
        int | None, Query(ge=1, description="Фільтр за клієнтом (ігнорується для CUSTOMER)")
    ] = None,
) -> PaginatedResponse[OrderListItem]:
    result = OrderService(session).list_orders(
        user=current_user,
        page=page_params,
        sort=sort,
        search=search,
        status=order_status,
        delivery_type=delivery_type,
        date_from=date_from,
        date_to=date_to,
        customer_id=customer_id,
    )
    return PaginatedResponse[OrderListItem](
        items=[OrderListItem.model_validate(order) for order in result.items],
        meta=PageMeta(
            page=result.page,
            page_size=result.page_size,
            total=result.total,
            total_pages=result.total_pages,
        ),
    )


@router.post(
    "",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
    summary="Створити замовлення",
    description="CUSTOMER створює замовлення для себе. ADMIN і DISPATCHER мусять указати "
    "`customer_id` клієнта, від імені якого оформлюється замовлення.",
    responses={403: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def create_order(payload: OrderCreate, session: DbSession, current_user: CurrentUser) -> OrderRead:
    return OrderRead.model_validate(
        OrderService(session).create_order(payload, user=current_user)
    )


@router.get(
    "/map",
    response_model=list[OrderListItem],
    summary="Активні замовлення з координатами",
    description="Доступно ролям ADMIN, DISPATCHER - дані для карти диспетчера.",
    responses={403: {"model": ErrorResponse}},
)
def get_map_orders(session: DbSession, current_user: CurrentUser) -> list[OrderListItem]:
    orders = OrderService(session).list_map_orders(user=current_user)
    return [OrderListItem.model_validate(order) for order in orders]


@router.get(
    "/route",
    response_model=RouteResponse,
    summary="Маршрут кур'єра на сьогодні",
    description="Доступно ролі COURIER. Будує порядок зупинок за найближчим сусідом "
    "серед призначених кур'єру активних замовлень із відомими координатами.",
    responses={403: {"model": ErrorResponse}},
)
def get_route(session: DbSession, current_user: CurrentUser) -> RouteResponse:
    stops, total_distance_km, road = OrderService(session).build_route(user=current_user)
    if road is not None:
        return RouteResponse(
            stops=stops,
            total_distance_km=total_distance_km,
            road_distance_km=road.distance_km,
            duration_min=road.duration_min,
            geometry=[[lat, lng] for lat, lng in road.geometry],
            routing_source="osrm",
        )
    return RouteResponse(
        stops=stops,
        total_distance_km=total_distance_km,
        geometry=[[stop.lat, stop.lng] for stop in stops],
        routing_source="straight",
    )


@router.post(
    "/auto-assign-all",
    response_model=AutoAssignAllResult,
    summary="Автопризначення всієї черги",
    description="ADMIN і DISPATCHER: кожному замовленню «очікує кур'єра» підбирається "
    "найкращий придатний кур'єр. Експрес-замовлення обробляються першими.",
    responses={403: {"model": ErrorResponse}},
)
def auto_assign_all(session: DbSession, current_user: CurrentUser) -> AutoAssignAllResult:
    return OrderService(session).auto_assign_all(user=current_user)


@router.get(
    "/{order_id}",
    response_model=OrderRead,
    summary="Замовлення за id",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def get_order(
    session: DbSession,
    current_user: CurrentUser,
    order_id: Annotated[int, Path(ge=1)],
) -> OrderRead:
    return OrderRead.model_validate(OrderService(session).get_order(order_id, user=current_user))


@router.patch(
    "/{order_id}",
    response_model=OrderRead,
    summary="Редагувати замовлення",
    description="ADMIN і DISPATCHER редагують будь-яке замовлення. CUSTOMER - лише своє "
    "і лише доки воно не скасоване й не передане кур'єру.",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
    },
)
def update_order(
    payload: OrderUpdate,
    session: DbSession,
    current_user: CurrentUser,
    order_id: Annotated[int, Path(ge=1)],
) -> OrderRead:
    return OrderRead.model_validate(
        OrderService(session).update_order(order_id, payload, user=current_user)
    )


@router.post(
    "/{order_id}/status",
    response_model=OrderRead,
    summary="Змінити статус замовлення",
    description="Доступно ролям ADMIN і DISPATCHER. Неправильні переходи статусів заборонені.",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse, "description": "Заборонений перехід статусу"},
    },
)
def change_order_status(
    payload: OrderStatusChange,
    session: DbSession,
    current_user: CurrentUser,
    order_id: Annotated[int, Path(ge=1)],
) -> OrderRead:
    return OrderRead.model_validate(
        OrderService(session).change_status(order_id, payload, user=current_user)
    )


@router.post(
    "/{order_id}/assign-courier",
    response_model=OrderRead,
    summary="Призначити кур'єра",
    description="Доступно ролям ADMIN і DISPATCHER. Замовлення має бути в статусі "
    "WAITING_FOR_COURIER.",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
    },
)
def assign_courier(
    payload: OrderAssignCourier,
    session: DbSession,
    current_user: CurrentUser,
    order_id: Annotated[int, Path(ge=1)],
) -> OrderRead:
    return OrderRead.model_validate(
        OrderService(session).assign_courier(order_id, payload.courier_id, user=current_user)
    )


@router.get(
    "/{order_id}/courier-suggestions",
    response_model=list[CourierSuggestion],
    summary="Рейтинг кур'єрів для замовлення",
    description="ADMIN і DISPATCHER: кандидати з балами й поясненнями (зона, навантаження, "
    "транспорт, відстань до місця забору).",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def courier_suggestions(
    session: DbSession,
    current_user: CurrentUser,
    order_id: Annotated[int, Path(ge=1)],
) -> list[CourierSuggestion]:
    return AssignmentService(session).suggestions(order_id, user=current_user)


@router.post(
    "/{order_id}/auto-assign",
    response_model=OrderRead,
    summary="Призначити найкращого кур'єра автоматично",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
    },
)
def auto_assign(
    session: DbSession,
    current_user: CurrentUser,
    order_id: Annotated[int, Path(ge=1)],
) -> OrderRead:
    return OrderRead.model_validate(
        OrderService(session).auto_assign(order_id, user=current_user)
    )


@router.post(
    "/{order_id}/deliver",
    response_model=OrderRead,
    summary="Підтвердити доставку підписом або фото",
    description="Кур'єр, якому призначено замовлення (або диспетчер/адміністратор), завершує "
    "доставку: потрібен підпис одержувача та/або фото вручення.",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def deliver_order(
    payload: DeliveryProofCreate,
    session: DbSession,
    current_user: CurrentUser,
    order_id: Annotated[int, Path(ge=1)],
) -> OrderRead:
    return OrderRead.model_validate(
        OrderService(session).deliver_with_proof(order_id, payload, user=current_user)
    )


@router.get(
    "/{order_id}/proof",
    response_model=DeliveryProofRead,
    summary="Підтвердження доставки",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def get_proof(
    session: DbSession,
    current_user: CurrentUser,
    order_id: Annotated[int, Path(ge=1)],
) -> DeliveryProofRead:
    return DeliveryProofRead.model_validate(
        OrderService(session).get_proof(order_id, user=current_user)
    )


@router.get(
    "/{order_id}/invoice",
    response_model=InvoiceRead,
    summary="Рахунок за замовлення",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def get_invoice(
    session: DbSession,
    current_user: CurrentUser,
    order_id: Annotated[int, Path(ge=1)],
) -> InvoiceRead:
    return InvoiceService(session).get_for_order(order_id, user=current_user)


@router.post(
    "/{order_id}/payment",
    response_model=InvoiceRead,
    summary="Оплатити рахунок (тестовий режим)",
    description="CUSTOMER оплачує власний рахунок карткою. Готівку підтверджує "
    "ADMIN/DISPATCHER. Реальні гроші не списуються; картка 4000 0000 0000 0002 імітує "
    "відмову банку.",
    responses={
        402: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
    },
)
def pay_invoice(
    payload: PaymentRequest,
    session: DbSession,
    current_user: CurrentUser,
    order_id: Annotated[int, Path(ge=1)],
) -> InvoiceRead:
    return InvoiceService(session).pay(order_id, payload, user=current_user)


@router.post(
    "/{order_id}/cancel",
    response_model=OrderRead,
    summary="Скасувати замовлення",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
    },
)
def cancel_order(
    session: DbSession,
    current_user: CurrentUser,
    order_id: Annotated[int, Path(ge=1)],
    payload: OrderCancel | None = None,
) -> OrderRead:
    return OrderRead.model_validate(
        OrderService(session).cancel_order(order_id, payload or OrderCancel(), user=current_user)
    )


@router.get(
    "/{order_id}/history",
    response_model=list[OrderStatusHistoryRead],
    summary="Історія статусів замовлення",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def get_order_history(
    session: DbSession,
    current_user: CurrentUser,
    order_id: Annotated[int, Path(ge=1)],
) -> list[OrderStatusHistoryRead]:
    entries = OrderService(session).get_history(order_id, user=current_user)
    return [OrderStatusHistoryRead.model_validate(entry) for entry in entries]
