"""Task router by keyword."""
from __future__ import annotations

from app.core.schemas import TaskType


class RouterAgent:
    def route(self, text: str) -> TaskType:
        text_low = (text or "").lower()
        if any(k in text_low for k in ["打印", "打印机", "cups", "队列"]):
            return TaskType.PRINTER
        if any(k in text_low for k in ["声音", "音频", "麦克风", "扬声器", "pipewire", "pulseaudio"]):
            return TaskType.AUDIO
        if any(k in text_low for k in ["网络", "wifi", "dns", "联网", "网卡"]):
            return TaskType.NETWORK
        if any(k in text_low for k in ["安装失败", "apt", "dpkg", "软件源", "依赖"]):
            return TaskType.APT
        if any(k in text_low for k in ["邮件", "工单", "报告", "发给", "整理"]):
            return TaskType.EMAIL_REPORT
        return TaskType.UNKNOWN
