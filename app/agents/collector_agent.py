"""CollectorAgent executes readonly steps."""
from __future__ import annotations

from typing import Dict

from app.core.schemas import CommandResult, TaskType
from app.tools import apt_tool, audio_tool, cups_tool, network_tool
from app.tools.command_runner import CommandRunner


class CollectorAgent:
    def collect(self, task_type: TaskType, runner: CommandRunner, *, mock: bool) -> Dict[str, CommandResult]:
        if task_type == TaskType.PRINTER:
            return cups_tool.collect_printer_diagnostics(runner, mock=mock)
        if task_type == TaskType.AUDIO:
            return audio_tool.collect_audio(runner, mock=mock)
        if task_type == TaskType.APT:
            return apt_tool.collect_apt(runner, mock=mock)
        if task_type == TaskType.NETWORK:
            return network_tool.collect_network(runner, mock=mock)
        if task_type == TaskType.EMAIL_REPORT:
            return {
                "cat /etc/os-release": runner.run(
                    "cat /etc/os-release",
                    dry_run_output="NAME=deepin",
                    dry_run_override=mock,
                )
            }
        return {
            "cat /etc/os-release": runner.run(
                "cat /etc/os-release",
                dry_run_output="NAME=deepin",
                dry_run_override=mock,
            )
        }


def diagnose_from_data(task_type: TaskType, data: Dict[str, CommandResult]) -> list[str]:
    if task_type == TaskType.PRINTER:
        return cups_tool.diagnose_from_results(data)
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
    return ["任务类型为非诊断场景，建议补充信息并生成工单"]
