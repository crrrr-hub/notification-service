"""Pydantic 请求/响应模型。"""
from __future__ import annotations

import re
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


class Channel(str, Enum):
    SMS = "sms"
    EMAIL = "email"


class Status(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"


class SendSMSRequest(BaseModel):
    phone: str = Field(..., description="手机号（10-11 位数字）")
    content: str = Field(default="", max_length=500)
    template: Optional[str] = Field(None, description="模板名（可选），启用后 content 可留空")
    variables: dict[str, Any] = Field(default_factory=dict)
    region: str = "+86"

    @field_validator("phone")
    @classmethod
    def _check_phone(cls, v: str) -> str:
        digits = re.sub(r"\D", "", v)
        if len(digits) not in (10, 11):
            raise ValueError("手机号格式错误（应为 10-11 位数字）")
        return digits

    @field_validator("content")
    @classmethod
    def _check_content(cls, v: str) -> str:
        return v.strip()

    def model_post_init(self, __context) -> None:  # type: ignore[override]
        if not self.template and not self.content:
            raise ValueError("未选择模板时，content 不能为空")


class SendEmailRequest(BaseModel):
    to: list[str] = Field(..., min_length=1, max_length=20, description="收件人邮箱（1-20 个）")
    subject: str = Field(..., min_length=1, max_length=200)
    body: str = Field(..., min_length=1)
    html: bool = False
    template: Optional[str] = None
    variables: dict[str, Any] = Field(default_factory=dict)

    @field_validator("to")
    @classmethod
    def _check_emails(cls, v: list[str]) -> list[str]:
        pat = re.compile(r"^[\w.+\-]+@[\w\-]+(\.[\w\-]+)+$")
        for e in v:
            if not pat.match(e):
                raise ValueError(f"邮箱格式错误: {e}")
        return [e.lower() for e in v]


class NotifyRequest(BaseModel):
    channel: Channel
    payload: dict[str, Any]


class MessageLog(BaseModel):
    id: int
    channel: Channel
    provider: str
    recipient: str
    subject: str
    body_preview: str
    status: Status
    error: Optional[str] = None
    created_at: datetime
    sent_at: Optional[datetime] = None


class Template(BaseModel):
    id: int
    name: str
    channel: Channel
    subject: Optional[str] = None
    body: str
    variables: list[str] = Field(default_factory=list)
    builtin: bool = False


class TemplateUpsert(BaseModel):
    name: str = Field(..., min_length=1, max_length=40)
    channel: Channel
    subject: Optional[str] = None
    body: str = Field(..., min_length=1)
    variables: list[str] = Field(default_factory=list)
