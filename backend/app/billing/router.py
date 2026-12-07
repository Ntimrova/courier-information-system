"""Список рахунків."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, DbSession, PageParamsDep
from app.core.enums import InvoiceStatus
from app.schemas.billing import InvoiceListItem
from app.schemas.common import PageMeta, PaginatedResponse
from app.services.invoice_service import InvoiceService

router = APIRouter(prefix="/invoices", tags=["Billing"])


@router.get(
    "",
    response_model=PaginatedResponse[InvoiceListItem],
    summary="Список рахунків",
    description="ADMIN і DISPATCHER бачать усі рахунки, CUSTOMER - лише власні.",
)
def list_invoices(
    session: DbSession,
    current_user: CurrentUser,
    page_params: PageParamsDep,
    invoice_status: Annotated[
        InvoiceStatus | None, Query(alias="status", description="Фільтр за станом")
    ] = None,
) -> PaginatedResponse[InvoiceListItem]:
    result = InvoiceService(session).list_invoices(
        user=current_user, page=page_params, status=invoice_status
    )
    return PaginatedResponse[InvoiceListItem](
        items=list(result.items),
        meta=PageMeta(
            page=result.page,
            page_size=result.page_size,
            total=result.total,
            total_pages=result.total_pages,
        ),
    )
