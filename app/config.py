"""统一从 .env 读取配置；不存在时使用内置默认值。"""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTBOX_DIR = DATA_DIR / "outbox"
DB_PATH = DATA_DIR / "notify.db"
WEB_DIR = ROOT / "web"

DATA_DIR.mkdir(parents=True, exist_ok=True)
OUTBOX_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    sms_provider: Literal["mock", "aliyun", "tencent"] = "mock"
    sms_default_region: str = "+86"

    aliyun_access_key: str = ""
    aliyun_access_secret: str = ""
    aliyun_sms_sign_name: str = ""
    aliyun_sms_template_code: str = ""

    tencent_secret_id: str = ""
    tencent_secret_key: str = ""
    tencent_sms_app_id: str = ""
    tencent_sms_sign: str = ""
    tencent_sms_template_id: str = ""

    email_provider: Literal["smtp", "mock"] = "mock"
    smtp_host: str = "smtp.qq.com"
    smtp_port: int = 465
    smtp_use_ssl: bool = True
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_name: str = "通知服务"
    smtp_from_email: str = ""


settings = Settings()
