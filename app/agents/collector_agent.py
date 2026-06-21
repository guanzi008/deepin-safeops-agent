"""CollectorAgent executes readonly steps."""
from __future__ import annotations

from typing import Dict

from app.core.schemas import CommandResult, EnvironmentContext, TaskType
from app.tools import apt_tool, audio_tool, cups_tool, network_tool
from app.tools.command_runner import CommandRunner


class CollectorAgent:
    def _with_context(
        self,
        data: Dict[str, CommandResult],
        environment_context: EnvironmentContext | None,
    ) -> Dict[str, CommandResult]:
        if environment_context is not None:
            data["environment_context"] = CommandResult(
                command="environment_context",
                exit_code=0,
                stdout=environment_context.compact_text(),
                stderr="",
                duration_ms=0,
                skipped=True,
            )
        return data

    def collect(
        self,
        task_type: TaskType,
        runner: CommandRunner,
        *,
        mock: bool,
        environment_context: EnvironmentContext | None = None,
    ) -> Dict[str, CommandResult]:
        if task_type == TaskType.PRINTER:
            return self._with_context(cups_tool.collect_printer_diagnostics(runner, mock=mock), environment_context)
        if task_type == TaskType.AUDIO:
            return self._with_context(audio_tool.collect_audio(runner, mock=mock), environment_context)
        if task_type == TaskType.APT:
            return self._with_context(apt_tool.collect_apt(runner, mock=mock), environment_context)
        if task_type == TaskType.NETWORK:
            return self._with_context(network_tool.collect_network(runner, mock=mock), environment_context)
        if task_type == TaskType.EMAIL_REPORT:
            return self._with_context({
                "cat /etc/os-release": runner.run(
                    "cat /etc/os-release",
                    dry_run_output="NAME=deepin",
                    dry_run_override=mock,
                )
            }, environment_context)
        return self._with_context({
            "cat /etc/os-release": runner.run(
                "cat /etc/os-release",
                dry_run_output="NAME=deepin",
                dry_run_override=mock,
            )
        }, environment_context)


def diagnose_from_data(
    task_type: TaskType,
    data: Dict[str, CommandResult],
    *,
    environment_context: EnvironmentContext | None = None,
) -> list[str]:
    if task_type == TaskType.PRINTER:
        evidence = cups_tool.diagnose_from_results(data)
        if environment_context and "email_assistant" in environment_context.inferred_intents:
            evidence.append("环境上下文显示用户可能还需要把处理结果整理成邮件。")
        return evidence
    if task_type == TaskType.AUDIO:
        return audio_tool.diagnose_from_results(data)
    if task_type == TaskType.APT:
        if not data:
            return ["未采集到 APT 信息"]
        output = next(iter(data.values())).stdout.lower()
        if "warning" in output or "error" in output or "error:" in output:
            return ["检测到 apt/dpkg 异常信息"]
        return ["未检测到明显 APT 异常"]
    if task_type == TaskType.NETWORK:
        first = next(iter(data.values())).stdout.lower() if data else ""
        if "disconnected" in first:
            return ["检测到网络设备未连接"]
        return ["网络基础信息已采集"]
    if task_type == TaskType.EMAIL_REPORT:
        hints = []
        if environment_context and environment_context.active_window_title:
            hints.append(f"当前活动窗口：{environment_context.active_window_title}")
        if environment_context and environment_context.clipboard_text:
            hints.append("剪贴板中存在可用于邮件草稿的上下文材料。")
        if environment_context and environment_context.recent_events:
            hints.append("已读取近期行为摘要，可用于判断邮件目的。")
        return hints or ["已进入智能邮件/工单草稿场景，等待用户补充收件人与发送授权。"]
    if environment_context and environment_context.inferred_intents:
        return [f"根据环境上下文推断的候选意图：{', '.join(environment_context.inferred_intents)}"]
    return ["任务类型为非诊断场景，建议补充信息并生成工单"]
