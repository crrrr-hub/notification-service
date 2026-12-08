"""SQLite 存储：消息流水 + 模板。"""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime
from typing import Any, Optional

from .config import DB_PATH
from .models import Channel, MessageLog, Status, Template

_LOCK = threading.Lock()
_INITIALIZED = False

BUILTIN_TEMPLATES: list[dict[str, Any]] = [
    {
        "name": "verify",
        "channel": "sms",
        "body": "您的验证码为 {code}，5 分钟内有效，请勿泄露。",
        "variables": ["code"],
    },
    {
        "name": "alert",
        "channel": "sms",
        "body": "【校园通知】{title}，发生于{time}，请及时处理。",
        "variables": ["title", "time"],
    },
    {
        "name": "report",
        "channel": "email",
        "subject": "舆情日报 {date}",
        "body": (
            "<h2 style=\"color:#1e3a8a\">舆情日报 - {date}</h2>"
            "<p>今日新增 <b>{count}</b> 条舆情，其中负面 "
            "<b style=\"color:#dc2626\">{negative}</b> 条。</p>"
            "<p>请登录控制台查看详情。</p>"
        ),
        "variables": ["date", "count", "negative"],
    },
    {
        "name": "duty",
        "channel": "email",
        "subject": "值班提醒 - {date}",
        "body": "<p>{name} 同学，您今天的值班时段为 <b>{slot}</b>，请准时到岗。</p>",
        "variables": ["name", "date", "slot"],
    },
    {
        "name": "welcome",
        "channel": "email",
        "subject": "欢迎加入校园舆情系统",
        "body": (
            "<h2>欢迎 {name}</h2>"
            "<p>您的账号已开通，初始密码：<b>{password}</b>，请尽快修改。</p>"
        ),
        "variables": ["name", "password"],
    },
]


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db() -> None:
    global _INITIALIZED
    with _LOCK:
        if _INITIALIZED:
            return
        with _conn() as c:
            c.executescript(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    channel TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    recipient TEXT NOT NULL,
                    subject TEXT,
                    body TEXT NOT NULL,
                    status TEXT NOT NULL,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    sent_at TEXT
                );
                CREATE TABLE IF NOT EXISTS templates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    channel TEXT NOT NULL,
                    subject TEXT,
                    body TEXT NOT NULL,
                    variables TEXT NOT NULL,
                    builtin INTEGER NOT NULL DEFAULT 0,
                    UNIQUE(name, channel)
                );
                CREATE INDEX IF NOT EXISTS idx_messages_channel ON messages(channel);
                CREATE INDEX IF NOT EXISTS idx_messages_created ON messages(created_at);
                """
            )
            for t in BUILTIN_TEMPLATES:
                c.execute(
                    "INSERT OR IGNORE INTO templates (name, channel, subject, body, variables, builtin)"
                    " VALUES (?, ?, ?, ?, ?, 1)",
                    (
                        t["name"],
                        t["channel"],
                        t.get("subject"),
                        t["body"],
                        json.dumps(t["variables"], ensure_ascii=False),
                    ),
                )
        _INITIALIZED = True


def record_message(
    *,
    channel: str,
    provider: str,
    recipient: str,
    subject: Optional[str],
    body: str,
    status: str,
    error: Optional[str] = None,
    sent_at: Optional[str] = None,
) -> int:
    init_db()
    with _LOCK, _conn() as c:
        cur = c.execute(
            """INSERT INTO messages
               (channel, provider, recipient, subject, body, status, error, created_at, sent_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                channel,
                provider,
                recipient,
                subject,
                body,
                status,
                error,
                datetime.now().isoformat(timespec="seconds"),
                sent_at,
            ),
        )
        return cur.lastrowid


def list_messages(*, channel: Optional[str] = None, limit: int = 100) -> list[MessageLog]:
    init_db()
    sql = "SELECT * FROM messages"
    params: list[Any] = []
    if channel:
        sql += " WHERE channel = ?"
        params.append(channel)
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    with _conn() as c:
        rows = c.execute(sql, params).fetchall()
    return [_row_to_message(r) for r in rows]


def stats() -> dict[str, Any]:
    init_db()
    with _conn() as c:
        rows = c.execute(
            "SELECT channel, status, COUNT(*) AS c FROM messages GROUP BY channel, status"
        ).fetchall()
    out: dict[str, Any] = {
        "total": 0,
        "sms": {"success": 0, "failed": 0},
        "email": {"success": 0, "failed": 0},
    }
    for r in rows:
        bucket = out.get(r["channel"])
        if bucket is not None:
            bucket[r["status"]] = r["c"]
            out["total"] += r["c"]
    return out


def list_templates(channel: Optional[str] = None) -> list[Template]:
    init_db()
    sql = "SELECT * FROM templates"
    params: list[Any] = []
    if channel:
        sql += " WHERE channel = ?"
        params.append(channel)
    sql += " ORDER BY builtin DESC, id ASC"
    with _conn() as c:
        rows = c.execute(sql, params).fetchall()
    return [_row_to_template(r) for r in rows]


def upsert_template(
    *,
    name: str,
    channel: str,
    subject: Optional[str],
    body: str,
    variables: list[str],
) -> Template:
    init_db()
    with _LOCK, _conn() as c:
        c.execute(
            """INSERT INTO templates (name, channel, subject, body, variables, builtin)
               VALUES (?, ?, ?, ?, ?, 0)
               ON CONFLICT(name, channel) DO UPDATE SET
                   subject=excluded.subject,
                   body=excluded.body,
                   variables=excluded.variables,
                   builtin=0""",
            (name, channel, subject, body, json.dumps(variables, ensure_ascii=False)),
        )
        row = c.execute(
            "SELECT * FROM templates WHERE name=? AND channel=?", (name, channel)
        ).fetchone()
    return _row_to_template(row)


def _row_to_message(r: sqlite3.Row) -> MessageLog:
    return MessageLog(
        id=r["id"],
        channel=Channel(r["channel"]),
        provider=r["provider"],
        recipient=r["recipient"],
        subject=r["subject"] or "",
        body_preview=(r["body"] or "")[:120],
        status=Status(r["status"]),
        error=r["error"],
        created_at=datetime.fromisoformat(r["created_at"]),
        sent_at=datetime.fromisoformat(r["sent_at"]) if r["sent_at"] else None,
    )


def _row_to_template(r: sqlite3.Row) -> Template:
    return Template(
        id=r["id"],
        name=r["name"],
        channel=Channel(r["channel"]),
        subject=r["subject"],
        body=r["body"],
        variables=json.loads(r["variables"] or "[]"),
        builtin=bool(r["builtin"]),
    )
