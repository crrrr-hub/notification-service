"""统一通知入口：根据 channel 自动分发到短信或邮件。"""
from __future__ import annotations

from typing import Any

from .models import Channel
from . import email_service, sms


def notify(channel: Channel, payload: dict[str, Any]) -> dict[str, Any]:
    if channel == Channel.SMS:
        return sms.send_sms(**payload)
    if channel == Channel.EMAIL:
        return email_service.send_email(**payload)
    return {"ok": False, "error": f"未知渠道: {channel}"}
