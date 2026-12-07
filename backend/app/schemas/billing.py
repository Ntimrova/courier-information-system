"""Схеми рахунків і оплати."""

from __future__ import annotations

import re
from datetime import UTC, date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.enums import DeliveryType, InvoiceStatus, PackageSize, PaymentMethod
from app.schemas.common import TrimmedStr


class InvoiceBrief(BaseModel):
    """Коротко про рахунок - вкладається у відповіді про замовлення."""

    model_config = ConfigDict(from_attributes=True)

    number: str
    amount: Decimal
    status: InvoiceStatus
    paid_at: datetime | None = None


class InvoiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    number: str
    order_id: int
    tracking_number: str
    amount: Decimal
    currency: str = "UAH"
    status: InvoiceStatus
    payment_method: PaymentMethod | None = None
    paid_at: datetime | None = None
    transaction_id: str | None = None
    card_last4: str | None = None
    created_at: datetime
    customer_name: str
    customer_email: str
    sender_name: str
    pickup_address: str
    recipient_name: str
    delivery_address: str
    package_description: str
    package_weight: Decimal
    package_size: PackageSize
    delivery_type: DeliveryType
    distance_km: float | None = None
    desired_delivery_date: date


class InvoiceListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    number: str
    order_id: int
    tracking_number: str
    amount: Decimal
    status: InvoiceStatus
    payment_method: PaymentMethod | None = None
    paid_at: datetime | None = None
    created_at: datetime
    customer_name: str


_CARD_DIGITS = re.compile(r"^\d{13,19}$")
_EXPIRY = re.compile(r"^(0[1-9]|1[0-2])/(\d{2})$")


def luhn_valid(number: str) -> bool:
    """Контрольна сума Луна - так перевіряють номери банківських карток."""
    total = 0
    for index, char in enumerate(reversed(number)):
        digit = int(char)
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


class PaymentRequest(BaseModel):
    """Оплата рахунку.

    Це тестовий режим: реальні гроші не списуються, дані картки не
    зберігаються (лише останні 4 цифри). Картка 4000 0000 0000 0002
    імітує відмову банку.
    """

    method: PaymentMethod
    card_number: str | None = Field(default=None, max_length=32)
    card_holder: TrimmedStr | None = Field(default=None, max_length=120)
    expiry: str | None = Field(default=None, max_length=5, examples=["12/30"])
    cvv: str | None = Field(default=None, max_length=4)

    @model_validator(mode="after")
    def _check_card(self) -> PaymentRequest:
        if self.method != PaymentMethod.CARD:
            return self
        digits = re.sub(r"[\s-]", "", self.card_number or "")
        if not _CARD_DIGITS.match(digits) or not luhn_valid(digits):
            raise ValueError("Некоректний номер картки")
        match = _EXPIRY.match(self.expiry or "")
        if not match:
            raise ValueError("Термін дії вказуйте у форматі ММ/РР")
        month, year = int(match.group(1)), 2000 + int(match.group(2))
        now = datetime.now(UTC)
        if (year, month) < (now.year, now.month):
            raise ValueError("Термін дії картки минув")
        if not re.match(r"^\d{3,4}$", self.cvv or ""):
            raise ValueError("CVV має містити 3 або 4 цифри")
        if not (self.card_holder or "").strip():
            raise ValueError("Вкажіть ім'я власника картки")
        self.card_number = digits
        return self
