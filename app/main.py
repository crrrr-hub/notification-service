"""通知服务 FastAPI 入口。"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import email_service, notify, sms, storage
from .config import settings, WEB_DIR
from .models import (
    Channel,
    NotifyRequest,
    SendEmailRequest,
    SendSMSRequest,
    TemplateUpsert,
)

app = FastAPI(
    title="通知服务",
    description="支持短信（Mock/阿里云/腾讯云）和邮件（Mock/SMTP）发送，附 Web 控制台",
    version="1.0.0",
)


@app.on_event("startup")
def _startup() -> None:
    storage.init_db()


# ---------- 渠道状态 ----------
@app.get("/api/status")
def status() -> dict:
    return {
        "sms": {
            "provider": settings.sms_provider,
            "ready": settings.sms_provider == "mock"
            or (
                settings.sms_provider == "aliyun"
                and all([settings.aliyun_access_key, settings.aliyun_access_secret,
                         settings.aliyun_sms_sign_name, settings.aliyun_sms_template_code])
            )
            or (
                settings.sms_provider == "tencent"
                and all([settings.tencent_secret_id, settings.tencent_secret_key,
                         settings.tencent_sms_app_id, settings.tencent_sms_sign,
                         settings.tencent_sms_template_id])
            ),
        },
        "email": {
            "provider": settings.email_provider,
            "ready": settings.email_provider == "mock"
            or (
                settings.email_provider == "smtp"
                and all([settings.smtp_username, settings.smtp_password, settings.smtp_host])
            ),
            "host": settings.smtp_host if settings.email_provider == "smtp" else None,
        },
    }


# ---------- 发送接口 ----------
@app.post("/api/sms/send")
def api_send_sms(req: SendSMSRequest) -> dict:
    return sms.send_sms(
        phone=req.phone,
        content=req.content,
        region=req.region,
        template=req.template,
        variables=req.variables,
    )


@app.post("/api/email/send")
def api_send_email(req: SendEmailRequest) -> dict:
    return email_service.send_email(
        to=req.to,
        subject=req.subject,
        body=req.body,
        html=req.html,
        template=req.template,
        variables=req.variables,
    )


@app.post("/api/notify")
def api_notify(req: NotifyRequest) -> dict:
    return notify.notify(req.channel, req.payload)


# ---------- 历史与统计 ----------
@app.get("/api/messages")
def api_messages(channel: Channel | None = Query(default=None), limit: int = 100) -> dict:
    items = storage.list_messages(channel=channel.value if channel else None, limit=limit)
    return {"items": [m.model_dump() for m in items]}


@app.get("/api/stats")
def api_stats() -> dict:
    return storage.stats()


# ---------- 模板 ----------
@app.get("/api/templates")
def api_templates(channel: Channel | None = Query(default=None)) -> dict:
    items = storage.list_templates(channel.value if channel else None)
    return {"items": [t.model_dump() for t in items]}


@app.post("/api/templates")
def api_upsert_template(req: TemplateUpsert) -> dict:
    if not req.variables:
        import re

        pat = re.compile(r"\{(\w+)\}")
        keys = set(pat.findall(req.body)) | set(pat.findall(req.subject or ""))
        req.variables = sorted(keys)
    tpl = storage.upsert_template(
        name=req.name,
        channel=req.channel.value,
        subject=req.subject,
        body=req.body,
        variables=req.variables,
    )
    return tpl.model_dump()


# ---------- 健康检查 ----------
@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


# ---------- 静态前端 ----------
if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")

    @app.get("/")
    def index() -> FileResponse:
        idx = WEB_DIR / "index.html"
        if not idx.exists():
            raise HTTPException(404, "前端页面缺失")
        return FileResponse(idx)
