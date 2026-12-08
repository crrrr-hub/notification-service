"""轻量模板渲染：{var} 占位符替换。"""
from __future__ import annotations

import re
from typing import Any

from . import storage

VAR_PATTERN = re.compile(r"\{(\w+)\}")


def render(text: str, variables: dict[str, Any]) -> tuple[str, list[str]]:
    """渲染模板，返回 (渲染后文本, 缺失变量列表)。"""
    missing: list[str] = []

    def repl(m: re.Match[str]) -> str:
        key = m.group(1)
        if key not in variables:
            missing.append(key)
            return m.group(0)
        return str(variables[key])

    return VAR_PATTERN.sub(repl, text), missing


def apply(
    template_name: str,
    channel: str,
    variables: dict[str, Any],
    *,
    default_subject: str = "",
    default_body: str = "",
) -> tuple[str, str, list[str]]:
    """查找模板并渲染。返回 (subject, body, 缺失变量)。"""
    tpl = next((t for t in storage.list_templates(channel) if t.name == template_name), None)
    if not tpl:
        return default_subject, default_body, []
    subject, miss_s = render(tpl.subject or default_subject, variables)
    body, miss_b = render(tpl.body, variables)
    return subject, body, miss_s + miss_b
