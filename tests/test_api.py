"""端到端 API 测试：FastAPI TestClient 模拟 HTTP 调用。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # type: ignore

from app import storage
from app.config import settings
from app.main import app

# 强制走 mock，避免被环境变量影响
settings.sms_provider = "mock"
settings.email_provider = "mock"

storage.init_db()
client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["ok"] is True


def test_status():
    r = client.get("/api/status")
    j = r.json()
    assert j["sms"]["provider"] == "mock"
    assert j["email"]["provider"] == "mock"


def test_send_sms():
    r = client.post("/api/sms/send", json={"phone": "13800000000", "content": "hello"})
    assert r.status_code == 200
    j = r.json()
    assert j["ok"] is True
    assert j["provider"] == "mock"


def test_send_sms_invalid_phone():
    r = client.post("/api/sms/send", json={"phone": "123", "content": "x"})
    assert r.status_code == 422


def test_send_sms_with_template():
    r = client.post(
        "/api/sms/send",
        json={"phone": "13800000000", "content": "", "template": "verify", "variables": {"code": "888888"}},
    )
    assert r.status_code == 200
    j = r.json()
    assert j["ok"] is True


def test_send_sms_template_missing_var():
    r = client.post(
        "/api/sms/send",
        json={"phone": "13800000000", "content": "", "template": "verify", "variables": {}},
    )
    assert r.status_code == 200
    j = r.json()
    assert j["ok"] is False
    assert "code" in j["error"]


def test_send_email():
    r = client.post(
        "/api/email/send",
        json={"to": ["a@example.com"], "subject": "hi", "body": "world", "html": False},
    )
    assert r.status_code == 200
    j = r.json()
    assert j["ok"] is True


def test_send_email_invalid():
    r = client.post("/api/email/send", json={"to": ["bad"], "subject": "s", "body": "b"})
    assert r.status_code == 422


def test_notify_routing():
    r = client.post("/api/notify", json={"channel": "sms", "payload": {"phone": "13900000000", "content": "x"}})
    assert r.json()["ok"] is True
    r = client.post("/api/notify", json={"channel": "email", "payload": {"to": ["a@b.com"], "subject": "s", "body": "b"}})
    assert r.json()["ok"] is True


def test_history_and_stats():
    r = client.get("/api/messages?limit=50")
    assert r.status_code == 200
    assert isinstance(r.json()["items"], list)
    r = client.get("/api/stats")
    assert r.status_code == 200
    assert "total" in r.json()


def test_templates_list():
    r = client.get("/api/templates")
    items = r.json()["items"]
    names = [t["name"] for t in items]
    assert "verify" in names
    assert "report" in names


def test_templates_upsert():
    r = client.post(
        "/api/templates",
        json={"name": "test_tpl", "channel": "sms", "body": "Hello {name}, code {code}", "subject": None, "variables": []},
    )
    assert r.status_code == 200
    j = r.json()
    assert j["name"] == "test_tpl"
    assert "name" in j["variables"] and "code" in j["variables"]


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
