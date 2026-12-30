"""Servicio de envío de correos SMTP compatible con poste.io (STARTTLS 587 / SMTPS 465)."""

import logging
import smtplib
import ssl
from email.message import EmailMessage
from html import escape
from typing import Protocol

from app.core.config import get_settings
from app.core.security import mask_pii

logger = logging.getLogger(__name__)


class EmailServiceProtocol(Protocol):
    def enviar_solicitud_pendiente(
        self,
        *,
        destinatario: str,
        nombre_gerente: str,
        nombre_establecimiento: str,
        correo_acceso: str,
        password_registrada: str,
    ) -> bool: ...

    def enviar_solicitud_aprobada(
        self,
        *,
        destinatario: str,
        nombre_gerente: str,
        nombre_establecimiento: str,
        observacion: str | None = None,
    ) -> bool: ...


class SmtpEmailService:
    """Cliente SMTP estándar (PISLEA) con soporte STARTTLS (587) y SMTPS (465)."""

    def _send_message(self, *, to_email: str, subject: str, text_body: str, html_body: str) -> bool:
        settings = get_settings()
        if not settings.SMTP_ENABLED:
            logger.info(
                "SMTP deshabilitado (SMTP_ENABLED=false); correo omitido para %s (%s).",
                mask_pii(to_email),
                subject,
            )
            return False

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
        msg["To"] = to_email
        msg.set_content(text_body)
        msg.add_alternative(html_body, subtype="html")

        context = ssl.create_default_context()
        try:
            use_ssl = settings.SMTP_USE_SSL or settings.SMTP_PORT == 465
            if use_ssl:
                with smtplib.SMTP_SSL(
                    settings.SMTP_HOST,
                    settings.SMTP_PORT,
                    timeout=settings.SMTP_TIMEOUT_SECONDS,
                    context=context,
                ) as server:
                    if settings.SMTP_USERNAME:
                        server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(
                    settings.SMTP_HOST,
                    settings.SMTP_PORT,
                    timeout=settings.SMTP_TIMEOUT_SECONDS,
                ) as server:
                    server.ehlo()
                    if settings.SMTP_USE_TLS:
                        server.starttls(context=context)
                        server.ehlo()
                    if settings.SMTP_USERNAME:
                        server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                    server.send_message(msg)
            logger.info("Correo enviado correctamente a %s (%s).", mask_pii(to_email), subject)
            return True
        except Exception:
            # Nunca registrar contraseñas en logs (ISO 27001 / PISI)
            logger.exception("Error enviando correo SMTP a %s (%s).", mask_pii(to_email), subject)
            return False

    def enviar_solicitud_pendiente(
        self,
        *,
        destinatario: str,
        nombre_gerente: str,
        nombre_establecimiento: str,
        correo_acceso: str,
        password_registrada: str,
    ) -> bool:
        subject = f"SIDH Oruro — Solicitud recibida ({nombre_establecimiento}) [Pendiente]"
        text_body = (
            f"Estimado(a) {nombre_gerente},\n\n"
            f"Hemos recibido su solicitud de registro para el establecimiento "
            f"'{nombre_establecimiento}' en el Sistema de Información de Hospedaje (SIDH).\n\n"
            f"Estado actual: PENDIENTE DE APROBACIÓN por un administrador del sistema.\n\n"
            f"Sus credenciales de acceso registradas son:\n"
            f"  - Correo electrónico: {correo_acceso}\n"
            f"  - Contraseña registrada: {password_registrada}\n\n"
            f"Por favor conserve este correo en un lugar seguro. Le notificaremos nuevamente "
            f"en cuanto un administrador habilite su cuenta para que pueda iniciar sesión.\n\n"
            f"Atentamente,\n"
            f"Sistema SIDH — Gobierno Autónomo Departamental de Oruro"
        )
        html_body = f"""<!DOCTYPE html>
<html lang="es">
<body style="font-family: Arial, sans-serif; color: #1f2937; line-height: 1.6;">
  <div style="max-width: 600px; margin: 0 auto; border: 1px solid #e5e7eb;
              border-radius: 8px; overflow: hidden;">
    <div style="background-color: #7f1d1d; color: #ffffff; padding: 18px 24px;">
      <h2 style="margin: 0; font-size: 20px;">SIDH Oruro — Solicitud de Registro Recibida</h2>
    </div>
    <div style="padding: 24px;">
      <p>Estimado(a) <strong>{escape(nombre_gerente)}</strong>,</p>
      <p>Hemos recibido correctamente la solicitud de alta para el establecimiento
      <strong>{escape(nombre_establecimiento)}</strong>.</p>
      <p style="background: #fef3c7; border-left: 4px solid #d97706;
                padding: 12px; border-radius: 4px;">
        <strong>Estado actual:</strong> PENDIENTE de revisión y aprobación por un
        administrador del sistema.
      </p>
      <p>Para su respaldo, estas son las credenciales de acceso que registró:</p>
      <div style="background: #f9fafb; border: 1px solid #e5e7eb;
                  padding: 14px; border-radius: 6px;">
        <p style="margin: 4px 0;">
          <strong>Correo electrónico:</strong> {escape(correo_acceso)}
        </p>
        <p style="margin: 4px 0;">
          <strong>Contraseña:</strong> <code>{escape(password_registrada)}</code>
        </p>
      </div>
      <p style="font-size: 13px; color: #4b5563; margin-top: 16px;">
        Conserve este mensaje para recordar sus credenciales. Recibirá un segundo correo
        apenas su cuenta sea habilitada.
      </p>
      <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 20px 0;">
      <p style="font-size: 12px; color: #6b7280; margin: 0;">
        Sistema de Información de Hospedaje (SIDH) — Gobierno Autónomo Departamental de Oruro
      </p>
    </div>
  </div>
</body>
</html>"""
        return self._send_message(
            to_email=destinatario,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
        )

    def enviar_solicitud_aprobada(
        self,
        *,
        destinatario: str,
        nombre_gerente: str,
        nombre_establecimiento: str,
        observacion: str | None = None,
    ) -> bool:
        settings = get_settings()
        login_url = settings.FRONTEND_LOGIN_URL
        subject = f"SIDH Oruro — ¡Cuenta aprobada y activa! ({nombre_establecimiento})"
        obs_text = f"\nObservación del administrador: {observacion}\n" if observacion else ""
        obs_html = (
            f'<p style="background: #f3f4f6; padding: 10px; border-radius: 4px;">'
            f"<strong>Observación del administrador:</strong> {escape(observacion)}</p>"
            if observacion
            else ""
        )
        text_body = (
            f"Estimado(a) {nombre_gerente},\n\n"
            f"¡Buenas noticias! Un administrador ha aprobado la solicitud de su establecimiento "
            f"'{nombre_establecimiento}'.\n\n"
            f"Su cuenta ya se encuentra ACTIVA en el Sistema de Información de Hospedaje (SIDH). "
            f"Puede iniciar sesión utilizando el correo y la contraseña que registró "
            f"(detallados en el primer correo de confirmación de solicitud).\n"
            f"{obs_text}\n"
            f"Acceso al sistema: {login_url}\n\n"
            f"Atentamente,\n"
            f"Sistema SIDH — Gobierno Autónomo Departamental de Oruro"
        )
        html_body = f"""<!DOCTYPE html>
<html lang="es">
<body style="font-family: Arial, sans-serif; color: #1f2937; line-height: 1.6;">
  <div style="max-width: 600px; margin: 0 auto; border: 1px solid #e5e7eb;
              border-radius: 8px; overflow: hidden;">
    <div style="background-color: #14532d; color: #ffffff; padding: 18px 24px;">
      <h2 style="margin: 0; font-size: 20px;">SIDH Oruro — ¡Tu cuenta ya está activa!</h2>
    </div>
    <div style="padding: 24px;">
      <p>Estimado(a) <strong>{escape(nombre_gerente)}</strong>,</p>
      <p>Le informamos que la solicitud de registro para el establecimiento
      <strong>{escape(nombre_establecimiento)}</strong> ha sido <strong>APROBADA</strong>.</p>
      <p style="background: #dcfce7; border-left: 4px solid #16a34a;
                padding: 12px; border-radius: 4px;">
        <strong>Estado actual:</strong> ACTIVO. Ya puede iniciar sesión con las credenciales
        que registró y que se encuentran en el primer correo que le enviamos.
      </p>
      {obs_html}
      <p style="margin: 22px 0; text-align: center;">
        <a href="{escape(login_url)}"
           style="background-color: #7f1d1d; color: #ffffff; text-decoration: none;
                  padding: 12px 24px; border-radius: 6px; font-weight: bold;">
          Iniciar sesión en SIDH
        </a>
      </p>
      <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 20px 0;">
      <p style="font-size: 12px; color: #6b7280; margin: 0;">
        Sistema de Información de Hospedaje (SIDH) — Gobierno Autónomo Departamental de Oruro
      </p>
    </div>
  </div>
</body>
</html>"""
        return self._send_message(
            to_email=destinatario,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
        )


def get_email_service() -> EmailServiceProtocol:
    return SmtpEmailService()
