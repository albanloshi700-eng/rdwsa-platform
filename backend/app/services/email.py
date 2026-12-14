"""Email abstraction. 'sent' means the provider accepted the message, not that it reached the inbox."""
import logging
import smtplib
import time
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import parseaddr
from pathlib import Path

import httpx

from app.config import BACKEND_DIR, get_settings
from app.models import EmailLog

log = logging.getLogger("rdwsa.email")
OUTBOX: Path = BACKEND_DIR / "dev_outbox"


@dataclass
class SendResult:
    status: str  # sent | captured | failed
    provider: str
    message_id: str | None = None
    error: str | None = None


def is_configured() -> bool:
    s = get_settings()
    return {"smtp": bool(s.smtp_host), "resend": bool(s.resend_api_key), "brevo": bool(s.brevo_api_key),
            "file": not s.is_production}.get(s.email_provider, False)


def send(to: str, subject: str, text: str) -> SendResult:
    s = get_settings()
    provider = s.email_provider
    if not is_configured():
        return SendResult("failed", provider, error="Email is not configured")
    try:
        if provider == "file":
            OUTBOX.mkdir(exist_ok=True)
            (OUTBOX / f"{time.time_ns()}.txt").write_text(f"To: {to}\nSubject: {subject}\n\n{text}", encoding="utf-8")
            return SendResult("captured", provider)
        if provider == "smtp":
            msg = EmailMessage()
            msg["From"], msg["To"], msg["Subject"] = s.email_from, to, subject
            msg.set_content(text)
            cls = smtplib.SMTP_SSL if s.smtp_port == 465 else smtplib.SMTP
            with cls(s.smtp_host, s.smtp_port, timeout=20) as server:
                if s.smtp_port != 465:
                    server.starttls()
                if s.smtp_user:
                    server.login(s.smtp_user, s.smtp_password)
                server.send_message(msg)
            return SendResult("sent", provider)
        if provider == "resend":
            r = httpx.post("https://api.resend.com/emails", timeout=20,
                           headers={"Authorization": f"Bearer {s.resend_api_key}"},
                           json={"from": s.email_from, "to": [to], "subject": subject, "text": text})
            r.raise_for_status()
            return SendResult("sent", provider, r.json().get("id"))
        name, address = parseaddr(s.email_from)
        r = httpx.post("https://api.brevo.com/v3/smtp/email", timeout=20, headers={"api-key": s.brevo_api_key},
                       json={"sender": {"name": name or "RDWSA", "email": address}, "to": [{"email": to}],
                             "subject": subject, "textContent": text})
        r.raise_for_status()
        return SendResult("sent", provider, r.json().get("messageId"))
    except Exception as exc:  # any provider failure is recorded, never swallowed silently
        log.warning("email delivery failed via %s: %s", provider, type(exc).__name__)
        return SendResult("failed", provider, error=type(exc).__name__)


def send_and_log(db, to: str, kind: str, subject: str, text: str) -> SendResult:
    result = send(to, subject, text)
    db.add(EmailLog(recipient=to, kind=kind, status=result.status, provider=result.provider,
                    provider_message_id=result.message_id, error=result.error))
    return result
