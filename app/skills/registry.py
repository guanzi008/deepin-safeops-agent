"""Simple local skill registry for task handoff planning."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Dict, List

from app.core.schemas import EnvironmentContext, TaskType


@dataclass
class SkillSelection:
    name: str
    role: str
    reason: str
    tools: List[str] = field(default_factory=list)
    handoff: List[str] = field(default_factory=list)
    confidence: float = 0.7

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


class SkillRegistry:
    """Map context + task type to local agent skills.

    This is intentionally local and deterministic. External MCP adapters can
    later expose the same tool names without changing orchestration code.
    """

    def match(
        self,
        task_type: TaskType,
        context: EnvironmentContext,
        request_text: str,
    ) -> List[SkillSelection]:
        intents = set(context.inferred_intents)
        request_low = (request_text or "").lower()
        selections: List[SkillSelection] = []

        if task_type in {TaskType.PRINTER, TaskType.AUDIO, TaskType.NETWORK, TaskType.APT}:
            selections.append(
                SkillSelection(
                    name="safeops.system_operator",
                    role="系统操作员",
                    reason="负责生成可审计的修复动作，并在用户确认后执行低风险命令。",
                    tools=["command_policy", "command_runner", "repair_script"],
                    handoff=["collector", "verifier", "reporter"],
                    confidence=0.9,
                )
            )
            selections.append(
                SkillSelection(
                    name="safeops.info_collector",
                    role="信息收集员",
                    reason="负责按白名单读取系统状态、日志和服务信息。",
                    tools=["cups", "audio", "network", "apt", "environment_sensor"],
                    handoff=["planner", "reporter"],
                    confidence=0.86,
                )
            )

        if task_type == TaskType.EMAIL_REPORT or "email_assistant" in intents or any(k in request_low for k in ("邮件", "mail", "工单")):
            selections.append(
                SkillSelection(
                    name="safeops.email_assistant",
                    role="内容创作员",
                    reason="根据窗口、剪贴板、诊断证据和用户目标生成邮件/工单草稿。",
                    tools=["environment_sensor", "report_tool", "email_draft"],
                    handoff=["info_collector", "reporter"],
                    confidence=0.88,
                )
            )

        if "code_debug" in intents:
            selections.append(
                SkillSelection(
                    name="safeops.log_summarizer",
                    role="日志分析员",
                    reason="剪贴板或窗口中疑似包含报错信息，优先提炼错误摘要供诊断使用。",
                    tools=["privacy_guard", "report_tool"],
                    handoff=["router", "reporter"],
                    confidence=0.72,
                )
            )

        if not selections:
            selections.append(
                SkillSelection(
                    name="safeops.general_triage",
                    role="意图澄清员",
                    reason="当前意图不明确，先整理上下文并提示用户补充信息。",
                    tools=["environment_sensor", "report_tool"],
                    handoff=["router"],
                    confidence=0.6,
                )
            )
        return selections
