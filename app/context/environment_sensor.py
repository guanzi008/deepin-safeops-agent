"""Local environment sensing with privacy-first defaults."""
from __future__ import annotations

import json
import os
import subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Iterable, List

from app.core.schemas import ContextSignal, EnvironmentContext
from app.safety.privacy_guard import sanitize_text


MAX_CLIPBOARD_CHARS = 800
MAX_HISTORY_ITEMS = 20


class EnvironmentSensor:
    """Collect low-risk desktop context for intent understanding.

    The sensor intentionally avoids screenshots by default. It reads only
    process names, active window metadata, a truncated clipboard sample, and
    a local behavior history stored under XDG_STATE_HOME.
    """

    def __init__(self, *, state_dir: Path | None = None) -> None:
        self.state_dir = state_dir or self._default_state_dir()
        self.history_path = self.state_dir / "context_history.jsonl"

    def _default_state_dir(self) -> Path:
        xdg_state = os.environ.get("XDG_STATE_HOME")
        if xdg_state:
            return Path(xdg_state) / "deepin-safeops-agent"
        return Path.home() / ".local" / "state" / "deepin-safeops-agent"

    def _run(self, args: List[str], *, timeout: float = 1.2) -> str:
        try:
            completed = subprocess.run(
                args,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except (FileNotFoundError, subprocess.SubprocessError, OSError):
            return ""
        if completed.returncode != 0:
            return ""
        return sanitize_text((completed.stdout or "").strip())

    def _active_window(self) -> tuple[str, str]:
        title = self._run(["xdotool", "getactivewindow", "getwindowname"])
        app = self._run(["xdotool", "getactivewindow", "getwindowclassname"])
        if title or app:
            return title, app

        wmctrl = self._run(["wmctrl", "-lx"], timeout=1.5)
        if not wmctrl:
            return "", ""
        first_line = wmctrl.splitlines()[0] if wmctrl.splitlines() else ""
        parts = first_line.split(None, 4)
        if len(parts) >= 5:
            return sanitize_text(parts[4]), sanitize_text(parts[2])
        return sanitize_text(first_line), ""

    def _clipboard(self) -> str:
        candidates = (
            ["wl-paste", "-n"],
            ["xclip", "-selection", "clipboard", "-o"],
            ["xsel", "-b", "-o"],
        )
        for command in candidates:
            text = self._run(command, timeout=0.8)
            if text:
                text = text.replace("\x00", "").strip()
                if len(text) > MAX_CLIPBOARD_CHARS:
                    text = text[:MAX_CLIPBOARD_CHARS] + "... [truncated]"
                return sanitize_text(text)
        return ""

    def _process_summary(self) -> List[str]:
        interesting = {
            "dde-session",
            "deepin-terminal",
            "dde-file-manager",
            "dde-control-center",
            "cupsd",
            "pipewire",
            "wireplumber",
            "pulseaudio",
            "NetworkManager",
            "nm-applet",
            "code",
            "codium",
            "firefox",
            "chrome",
            "browser",
            "thunderbird",
            "evolution",
            "wps",
            "mail",
        }
        counts: Counter[str] = Counter()
        proc = Path("/proc")
        if not proc.exists():
            return []
        for entry in proc.iterdir():
            if not entry.name.isdigit():
                continue
            comm = entry / "comm"
            try:
                name = comm.read_text(encoding="utf-8", errors="ignore").strip()
            except OSError:
                continue
            if not name:
                continue
            lowered = name.lower()
            if name in interesting or any(token in lowered for token in ("deepin", "dde", "mail", "browser", "cups", "pipewire", "network")):
                counts[name] += 1
        return [f"{name}({count})" for name, count in counts.most_common(12)]

    def _display_server(self) -> str:
        if os.environ.get("WAYLAND_DISPLAY"):
            return "wayland"
        if os.environ.get("DISPLAY"):
            return "x11"
        return ""

    def _recent_events(self) -> List[str]:
        if not self.history_path.exists():
            return []
        events: List[str] = []
        try:
            lines = self.history_path.read_text(encoding="utf-8").splitlines()[-MAX_HISTORY_ITEMS:]
        except OSError:
            return []
        for line in lines:
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            intent = ", ".join(payload.get("inferred_intents") or [])
            title = payload.get("active_window_title") or ""
            request = payload.get("request") or ""
            summary = " / ".join(part for part in (intent, title, request[:40]) if part)
            if summary:
                events.append(sanitize_text(summary))
        return events[-5:]

    def _infer_intents(self, request_text: str, haystack_parts: Iterable[str]) -> List[str]:
        haystack = " ".join(part for part in haystack_parts if part).lower()
        intents: List[str] = []
        checks = (
            ("printer_diagnosis", ("打印", "printer", "cups", "lpstat")),
            ("audio_diagnosis", ("声音", "音频", "audio", "pipewire", "pulseaudio")),
            ("network_diagnosis", ("网络", "wifi", "dns", "network", "联网")),
            ("apt_repair", ("apt", "dpkg", "软件源", "依赖", "安装失败")),
            ("email_assistant", ("邮件", "mail", "smtp", "收件人", "主题", "工单", "报告")),
            ("code_debug", ("traceback", "exception", "error:", "报错", "崩溃", "日志")),
            ("document_summary", ("总结", "汇总", "文档", "周报", "报告")),
        )
        for intent, keywords in checks:
            if any(keyword in haystack for keyword in keywords):
                intents.append(intent)
        if not intents and request_text.strip():
            intents.append("general_assistance")
        return intents

    def _append_history(self, request_text: str, context: EnvironmentContext) -> None:
        payload = {
            "created_at": datetime.utcnow().isoformat(),
            "request": sanitize_text(request_text)[:400],
            "active_window_title": context.active_window_title,
            "active_window_app": context.active_window_app,
            "inferred_intents": context.inferred_intents,
        }
        try:
            self.state_dir.mkdir(parents=True, exist_ok=True)
            with self.history_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
            self.history_path.chmod(0o600)
        except OSError:
            return

    def capture(self, request_text: str, *, mock: bool = False) -> EnvironmentContext:
        if mock:
            context = EnvironmentContext(
                active_window_title="Deepin Mail - 项目进展沟通",
                active_window_app="deepin-mail",
                desktop_session=os.environ.get("XDG_CURRENT_DESKTOP") or "deepin",
                display_server=self._display_server() or "mock",
                clipboard_text="用户复制了一段系统错误摘要：打印服务无法连接，邮件客户端需要整理处理结果。",
                screen_summary="Mock 模式未截屏，仅模拟窗口和剪贴板上下文。",
                process_summary=["dde-session(1)", "cupsd(1)", "pipewire(1)", "deepin-mail(1)"],
                recent_events=self._recent_events(),
                inferred_intents=["printer_diagnosis", "email_assistant"],
                privacy_notes=["默认不采集截图", "剪贴板内容已截断并脱敏", "仅记录进程名不记录命令行"],
            )
            context.signals = [
                ContextSignal("window", "mock", context.active_window_title, 0.8),
                ContextSignal("clipboard", "mock", context.clipboard_text, 0.7),
            ]
            self._append_history(request_text, context)
            return context

        title, app = self._active_window()
        clipboard = self._clipboard()
        desktop = os.environ.get("XDG_CURRENT_DESKTOP") or os.environ.get("DESKTOP_SESSION") or ""
        display_server = self._display_server()
        processes = self._process_summary()
        recent_events = self._recent_events()
        intents = self._infer_intents(
            request_text,
            (request_text, title, app, clipboard, " ".join(processes), " ".join(recent_events)),
        )
        context = EnvironmentContext(
            active_window_title=title,
            active_window_app=app,
            desktop_session=sanitize_text(desktop),
            display_server=display_server,
            clipboard_text=clipboard,
            screen_summary="默认隐私保护模式未采集屏幕图像；如需 OCR 可由用户显式扩展。",
            process_summary=processes,
            recent_events=recent_events,
            inferred_intents=intents,
            privacy_notes=["默认不采集截图", "剪贴板内容已截断并脱敏", "仅记录进程名不记录命令行"],
        )
        if title:
            context.signals.append(ContextSignal("window", "desktop", title, 0.75))
        if clipboard:
            context.signals.append(ContextSignal("clipboard", "desktop", clipboard[:160], 0.65))
        if processes:
            context.signals.append(ContextSignal("process", "procfs", ", ".join(processes[:8]), 0.55))
        self._append_history(request_text, context)
        return context
