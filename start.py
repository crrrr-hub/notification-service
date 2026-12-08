#!/usr/bin/env python3
"""一键启动通知服务。

用法：
    python start.py                # 默认 127.0.0.1:8100
    python start.py --port 9000    # 指定端口
    python start.py --reload       # 开发模式
"""
from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path
from threading import Timer

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser(description="启动通知服务")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8100)
    parser.add_argument("--reload", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    try:
        import uvicorn
    except ImportError:
        print("缺少依赖，请先执行：pip install -r requirements.txt", file=sys.stderr)
        return 2

    from app import storage

    storage.init_db()

    url = f"http://{args.host}:{args.port}"
    print("=" * 56)
    print("  通知服务（短信 + 邮件）")
    print(f"  控制台：{url}")
    print(f"  接口文档：{url}/docs")
    print("  按 Ctrl+C 停止")
    print("=" * 56)

    if not args.no_browser:
        Timer(1.5, lambda: webbrowser.open(url)).start()

    uvicorn.run("app.main:app", host=args.host, port=args.port, reload=args.reload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
