"""Схеми підтвердження доставки."""

from __future__ import annotations

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.common import TrimmedStr

#: Ліміт на одне зображення у вигляді data URL (≈1,5 МБ бінарних даних).
MAX_IMAGE_DATA_CHARS = 2_000_000
_DATA_URL = re.compile(r"^data:image/(png|jpeg|jpg|webp);base64,[A-Za-z0-9+/=]+$")


def _validate_image(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    if len(value) > MAX_IMAGE_DATA_CHARS:
        raise ValueError("Зображення завелике: максимум близько 1,5 МБ")
    if not _DATA_URL.match(value):
        raise ValueError("Очікується зображення PNG, JPEG або WebP у форматі data URL")
    return value


class DeliveryProofCreate(BaseModel):
    """Підтвердження вручення: потрібен підпис або фото (або обидва)."""

    recipient_name: TrimmedStr | None = Field(default=None, min_length=2, max_length=160)
    signature_data: str | None = None
    photo_data: str | None = None
    note: TrimmedStr | None = Field(default=None, max_length=500)

    @field_validator("signature_data", "photo_data")
    @classmethod
    def _images(cls, value: str | None) -> str | None:
        return _validate_image(value)

    @model_validator(mode="after")
    def _need_one(self) -> DeliveryProofCreate:
        if not self.signature_data and not self.photo_data:
            raise ValueError("Додайте підпис одержувача або фото вручення")
        return self


class DeliveryProofRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    order_id: int
    recipient_name: str
    signature_data: str | None
    photo_data: str | None
    note: str | None
    created_at: datetime
