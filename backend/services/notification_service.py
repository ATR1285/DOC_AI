"""
Notification Service — sends email via SMTP or falls back to console logging.
"""
from __future__ import annotations

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from config import settings


# Role → email mapping (in production, query from DB)
ROLE_EMAILS: dict[str, str] = {
    "admin":           "admin@docai.local",
    "senior_reviewer": "senior@docai.local",
    "analyst":         "analyst@docai.local",
    "compliance":      "compliance@docai.local",
}


def send_notification(role: str, subject: str, body: str) -> bool:
    """
    Send email to the first user matching the role.
    Falls back to console log if SMTP is not configured.
    Returns True on success.
    """
    to_email = ROLE_EMAILS.get(role, "admin@docai.local")

    # Console fallback (always works, useful for dev)
    if not settings.smtp_host:
        print(f"\n{'='*60}")
        print(f"[EMAIL NOTIFICATION — console fallback]")
        print(f"  TO:      {to_email} ({role})")
        print(f"  SUBJECT: {subject}")
        print(f"  BODY:\n{body}")
        print(f"{'='*60}\n")
        return True

    # Real SMTP
    try:
        msg = MIMEMultipart()
        msg["From"] = settings.smtp_from
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            server.ehlo()
            server.starttls()
            if settings.smtp_user:
                server.login(settings.smtp_user, settings.smtp_password)
            server.sendmail(settings.smtp_from, [to_email], msg.as_string())

        return True
    except Exception as exc:
        print(f"[Notification] SMTP failed: {exc} — falling back to console")
        print(f"  TO: {to_email} | SUBJECT: {subject}")
        return False
