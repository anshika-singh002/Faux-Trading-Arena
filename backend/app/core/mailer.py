"""Outgoing email over SMTP (STARTTLS). Used only for password-reset requests."""
import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger("faux.mail")


def email_configured() -> bool:
    return all(v.strip() for v in (settings.SMTP_HOST, settings.SMTP_USER, settings.SMTP_PASSWORD))


def send_reset_token(to: str, token: str) -> None:
    _send(to, "Your Faux Trading Arena password reset token",
          f"""Enter this token on the reset password page. It is valid for 30 minutes.

{token}

If you did not ask to reset your password, ignore this email.
""")


def send_no_account_notice(to: str) -> None:
    _send(to, "Faux Trading Arena password reset request",
          """A password reset was requested for this email address, but there is no account for it.

To use Faux Trading Arena, register with this address. If you already have an account, request
the reset again with the address you registered with.

If you did not ask for this, ignore this email.
""")


def _send(to: str, subject: str, body: str) -> None:
    """Blocking. A failure is logged (without the body) and never reaches the requester."""
    message = EmailMessage()
    message["From"] = settings.SMTP_USER
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD.replace(" ", ""))
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException) as exc:
        logger.error("Could not email %s: %s", to, exc)
