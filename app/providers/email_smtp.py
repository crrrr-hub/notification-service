"""通用 SMTP 邮件通道，支持 SSL(465) 与 STARTTLS(587)。"""
from __future__ import annotations

import smtplib
import ssl
from email.message import EmailMessage

from .base import EmailProvider, SendResult


class SmtpEmail(EmailProvider):
    name = "smtp"

    def __init__(
        self,
        host: str,
        port: int,
        use_ssl: bool,
        username: str,
        password: str,
        from_name: str,
        from_email: str,
    ) -> None:
        self.host = host
        self.port = port
        self.use_ssl = use_ssl
        self.username = username
        self.password = password
        self.from_name = from_name
        self.from_email = from_email or username

    def send(self, *, to: list[str], subject: str, body: str, html: bool) -> SendResult:
        if not (self.username and self.password):
            return SendResult(False, self.name, "SMTP 账号/授权码未配置")
        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = f"{self.from_name} <{self.from_email}>"
            msg["To"] = ", ".join(to)
            if html:
                msg.set_content("此邮件需 HTML 客户端查看")
                msg.add_alternative(body, subtype="html")
            else:
                msg.set_content(body)

            if self.use_ssl and self.port == 465:
                ctx = ssl.create_default_context()
                with smtplib.SMTP_SSL(self.host, self.port, context=ctx, timeout=15) as s:
                    s.login(self.username, self.password)
                    s.send_message(msg)
            else:
                with smtplib.SMTP(self.host, self.port, timeout=15) as s:
                    s.ehlo()
                    if not self.use_ssl:
                        s.starttls(context=ssl.create_default_context())
                        s.ehlo()
                    s.login(self.username, self.password)
                    s.send_message(msg)
            return SendResult(True, self.name, detail=f"通过 {self.host}:{self.port} 发送")
        except Exception as e:
            return SendResult(False, self.name, f"{type(e).__name__}: {e}")
