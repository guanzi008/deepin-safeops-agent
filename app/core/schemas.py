"""Shared schema definitions."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List


class TaskType(str, Enum):
    PRINTER = "printer"
    AUDIO = "audio"
    NETWORK = "network"
    APT = "apt"
    EMAIL_REPORT = "email_report"
    UNKNOWN = "unknown"


class RiskLevel(str, Enum):
    READONLY = "readonly"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class UserRequest:
    text: str
    created_at: str
    task_id: str


@dataclass
class SystemSnapshot:
    os_release: str = ""
    kernel: str = ""
    desktop: str = ""
    memory_summary: str = ""
    disk_summary: str = ""
    network_summary: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ContextSignal:
    kind: str
    source: str
    value: str
    confidence: float = 1.0


@dataclass
class EnvironmentContext:
    active_window_title: str = ""
    active_window_app: str = ""
    desktop_session: str = ""
    display_server: str = ""
    clipboard_text: str = ""
    screen_summary: str = ""
    process_summary: List[str] = field(default_factory=list)
    recent_events: List[str] = field(default_factory=list)
    inferred_intents: List[str] = field(default_factory=list)
    signals: List[ContextSignal] = field(default_factory=list)
    privacy_notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def compact_text(self) -> str:
        lines = []
        if self.desktop_session:
            lines.append(f"桌面会话: {self.desktop_session}")
        if self.display_server:
            lines.append(f"显示服务: {self.display_server}")
        if self.active_window_title:
            lines.append(f"活动窗口: {self.active_window_title}")
        if self.active_window_app:
            lines.append(f"窗口应用: {self.active_window_app}")
        if self.clipboard_text:
            lines.append(f"剪贴板摘要: {self.clipboard_text}")
        if self.screen_summary:
            lines.append(f"屏幕摘要: {self.screen_summary}")
        if self.process_summary:
            lines.append("相关进程: " + ", ".join(self.process_summary[:12]))
        if self.inferred_intents:
            lines.append("推断意图: " + ", ".join(self.inferred_intents))
        if self.recent_events:
            lines.append("近期行为: " + " | ".join(self.recent_events[-5:]))
        if self.privacy_notes:
            lines.append("隐私边界: " + "；".join(self.privacy_notes))
        return "\n".join(lines) if lines else "未采集到额外环境上下文"


@dataclass
class ActionStep:
    id: str
    title: str
    command: str
    risk: RiskLevel
    requires_confirmation: bool
    reason: str


@dataclass
class DiagnosisPlan:
    task_type: TaskType
    summary: str
    collect_steps: List[ActionStep]
    repair_steps: List[ActionStep]


@dataclass
class CommandResult:
    command: str
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: int
    skipped: bool = False


@dataclass
class DiagnosisResult:
    task_type: TaskType
    root_cause: str
    evidence: List[str]
    suggested_actions: List[ActionStep]
    confidence: float


@dataclass
class VerificationResult:
    passed: bool
    summary: str
    evidence: List[str]


@dataclass
class ReportBundle:
    markdown_path: str
    json_path: str
    email_subject: str
    email_body: str
    email_body_path: str = ""
    repair_script_path: str = ""
    support_bundle_path: str = ""
    artifact_path: str = ""
    task_id: str = ""


@dataclass
class OrchestratorContext:
    task_id: str
    request: UserRequest
    task_type: TaskType
    snapshot: SystemSnapshot
    plan: DiagnosisPlan
    collect_result: Dict[str, Any]
    diagnosis: DiagnosisResult
    verification: VerificationResult
    report: ReportBundle
    environment: EnvironmentContext = field(default_factory=EnvironmentContext)
