"""邮件统一发送入口。"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from . import storage, templates
from .config import settings
from .providers.base import SendResult
from .providers.email_mock import MockEmail
from .providers.email_smtp import SmtpEmail


def _provider():
    if settings.email_provider == "smtp":
        return SmtpEmail(
            host=settings.smtp_host,
            port=settings.smtp_port,
            use_ssl=settings.smtp_use_ssl,
            username=settings.smtp_username,
            password=settings.smtp_password,
            from_name=settings.smtp_from_name,
            from_email=settings.smtp_from_email,
        )
    return MockEmail()


def send_email(
    *,
    to: list[str],
    subject: str,
    body: str,
    html: bool = False,
    template: Optional[str] = None,
    variables: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    variables = variables or {}

    if template:
        subj, rendered, missing = templates.apply(template, "email", variables, default_subject=subject, default_body=body)
        if missing:
            return {
                "ok": False,
                "provider": settings.email_provider,
                "error": f"模板缺少变量: {', '.join(missing)}",
                "stage": "render",
            }
        subject, body = subj, rendered

    p = _provider()
    result: SendResult = p.send(to=to, subject=subject, body=body, html=html)
    storage.record_message(
        channel="email",
        provider=result.provider,
        recipient="; ".join(to),
        subject=subject,
        body=body,
        status="success" if result.success else "failed",
        error=result.error,
        sent_at=datetime.now().isoformat(timespec="seconds") if result.success else None,
    )
    return {
        "ok": result.success,
        "provider": result.provider,
        "error": result.error,
        "detail": result.detail,
    }
