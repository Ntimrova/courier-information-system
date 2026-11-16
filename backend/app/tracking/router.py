"""Публічний ендпоінт відстеження - без авторизації, навмисно."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path

from app.api.deps import DbSession
from app.schemas.common import ErrorResponse
from app.schemas.tracking import TrackingRead
from app.services.public_tracking_service import PublicTrackingService

router = APIRouter(prefix="/tracking", tags=["Tracking"])


@router.get(
    "/{tracking_number}",
    response_model=TrackingRead,
    summary="Відстежити замовлення за номером",
    description="Публічний ендпоінт: клієнт бачить статус і таймлайн без входу в систему. "
    "Персональні дані (адреси, телефони, імена) не повертаються.",
    responses={404: {"model": ErrorResponse}},
)
def track_order(
    session: DbSession,
    tracking_number: Annotated[str, Path(min_length=3, max_length=32)],
) -> TrackingRead:
    return PublicTrackingService(session).track(tracking_number)
