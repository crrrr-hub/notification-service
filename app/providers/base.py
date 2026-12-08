"""短信/邮件 provider 抽象基类。"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class SendResult:
    success: bool
    provider: str
    error: str | None = None
    detail: str | None = None


class SmsProvider(ABC):
    name: str = "base"

    @abstractmethod
    def send(self, phone: str, content: str, region: str = "+86") -> SendResult:
        ...


class EmailProvider(ABC):
    name: str = "base"

    @abstractmethod
    def send(self, *, to: list[str], subject: str, body: str, html: bool) -> SendResult:
        ...
