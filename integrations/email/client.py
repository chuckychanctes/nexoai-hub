import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from string import Template


@dataclass(frozen=True)
class SMTPConfig:
    host: str
    port: int
    username: str
    password: str
    sender_email: str
    use_tls: bool = True
    use_ssl: bool = False
    timeout_seconds: int = 15


@dataclass(frozen=True)
class EmailMessagePayload:
    to: str
    subject: str
    body: str
    is_html: bool = False


def render_email_template(template: str, variables: dict[str, str]) -> str:
    """Renderiza una plantilla de correo de forma segura usando Template."""
    return Template(template).safe_substitute(variables)


class EmailClient:
    """Cliente SMTP para envio de correos electronicos."""

    def send_email(self, config: SMTPConfig, payload: EmailMessagePayload) -> None:
        message = EmailMessage()
        message["From"] = config.sender_email
        message["To"] = payload.to
        message["Subject"] = payload.subject

        if payload.is_html:
            message.set_content(payload.body, subtype="html")
        else:
            message.set_content(payload.body)

        if config.use_ssl:
            with smtplib.SMTP_SSL(
                config.host,
                config.port,
                timeout=config.timeout_seconds,
            ) as smtp:
                smtp.login(config.username, config.password)
                smtp.send_message(message)
            return

        with smtplib.SMTP(
            config.host,
            config.port,
            timeout=config.timeout_seconds,
        ) as smtp:
            if config.use_tls:
                smtp.starttls()
            smtp.login(config.username, config.password)
            smtp.send_message(message)
