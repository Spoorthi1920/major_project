"""
Multi-channel alerts for illegal forest change verification.

SMS: Twilio when configured and SIMULATE_SMS is false.
Email: Flask-Mail when SIMULATE_EMAIL is false.
Fax: always logged (simulated).
"""

from __future__ import annotations

import logging
from typing import Any

from flask_mail import Mail, Message

from app.config import Config
from app.db_contacts import list_contacts_for_region

logger = logging.getLogger(__name__)

mail = Mail()


def init_mail(app) -> None:
    """Attach Flask-Mail to app from Config."""
    app.config.setdefault("MAIL_SERVER", Config.MAIL_SERVER)
    app.config.setdefault("MAIL_PORT", Config.MAIL_PORT)
    app.config.setdefault("MAIL_USE_TLS", Config.MAIL_USE_TLS)
    app.config.setdefault("MAIL_USERNAME", Config.MAIL_USERNAME)
    app.config.setdefault("MAIL_PASSWORD", Config.MAIL_PASSWORD)
    app.config.setdefault("MAIL_DEFAULT_SENDER", Config.MAIL_DEFAULT_SENDER)
    mail.init_app(app)


def _sms(body: str, to_phone: str) -> None:
    if Config.SIMULATE_SMS:
        logger.info("[SMS SIMULATION] to=%s | %s", to_phone, body[:500])
        return
    try:
        from twilio.rest import Client

        if not all(
            [
                Config.TWILIO_ACCOUNT_SID,
                Config.TWILIO_AUTH_TOKEN,
                Config.TWILIO_FROM_NUMBER,
            ]
        ):
            logger.warning("Twilio not fully configured; logging SMS instead")
            logger.info("[SMS FALLBACK LOG] to=%s | %s", to_phone, body[:500])
            return
        client = Client(Config.TWILIO_ACCOUNT_SID, Config.TWILIO_AUTH_TOKEN)
        client.messages.create(
            body=body[:1600],
            from_=Config.TWILIO_FROM_NUMBER,
            to=to_phone,
        )
        logger.info("SMS sent to %s", to_phone)
    except Exception:
        logger.exception("SMS send failed for %s", to_phone)


def _email(subject: str, body: str, to_email: str, recipient_name: str) -> None:
    if Config.SIMULATE_EMAIL:
        logger.info(
            "[EMAIL SIMULATION] to=%s (%s) subject=%s | %s",
            to_email,
            recipient_name,
            subject,
            body[:800],
        )
        return
    try:
        msg = Message(
            subject=subject,
            recipients=[to_email],
            body=body,
        )
        mail.send(msg)
        logger.info("Email sent to %s", to_email)
    except Exception:
        logger.exception("Email send failed for %s", to_email)


def _fax_log(fax_number: str, body: str) -> None:
    """Fax is simulated per requirements (log only)."""
    logger.info(
        "[FAX SIMULATION] number=%s | payload=%s",
        fax_number or "(none)",
        body[:600],
    )


def send_illegal_alerts(analysis: dict[str, Any]) -> dict[str, Any]:
    """
    Notify all contact roles for the region. Only call for illegal verification.
    Returns counts and channels used.
    """
    region_slug = analysis.get("region_slug") or ""
    contacts = list_contacts_for_region(region_slug)
    summary = {
        "region_slug": region_slug,
        "sms": 0,
        "email": 0,
        "fax": 0,
        "contacts_notified": len(contacts),
    }

    subject = f"[GaiaGuard Telangana] Illegal forest change alert — {region_slug}"
    body = (
        f"Illegal forest change verified.\n"
        f"Region: {analysis.get('region_name', region_slug)}\n"
        f"Loss %: {analysis.get('loss_percent')}\n"
        f"Status: {analysis.get('status')}\n"
        f"Analysis ID: {analysis.get('analysis_id')}\n"
        f"Simulated GEE: {analysis.get('simulated')}\n"
    )

    for c in contacts:
        role = c.get("role", "")
        name = c.get("name", "")
        phone = (c.get("phone") or "").strip()
        email_addr = (c.get("email") or "").strip()
        fax = (c.get("fax") or "").strip()

        if phone:
            _sms(f"{subject}\n{body}", phone)
            summary["sms"] += 1
        if email_addr:
            _email(subject, f"Dear {name},\n\n{body}", email_addr, name)
            summary["email"] += 1
        if fax:
            _fax_log(fax, f"FAX to {name} ({role}):\n{body}")
            summary["fax"] += 1

    logger.info("Alert dispatch complete: %s", summary)
    return summary
