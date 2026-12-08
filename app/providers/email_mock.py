"""邮件 Mock 通道：把邮件保存为 .eml 到 data/outbox/，可双击用 Outlook/Thunderbird 打开。"""
from __future__ import annotations

import re
from datetime import datetime
from email.message import EmailMessage

from ..config import OUTBOX_DIR
from .base import EmailProvider, SendResult


class MockEmail(EmailProvider):
    name = "mock"

    def send(self, *, to: list[str], subject: str, body: str, html: bool) -> SendResult:
        try:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            safe = re.sub(r"[^\w\-]", "_", to[0])[:40] or "mail"
            fp = OUTBOX_DIR / f"{ts}_{safe}.eml"
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = "mock@notify.local"
            msg["To"] = ", ".join(to)
            if html:
                msg.set_content("此邮件为 HTML 格式，请用支持 HTML 的客户端查看。")
                msg.add_alternative(body, subtype="html")
            else:
                msg.set_content(body)
            fp.write_bytes(bytes(msg))
            return SendResult(True, self.name, detail=f"已保存到 outbox/{fp.name}")
        except Exception as e:
            return SendResult(False, self.name, f"{type(e).__name__}: {e}")
