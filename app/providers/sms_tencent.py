"""腾讯云短信通道占位实现。"""
from __future__ import annotations

from .base import SendResult, SmsProvider


class TencentSms(SmsProvider):
    name = "tencent"

    def __init__(
        self,
        secret_id: str,
        secret_key: str,
        app_id: str,
        sign: str,
        template_id: str,
    ) -> None:
        self.secret_id = secret_id
        self.secret_key = secret_key
        self.app_id = app_id
        self.sign = sign
        self.template_id = template_id

    def send(self, phone: str, content: str, region: str = "+86") -> SendResult:
        if not (self.secret_id and self.secret_key and self.app_id and self.sign and self.template_id):
            return SendResult(False, self.name, "腾讯云短信配置不完整（SECRET/APP_ID/SIGN/TEMPLATE_ID）")
        # ---- 真实调用骨架 ----
        # from tencentcloud.sms.v20210111 import sms_client, models
        # import json as _json
        # cred = credential.Credential(self.secret_id, self.secret_key)
        # client = sms_client.SmsClient(cred, "ap-guangzhou")
        # req = models.SendSmsRequest()
        # req.SmsSdkAppId = self.app_id
        # req.SignName = self.sign
        # req.TemplateId = self.template_id
        # req.PhoneNumberSet = [f"+86{phone}"]
        # req.TemplateParamSet = [content]
        # resp = client.SendSms(req)
        # return SendResult(True, self.name, detail=resp.to_json_string())
        return SendResult(False, self.name, "腾讯云 SDK 未实装，请按注释接入 tencentcloud-sdk-python")
