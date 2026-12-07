"""Моделі бази даних.

Імпортуються тут усі разом, щоб Alembic бачив повну метадану схему.
"""

from app.database.base import Base
from app.models.courier_profile import CourierProfile
from app.models.delivery_proof import DeliveryProof
from app.models.invoice import Invoice
from app.models.notification import Notification
from app.models.order import Order
from app.models.order_status_history import OrderStatusHistory
from app.models.tariff import Tariff
from app.models.tracking_counter import TrackingCounter
from app.models.user import User

__all__ = [
    "Base",
    "CourierProfile",
    "DeliveryProof",
    "Invoice",
    "Notification",
    "Order",
    "OrderStatusHistory",
    "Tariff",
    "TrackingCounter",
    "User",
]
