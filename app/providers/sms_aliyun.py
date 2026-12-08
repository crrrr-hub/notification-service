"""阿里云短信通道占位实现。

真实环境请安装 ``aliyun-python-sdk-dysmsapi``，在 ``send`` 中接入签名/模板参数。
这里默认只做参数校验，便于在没有 SDK 的情况下也能跑通。"""
from __future__ import annotations

from .base import SendResult, SmsProvider


class AliyunSms(SmsProvider):
    name = "aliyun"

    def __init__(self, access_key: str, access_secret: str, sign_name: str, template_code: str) -> None:
        self.access_key = access_key
        self.access_secret = access_secret
        self.sign_name = sign_name
        self.template_code = template_code

    def send(self, phone: str, content: str, region: str = "+86") -> SendResult:
        if not (self.access_key and self.access_secret and self.sign_name and self.template_code):
            return SendResult(False, self.name, "阿里云短信配置不完整（ACCESS_KEY/SECRET/SIGN/TEMPLATE）")
        # ---- 真实调用骨架（取消注释即可使用）----
        # from aliyunsdkcore.client import AcsClient
        # from aliyunsdkdysmsapi.request.v20170525 import SendSmsRequest
        # import json as _json
        # client = AcsClient(self.access_key, self.access_secret, "cn-hangzhou")
        # req = SendSmsRequest.SendSmsRequest()
        # req.set_PhoneNumbers(phone)
        # req.set_SignName(self.sign_name)
        # req.set_TemplateCode(self.template_code)
        # req.set_TemplateParam(_json.dumps({"content": content}, ensure_ascii=False))
        # resp = client.do_action_with_exception(req)
        # return SendResult(True, self.name, detail=resp.decode())
        return SendResult(False, self.name, "阿里云 SDK 未实装，请按注释接入 aliyun-python-sdk-dysmsapi")
