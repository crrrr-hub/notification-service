"""短信统一发送入口。"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from . import storage, templates
from .config import settings
from .providers.base import SendResult
from .providers.sms_aliyun import AliyunSms
from .providers.sms_mock import MockSms
from .providers.sms_tencent import TencentSms


def _provider():
    name = settings.sms_provider
    if name == "aliyun":
        return AliyunSms(
            settings.aliyun_access_key,
            settings.aliyun_access_secret,
            settings.aliyun_sms_sign_name,
            settings.aliyun_sms_template_code,
        )
    if name == "tencent":
        return TencentSms(
            settings.tencent_secret_id,
            settings.tencent_secret_key,
            settings.tencent_sms_app_id,
            settings.tencent_sms_sign,
            settings.tencent_sms_template_id,
        )
    return MockSms()


def send_sms(
    *,
    phone: str,
    content: str,
    region: Optional[str] = None,
    template: Optional[str] = None,
    variables: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    region = region or settings.sms_default_region
    variables = variables or {}

    if template:
        _, body, missing = templates.apply(template, "sms", variables, default_body=content)
        if missing:
            return {
                "ok": False,
                "provider": settings.sms_provider,
                "error": f"模板缺少变量: {', '.join(missing)}",
                "stage": "render",
            }
        content = body

    p = _provider()
    result: SendResult = p.send(phone=phone, content=content, region=region)
    storage.record_message(
        channel="sms",
        provider=result.provider,
        recipient=f"{region}{phone}",
        subject=None,
        body=content,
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
