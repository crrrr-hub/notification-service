"""短信 Mock 通道：直接打印到控制台 + 写库。"""
from __future__ import annotations

import time
from datetime import datetime

from .base import SendResult, SmsProvider


class MockSms(SmsProvider):
    name = "mock"

    def send(self, phone: str, content: str, region: str = "+86") -> SendResult:
        if len(content) > 500:
            return SendResult(False, self.name, "短信内容超过 500 字")
        if not content.strip():
            return SendResult(False, self.name, "短信内容为空")
        time.sleep(0.05)  # 模拟网络
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"[{ts}][SMS-MOCK] -> {region}{phone}: {content}")
        return SendResult(True, self.name, detail="已写入 mock 控制台输出")
