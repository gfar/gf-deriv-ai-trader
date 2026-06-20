"""Notification dispatcher fanning a message out to enabled channels.

Telegram and email are real implementations (no-op when unconfigured). WhatsApp
and push are scaffolded interfaces ready for a provider (e.g. Twilio / FCM).
"""

from __future__ import annotations

import smtplib
from email.mime.text import MIMEText

import httpx

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


async def send_telegram(text: str) -> bool:
    token = settings.telegram_bot_token
    chat_id = settings.telegram_chat_id
    if not token or not chat_id:
        logger.debug("Telegram not configured; skipping notification.")
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                url, json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
            )
            resp.raise_for_status()
        return True
    except httpx.HTTPError as exc:  # pragma: no cover - network
        logger.warning("Telegram send failed: %s", exc)
        return False


def send_email(subject: str, body: str, to_address: str | None = None) -> bool:
    if not settings.smtp_host or not (to_address or settings.smtp_from):
        logger.debug("SMTP not configured; skipping email.")
        return False
    recipient = to_address or settings.smtp_from
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from
    msg["To"] = recipient
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
            server.starttls()
            if settings.smtp_user:
                server.login(settings.smtp_user, settings.smtp_password)
            server.sendmail(settings.smtp_from, [recipient], msg.as_string())
        return True
    except (smtplib.SMTPException, OSError) as exc:  # pragma: no cover - network
        logger.warning("Email send failed: %s", exc)
        return False


async def notify(
    title: str,
    body: str,
    *,
    telegram: bool = True,
    email: bool = False,
    email_to: str | None = None,
) -> dict[str, bool]:
    """Send a notification across the requested channels; returns per-channel status."""
    results: dict[str, bool] = {}
    if telegram:
        results["telegram"] = await send_telegram(f"<b>{title}</b>\n{body}")
    if email:
        results["email"] = send_email(title, body, email_to)
    return results
