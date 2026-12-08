"""邮件发送单元测试。"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.providers.email_mock import MockEmail
from app.providers.email_smtp import SmtpEmail


def test_mock_email_writes_eml(tmp=None):
    p = MockEmail()
    r = p.send(to=["a@example.com"], subject="hi", body="<p>hello</p>", html=True)
    assert r.success is True
    assert r.detail and r.detail.endswith(".eml")
    # 文件已写入
    from app.config import OUTBOX_DIR
    files = list(OUTBOX_DIR.glob("*.eml"))
    assert files, "未生成 eml 文件"
    # 校验内容
    content = files[-1].read_bytes()
    assert b"Subject: hi" in content
    assert b"text/html" in content


def test_mock_email_plain():
    p = MockEmail()
    r = p.send(to=["a@example.com"], subject="s", body="plain text", html=False)
    assert r.success is True


def test_smtp_missing_creds():
    p = SmtpEmail("smtp.qq.com", 465, True, "", "", "x", "")
    r = p.send(to=["a@example.com"], subject="s", body="b", html=False)
    assert r.success is False
    assert "未配置" in (r.error or "")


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
