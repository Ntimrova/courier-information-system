"""Збірка всіх роутерів версії v1."""

from __future__ import annotations

from fastapi import APIRouter

from app.analytics.router import router as analytics_router
from app.auth.router import router as auth_router
from app.billing.router import router as billing_router
from app.dashboard.router import router as dashboard_router
from app.notifications.router import router as notifications_router
from app.orders.router import router as orders_router
from app.tariffs.router import router as tariffs_router
from app.tracking.router import router as tracking_router
from app.users.router import router as users_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(orders_router)
api_router.include_router(dashboard_router)
api_router.include_router(tracking_router)
api_router.include_router(tariffs_router)
api_router.include_router(billing_router)
api_router.include_router(notifications_router)
api_router.include_router(analytics_router)
