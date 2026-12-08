# 通知服务

独立的短信 + 邮件发送服务。提供 Web 控制台、REST 接口、SQLite 流水与模板系统。

> 默认走 **Mock** 通道，无需任何密钥即可演示。生产环境切换 `SMS_PROVIDER` 与 `EMAIL_PROVIDER` 即可对接阿里云/腾讯云/QQ 邮箱。

## 快速开始

```powershell
cd d:\cr\1012\通知服务
pip install -r requirements.txt
python start.py            # http://127.0.0.1:8100
```

启动后浏览器自动打开 `/`，顶部状态栏会显示「短信 mock 就绪 / 邮件 mock 就绪」。

## 功能矩阵

| 能力 | 默认 | 真实通道 | 说明 |
| --- | --- | --- | --- |
| 短信 | Mock（写控制台+历史） | 阿里云 / 腾讯云 | 内容 ≤ 500 字，支持 `{var}` 模板渲染 |
| 邮件 | Mock（写 `data/outbox/*.eml`） | SMTP（QQ/163/Gmail） | 支持 HTML / 纯文本 / 模板渲染 |
| 模板 | 5 个内置 | 任意新增 | 占位符 `{name}` 形式，缺变量会提示 |
| 流水 | SQLite | — | 记录状态、provider、错误、耗时 |
| 控制台 | 4 Tab | — | 发短信 / 发邮件 / 历史 / 模板 |

## API 一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET  | `/api/health` | 健康检查 |
| GET  | `/api/status` | 当前 provider 与就绪状态 |
| POST | `/api/sms/send` | 发短信 |
| POST | `/api/email/send` | 发邮件 |
| POST | `/api/notify` | 统一分发（`{"channel":"sms|email","payload":{...}}`） |
| GET  | `/api/messages?channel=&limit=` | 发送历史 |
| GET  | `/api/stats` | 累计统计 |
| GET  | `/api/templates?channel=` | 模板列表 |
| POST | `/api/templates` | 新增/更新模板（自动提取变量） |

Swagger 文档：<http://127.0.0.1:8100/docs>

## 切换到真实通道

复制 `.env.example` 为 `.env`：

```ini
SMS_PROVIDER=aliyun                    # 或 tencent
ALIYUN_ACCESS_KEY=...
ALIYUN_ACCESS_SECRET=...
ALIYUN_SMS_SIGN_NAME=...
ALIYUN_SMS_TEMPLATE_CODE=...

EMAIL_PROVIDER=smtp
SMTP_HOST=smtp.qq.com
SMTP_PORT=465
SMTP_USE_SSL=true
SMTP_USERNAME=your@qq.com
SMTP_PASSWORD=授权码
SMTP_FROM_NAME=校园通知
SMTP_FROM_EMAIL=your@qq.com
```

> 阿里云/腾讯云的真实调用骨架已在 `app/providers/sms_aliyun.py` 与 `sms_tencent.py` 注释中给出，按提示安装对应 SDK 并取消注释即可。

## 模板系统

占位符语法：`{name}`。示例：

```
您的验证码为 {code}，5 分钟内有效。
```

调用：

```json
POST /api/sms/send
{
  "phone": "13800000000",
  "content": "",
  "template": "verify",
  "variables": { "code": "888888" }
}
```

未提供的变量会原样保留并在响应里提示「模板缺少变量: code」。

## 内置模板

| 名 | 渠道 | 用途 | 变量 |
| --- | --- | --- | --- |
| `verify` | 短信 | 验证码 | `code` |
| `alert` | 短信 | 校园告警 | `title`, `time` |
| `report` | 邮件 | 舆情日报 | `date`, `count`, `negative` |
| `duty` | 邮件 | 值班提醒 | `name`, `date`, `slot` |
| `welcome` | 邮件 | 欢迎开通 | `name`, `password` |

## 测试

```powershell
python tests\test_sms.py     # 6 项
python tests\test_email.py   # 3 项
python tests\test_api.py     # 12 项
```

## 与舆情监控系统联动

可在 `舆情监控系统\backend\alerts.py` 的 `dispatch` 里加一行：

```python
import httpx
httpx.post("http://127.0.0.1:8100/api/notify", json={
    "channel": "email",
    "payload": {"to": [user.email], "subject": title, "body": body, "html": True}
}, timeout=5)
```

即可让舆情系统产生的高危预警直接经由通知服务发送。

## 目录

```
通知服务/
├── app/                # FastAPI 后端
│   ├── providers/      # 短信/邮件 provider
│   ├── main.py         # API 入口
│   ├── sms.py          # 短信统一入口
│   ├── email_service.py
│   ├── notify.py       # 渠道分发
│   ├── templates.py    # {var} 渲染
│   ├── storage.py      # SQLite
│   ├── config.py       # .env
│   └── models.py       # Pydantic
├── web/                # 单页控制台
├── data/
│   ├── notify.db
│   └── outbox/         # Mock 邮件
├── tests/              # 21 项单测
├── start.py
├── requirements.txt
└── .env.example
```
