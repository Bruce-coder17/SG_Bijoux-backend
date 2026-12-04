"""Servicio de envío de correos transaccionales (recuperación de contraseña)."""

from email.message import EmailMessage
import logging
import smtplib

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailDeliveryError(Exception):
    """Error controlado cuando falla el envío del correo por SMTP."""


def send_password_recovery_email(
    recipient_email: str,
    recovery_code: str,
    ttl_minutes: int = 30,
) -> None:
    """Envía por correo el código temporal de recuperación de contraseña.

    Si SMTP aún no está configurado en el entorno local, registra el código
    en los logs en lugar de bloquear el flujo de pruebas.
    """
    smtp_ready = bool(
        settings.SMTP_HOST.strip()
        and settings.SMTP_PORT
        and settings.SMTP_USERNAME.strip()
        and settings.SMTP_PASSWORD.strip()
        and settings.SMTP_FROM_EMAIL.strip()
    )

    if not smtp_ready:
        # Útil en desarrollo local cuando aún no se configura el buzón SMTP
        logger.warning(
            "[DEV - SMTP sin configurar] Código de recuperación para %s (vigente %s min): %s",
            recipient_email,
            ttl_minutes,
            recovery_code,
        )
        return

    sender = (
        f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
        if settings.SMTP_FROM_NAME.strip()
        else settings.SMTP_FROM_EMAIL.strip()
    )

    message = EmailMessage()
    message["Subject"] = "SG Bijoux - Código de recuperación de contraseña"
    message["From"] = sender
    message["To"] = recipient_email
    message.set_content(
        f"Hola,\n\n"
        f"Recibimos una solicitud para restablecer la contraseña de tu cuenta en SG Bijoux.\n\n"
        f"Tu código de verificación es: {recovery_code}\n"
        f"Este código es de un solo uso y tiene una vigencia de {ttl_minutes} minutos.\n\n"
        f"Si no solicitaste este cambio, puedes ignorar este correo.\n"
    )

    try:
        with smtplib.SMTP(settings.SMTP_HOST.strip(), settings.SMTP_PORT, timeout=15) as smtp:
            if settings.SMTP_USE_TLS:
                smtp.starttls()
            smtp.login(settings.SMTP_USERNAME.strip(), settings.SMTP_PASSWORD.strip())
            smtp.send_message(message)
    except Exception as exc:
        logger.error("Fallo al enviar correo de recuperación a %s: %s", recipient_email, exc)
        raise EmailDeliveryError("No fue posible enviar el correo de verificación.") from exc