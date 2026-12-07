"""Ендпоінти тарифної сітки."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.common import ErrorResponse
from app.schemas.tariff import QuoteRequest, QuoteResponse, TariffRead, TariffUpdate
from app.services.tariff_service import TariffService

router = APIRouter(prefix="/tariffs", tags=["Tariffs"])


@router.get("", response_model=TariffRead, summary="Поточна тарифна сітка")
def get_tariff(session: DbSession, _: CurrentUser) -> TariffRead:
    tariff = TariffService(session).get()
    session.commit()
    return TariffRead.model_validate(tariff)


@router.put(
    "",
    response_model=TariffRead,
    summary="Змінити тарифи",
    description="Лише ADMIN. Нові тарифи діють для нових і ще неоплачених замовлень.",
    responses={403: {"model": ErrorResponse}},
)
def update_tariff(
    payload: TariffUpdate, session: DbSession, current_user: CurrentUser
) -> TariffRead:
    return TariffRead.model_validate(TariffService(session).update(payload, user=current_user))


@router.post(
    "/quote",
    response_model=QuoteResponse,
    summary="Розрахувати вартість доставки",
    description="Розрахунок до створення замовлення: за вагою, розміром, типом доставки "
    "і відстанню. Відстань можна передати числом або двома адресами - тоді вона "
    "рахується по дорогах.",
)
def quote(payload: QuoteRequest, session: DbSession, _: CurrentUser) -> QuoteResponse:
    service = TariffService(session)
    result = service.quote(payload)
    session.commit()
    return result
