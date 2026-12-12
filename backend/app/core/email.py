import logging
import smtplib
from email.message import EmailMessage
from app.core.config import settings

logger = logging.getLogger(__name__)


def send_password_reset_email(to_email: str, reset_link: str) -> bool:
    """Send a password reset email via configured SMTP, or log safely when unconfigured."""
    if not settings.SMTP_HOST.strip():
        logger.info(
            "SMTP_HOST is not configured; password reset email skipped for recipient=%s",
            to_email,
        )
        return False

    msg = EmailMessage()
    msg["Subject"] = "ResolveAI — Password Reset Instructions"
    msg["From"] = settings.SMTP_FROM_EMAIL
    msg["To"] = to_email
    msg.set_content(
        "You requested a password reset for your ResolveAI account.\n\n"
        f"Reset link (valid for {settings.RESET_TOKEN_EXPIRE_MINUTES} minutes):\n"
        f"{reset_link}\n\n"
        "If you did not request this, you can safely ignore this email."
    )

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("Failed to send password reset email: %s", exc)
        return False
