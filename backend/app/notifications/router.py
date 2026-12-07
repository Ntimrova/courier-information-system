"""Ендпоінти сповіщень поточного користувача."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.api.deps import CurrentUser, DbSession, PageParamsDep
from app.core.enums import NotificationChannel
from app.schemas.common import ErrorResponse, MessageResponse, PageMeta, PaginatedResponse
from app.schemas.notification import NotificationRead, UnreadCount
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get(
    "",
    response_model=PaginatedResponse[NotificationRead],
    summary="Мої сповіщення",
    description="Канал IN_APP - сповіщення в застосунку, EMAIL і SMS - журнал відправлень.",
)
def list_notifications(
    session: DbSession,
    current_user: CurrentUser,
    page_params: PageParamsDep,
    channel: Annotated[NotificationChannel | None, Query()] = None,
    unread_only: Annotated[bool, Query()] = False,
    log_only: Annotated[bool, Query(description="Лише email та SMS (журнал відправлень)")] = False,
) -> PaginatedResponse[NotificationRead]:
    result = NotificationService(session).list_for_user(
        current_user,
        page=page_params,
        channel=channel,
        unread_only=unread_only,
        log_only=log_only,
    )
    return PaginatedResponse[NotificationRead](
        items=[NotificationRead.model_validate(item) for item in result.items],
        meta=PageMeta(
            page=result.page,
            page_size=result.page_size,
            total=result.total,
            total_pages=result.total_pages,
        ),
    )


@router.get("/unread-count", response_model=UnreadCount, summary="Кількість непрочитаних")
def unread_count(session: DbSession, current_user: CurrentUser) -> UnreadCount:
    return UnreadCount(unread=NotificationService(session).unread_count(current_user))


@router.post("/read-all", response_model=MessageResponse, summary="Позначити все прочитаним")
def read_all(session: DbSession, current_user: CurrentUser) -> MessageResponse:
    changed = NotificationService(session).mark_all_read(current_user)
    return MessageResponse(message=f"Позначено прочитаними: {changed}")


@router.post(
    "/{notification_id}/read",
    response_model=NotificationRead,
    summary="Позначити прочитаним",
    responses={404: {"model": ErrorResponse}},
)
def read_one(
    session: DbSession,
    current_user: CurrentUser,
    notification_id: Annotated[int, Path(ge=1)],
) -> NotificationRead:
    return NotificationRead.model_validate(
        NotificationService(session).mark_read(notification_id, current_user)
    )
