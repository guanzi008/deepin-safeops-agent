"""Email and work-order draft generation helpers."""
from __future__ import annotations

import re
from typing import Iterable, List, Tuple

from app.core.schemas import EnvironmentContext
from app.safety.privacy_guard import sanitize_text


_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def extract_recipient_hints(text: str, context: EnvironmentContext) -> List[str]:
    haystack = "\n".join([text or "", context.clipboard_text or "", context.active_window_title or ""])
    found = []
    for value in _EMAIL_RE.findall(haystack):
        if value not in found:
            found.append(value)
    return found[:5]


def _first_line(text: str, fallback: str) -> str:
    for line in (text or "").splitlines():
        line = line.strip()
        if line:
            return line[:48]
    return fallback


def compose_work_order(
    *,
    request_text: str,
    task_id: str,
    task_type: str,
    context: EnvironmentContext,
    evidence: Iterable[str],
    actions: Iterable[str],
    status: str,
    diagnosis: str,
) -> Tuple[str, str]:
    evidence_list = [sanitize_text(item) for item in evidence]
    action_list = [sanitize_text(item) for item in actions]
    recipient_hints = extract_recipient_hints(request_text, context)
    subject_tail = _first_line(request_text, "系统问题处理进展")
    subject = f"[deepin SafeOps] {subject_tail}"
    context_text = sanitize_text(context.compact_text())
    recipients = ", ".join(recipient_hints) if recipient_hints else "待填写"

    lines = [
        f"主题：{subject}",
        f"收件人：{recipients}",
        "",
        "正文：",
        "你好，",
        "",
        "我整理了当前问题的处理信息，先把上下文、诊断结论和建议动作同步如下。",
        "",
        f"任务编号：{task_id}",
        f"任务类型：{task_type}",
        "",
        "一、问题描述",
        sanitize_text(request_text) or "用户未提供具体描述。",
        "",
        "二、上下文摘要",
        context_text,
        "",
        "三、诊断结论",
        sanitize_text(diagnosis) or sanitize_text(status) or "已完成基础诊断，等待进一步确认。",
        "",
        "四、关键证据",
    ]
    lines.extend(f"- {item}" for item in evidence_list) if evidence_list else lines.append("- 暂无")
    lines.extend(["", "五、建议动作"])
    lines.extend(f"- {item}" for item in action_list) if action_list else lines.append("- 暂无需要立即执行的动作")
    lines.extend(
        [
            "",
            "六、当前状态",
            sanitize_text(status) or "已生成诊断材料，等待确认。",
            "",
            "如需要继续处理，我会基于确认后的动作再更新结果。",
        ]
    )
    return subject, "\n".join(lines).strip() + "\n"
