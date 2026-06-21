"""Task router by keyword and local desktop context."""
from __future__ import annotations

from app.core.schemas import EnvironmentContext, TaskType


class RouterAgent:
    def route(self, text: str, context: EnvironmentContext | None = None) -> TaskType:
        direct_low = (text or "").lower()
        if any(k in direct_low for k in ["打印", "打印机", "cups", "队列"]):
            return TaskType.PRINTER
        if any(k in direct_low for k in ["声音", "音频", "麦克风", "扬声器", "pipewire", "pulseaudio"]):
            return TaskType.AUDIO
        if any(k in direct_low for k in ["网络", "wifi", "dns", "联网", "网卡"]):
            return TaskType.NETWORK
        if any(k in direct_low for k in ["安装失败", "apt", "dpkg", "软件源", "依赖"]):
            return TaskType.APT
        if any(k in direct_low for k in ["邮件", "mail", "smtp", "工单", "报告", "发给", "整理", "周报"]):
            return TaskType.EMAIL_REPORT

        context_parts = []
        if context is not None:
            context_parts = [
                context.active_window_title,
                context.active_window_app,
                context.clipboard_text,
                " ".join(context.inferred_intents),
            ]
        text_low = " ".join(context_parts).lower()
        if "email_assistant" in text_low:
            return TaskType.EMAIL_REPORT
        if any(k in text_low for k in ["打印", "打印机", "cups", "队列", "printer_diagnosis"]):
            return TaskType.PRINTER
        if any(k in text_low for k in ["声音", "音频", "麦克风", "扬声器", "pipewire", "pulseaudio"]):
            return TaskType.AUDIO
        if any(k in text_low for k in ["网络", "wifi", "dns", "联网", "网卡"]):
            return TaskType.NETWORK
        if any(k in text_low for k in ["安装失败", "apt", "dpkg", "软件源", "依赖"]):
            return TaskType.APT
        if any(k in text_low for k in ["邮件", "mail", "smtp", "工单", "报告", "发给", "整理", "周报"]):
            return TaskType.EMAIL_REPORT
        return TaskType.UNKNOWN
