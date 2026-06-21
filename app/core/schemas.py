"""Shared schema definitions."""
from __future__ import annotations

from dataclasses import dataclass, field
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
