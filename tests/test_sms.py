"""短信发送单元测试。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.providers.sms_mock import MockSms
from app.providers.sms_aliyun import AliyunSms
from app.providers.sms_tencent import TencentSms


def test_mock_sms_success():
    p = MockSms()
    r = p.send("13800000000", "测试短信")
    assert r.success is True
    assert r.provider == "mock"


def test_mock_sms_too_long():
    p = MockSms()
    r = p.send("13800000000", "a" * 501)
    assert r.success is False
    assert "500" in (r.error or "")


def test_mock_sms_empty():
    p = MockSms()
    r = p.send("13800000000", "   ")
    assert r.success is False


def test_aliyun_sms_missing_config():
    p = AliyunSms("", "", "", "")
    r = p.send("13800000000", "x")
    assert r.success is False
    assert "配置不完整" in (r.error or "")


def test_aliyun_sms_sdk_not_installed():
    p = AliyunSms("k", "s", "sign", "tpl")
    r = p.send("13800000000", "x")
    assert r.success is False
    assert "SDK" in (r.error or "")


def test_tencent_sms_missing_config():
    p = TencentSms("", "", "", "", "")
    r = p.send("13800000000", "x")
    assert r.success is False


if __name__ == "__main__":
    failures = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS  {name}")
            except AssertionError as e:
                failures += 1
                print(f"FAIL  {name}: {e}")
            except Exception as e:
                failures += 1
                print(f"ERROR {name}: {type(e).__name__}: {e}")
    print(f"\n{'-'*40}\n{'ALL PASSED' if failures == 0 else f'{failures} FAILED'}")
    raise SystemExit(0 if failures == 0 else 1)
