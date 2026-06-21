"""PlannerAgent: generate collect + repair plan."""
from __future__ import annotations

import uuid
from typing import List

from app.core.schemas import ActionStep, DiagnosisPlan, EnvironmentContext, RiskLevel, TaskType


class PlannerAgent:
    def _step(self, title: str, command: str, risk: RiskLevel, requires_confirmation: bool, reason: str) -> ActionStep:
        return ActionStep(
            id=f"step-{uuid.uuid4().hex[:8]}",
            title=title,
            command=command,
            risk=risk,
            requires_confirmation=requires_confirmation,
            reason=reason,
        )

    def plan(self, task_type: TaskType, *, environment_context: EnvironmentContext | None = None) -> DiagnosisPlan:
        if task_type == TaskType.PRINTER:
            collect = [
                self._step("查看 OS 信息", "cat /etc/os-release", RiskLevel.READONLY, False, "采集快照"),
                self._step("查看内核", "uname -a", RiskLevel.READONLY, False, "采集快照"),
                self._step("检查 CUPS 服务", "systemctl status cups --no-pager", RiskLevel.READONLY, False, "采集"),
                self._step("查看打印队列", "lpstat -t", RiskLevel.READONLY, False, "采集"),
                self._step("打印设备发现", "lpinfo -v", RiskLevel.READONLY, False, "采集"),
                self._step("查看 CUPS 日志", "journalctl -u cups --no-pager -n 120", RiskLevel.READONLY, False, "采集"),
            ]
            repair = [
                self._step(
                    "重启 CUPS 服务",
                    "sudo systemctl restart cups",
                    RiskLevel.MEDIUM,
                    True,
                    "服务异常时建议重启（脚本化执行）",
                ),
                self._step(
                    "清理旧队列",
                    "sudo lpadmin -x old-printer",
                    RiskLevel.MEDIUM,
                    True,
                    "清理历史队列残留（脚本化执行）",
                ),
            ]
            return DiagnosisPlan(TaskType.PRINTER, "打印机诊断与修复规划", collect, repair)

        if task_type == TaskType.AUDIO:
            collect = [
                self._step("检查 PipeWire", "systemctl --user status pipewire --no-pager", RiskLevel.READONLY, False, "采集"),
                self._step("检查 PipeWire Pulse", "systemctl --user status pipewire-pulse --no-pager", RiskLevel.READONLY, False, "采集"),
                self._step("获取音频信息", "pactl info", RiskLevel.READONLY, False, "采集"),
                self._step("枚举输出设备", "pactl list short sinks", RiskLevel.READONLY, False, "采集"),
                self._step("默认输出", "pactl get-default-sink", RiskLevel.READONLY, False, "采集"),
            ]
            repair = [
                self._step(
                    "重启用户级 PipeWire",
                    "systemctl --user restart pipewire",
                    RiskLevel.LOW,
                    True,
                    "重建音频会话",
                ),
                self._step(
                    "重启用户级 PipeWire-Pulse",
                    "systemctl --user restart pipewire-pulse",
                    RiskLevel.LOW,
                    True,
                    "重建 PulseAudio 兼容层",
                ),
            ]
            return DiagnosisPlan(TaskType.AUDIO, "音频诊断与修复规划", collect, repair)

        if task_type == TaskType.APT:
            collect = [
                self._step("检查 APT 异常", "dpkg --audit", RiskLevel.READONLY, False, "采集"),
                self._step("检查软件源状态", "apt-cache policy", RiskLevel.READONLY, False, "采集"),
            ]
            repair = [
                self._step(
                    "重配置包数据库",
                    "sudo dpkg --configure -a",
                    RiskLevel.MEDIUM,
                    True,
                    "修复元数据与配置（脚本化）",
                ),
                self._step(
                    "修复依赖",
                    "sudo apt install -f",
                    RiskLevel.MEDIUM,
                    True,
                    "修复依赖链（脚本化）",
                ),
            ]
            return DiagnosisPlan(TaskType.APT, "APT 检查与修复规划", collect, repair)

        if task_type == TaskType.EMAIL_REPORT:
            collect = [
                self._step("采集系统快照", "cat /etc/os-release", RiskLevel.READONLY, False, "默认采集"),
                self._step("聚合桌面上下文", "environment_context", RiskLevel.READONLY, False, "用于识别邮件主题、来源材料和上下文"),
            ]
            return DiagnosisPlan(
                TaskType.EMAIL_REPORT,
                "智能邮件/工单草稿生成",
                collect,
                [],
            )

        if task_type == TaskType.NETWORK:
            collect = [
                self._step("采集网络设备状态", "nmcli dev status", RiskLevel.READONLY, False, "采集"),
                self._step("采集活动连接", "nmcli conn show --active", RiskLevel.READONLY, False, "采集"),
            ]
            return DiagnosisPlan(TaskType.NETWORK, "网络诊断规划", collect, [])

        collect = [
            self._step("采集 OS", "cat /etc/os-release", RiskLevel.READONLY, False, "默认采集"),
            self._step("聚合桌面上下文", "environment_context", RiskLevel.READONLY, False, "辅助澄清用户意图"),
        ]
        summary = "默认诊断规划"
        if environment_context and environment_context.inferred_intents:
            summary = "基于环境上下文的意图澄清规划"
        return DiagnosisPlan(TaskType.UNKNOWN, summary, collect, [])
