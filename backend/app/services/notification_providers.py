"""Відправники сповіщень.

Email іде через SMTP, якщо задано SMTP_HOST. SMS-шлюзу для навчального проєкту
немає, тож SMS імітується: текст пишеться в журнал, статус SIMULATED. Щоб
підключити справжній шлюз (Twilio, TurboSMS), потрібно замінити тіло `send_sms`.
"""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings
from app.core.enums import NotificationStatus

logger = logging.getLogger(__name__)

SMTP_TIMEOUT_S = 5


def send_email(to: str, subject: str, body: str) -> NotificationStatus:
    if not settings.smtp_host:
        logger.info("EMAIL (імітація) -> %s: %s", to, subject)
        return NotificationStatus.SIMULATED
    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=SMTP_TIMEOUT_S) as smtp:
            if settings.smtp_use_tls:
                smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
        return NotificationStatus.SENT
    except Exception:  # noqa: BLE001
        logger.warning("Не вдалося надіслати email на %s", to, exc_info=True)
        return NotificationStatus.FAILED


def send_sms(phone: str, text: str) -> NotificationStatus:
    logger.info("SMS (імітація) -> %s: %s", phone, text)
    return NotificationStatus.SIMULATED
