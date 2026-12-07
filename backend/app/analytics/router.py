"""Ендпоінти аналітики та експорту звітів."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.responses import Response

from app.api.deps import CurrentUser, DbSession
from app.schemas.analytics import AnalyticsOverview
from app.schemas.common import ErrorResponse
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])

DateFrom = Annotated[date | None, Query(description="Початок періоду (за замовчуванням -30 днів)")]
DateTo = Annotated[date | None, Query(description="Кінець періоду (за замовчуванням сьогодні)")]


def _csv_response(content: str, filename: str) -> Response:
    return Response(
        content=content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get(
    "/overview",
    response_model=AnalyticsOverview,
    summary="Зведена аналітика за період",
    description="KPI, замовлення й виручка за днями, навантаження за годинами, розподіл за "
    "статусами та ефективність кур'єрів. Доступно ADMIN і DISPATCHER.",
    responses={403: {"model": ErrorResponse}},
)
def overview(
    session: DbSession,
    current_user: CurrentUser,
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> AnalyticsOverview:
    return AnalyticsService(session).overview(
        user=current_user, date_from=date_from, date_to=date_to
    )


@router.get(
    "/export/orders",
    summary="Експорт замовлень у CSV",
    responses={403: {"model": ErrorResponse}},
)
def export_orders(
    session: DbSession,
    current_user: CurrentUser,
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> Response:
    content, filename = AnalyticsService(session).export_orders_csv(
        user=current_user, date_from=date_from, date_to=date_to
    )
    return _csv_response(content, filename)


@router.get(
    "/export/couriers",
    summary="Експорт KPI кур'єрів у CSV",
    responses={403: {"model": ErrorResponse}},
)
def export_couriers(
    session: DbSession,
    current_user: CurrentUser,
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> Response:
    content, filename = AnalyticsService(session).export_couriers_csv(
        user=current_user, date_from=date_from, date_to=date_to
    )
    return _csv_response(content, filename)
