"""Transactional email. Marketing email is out of MVP scope and must go through a separate,
unsubscribe-aware sender (see docs/compliance.md)."""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

log = logging.getLogger("adhyay.email")
_outbox: list[EmailMessage] = []  # dev/test inspection only


def send_transactional(to: str, subject: str, body: str) -> None:
    s = get_settings()
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = s.email_from, to, subject
    msg.set_content(body)
    if s.email_backend == "console":
        _outbox.append(msg)
        log.info("email.console", extra={"subject": subject})  # recipient/body deliberately not logged
        if s.environment == "development":
            print(f"\n--- DEV EMAIL to {to} ---\n{subject}\n\n{body}\n---\n")
        return
    with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15) as smtp:
        smtp.starttls()
        if s.smtp_username:
            smtp.login(s.smtp_username, s.smtp_password.get_secret_value())
        smtp.send_message(msg)


def outbox() -> list[EmailMessage]:
    return _outbox
