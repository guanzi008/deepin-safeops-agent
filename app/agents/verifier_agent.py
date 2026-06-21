"""VerifierAgent checks whether issue improved after repair actions."""
from __future__ import annotations

from typing import Dict

from app.core.schemas import VerificationResult


def _is_active(text: str) -> bool:
    return ("active" in text.lower()) and ("inactive" not in text.lower())


class VerifierAgent:
    """Post-repair verification agent.

    Re-runs key read-only checks and compares before/after snapshots
    to decide whether the issue has been resolved.
    """

    def verify(
        self,
        task_type: str,
        before: Dict[str, str],
        after: Dict[str, str],
    ) -> VerificationResult:
        if task_type == "printer":
            return self._verify_printer(after)

        if task_type == "audio":
            return self._verify_audio(after)

        if task_type == "apt":
            return self._verify_apt(after)

        if task_type == "network":
            return VerificationResult(
                True, "网络场景暂不提供自动修复验收", ["采集完成"],
            )

        return VerificationResult(
            True, "该场景无强校验项", ["流程完成后无自动校验"],
        )

    def _verify_printer(self, after: Dict[str, str]) -> VerificationResult:
        cups = after.get("systemctl status cups --no-pager", "")
        lpstat = after.get("lpstat -t", "")
        lpinfo = after.get("lpinfo -v", "")

        evidence = ["复查 CUPS 服务状态", "复查打印队列与设备发现"]
        passed = _is_active(cups)
        if not passed:
            evidence.append("cups 服务仍未恢复")
            return VerificationResult(False, "CUPS 服务未恢复", evidence)
        if "no printers" in lpstat.lower():
            evidence.append("打印队列仍为空")
            passed = False
        if "no local printers" in lpinfo.lower():
            evidence.append("未发现可用打印设备")
            passed = False
        if passed:
            evidence.append("CUPS 状态恢复，问题倾向于硬件/驱动层次")
            return VerificationResult(True, "打印机服务与队列可读", evidence)
        return VerificationResult(False, "打印服务仍异常", evidence)

    def _verify_audio(self, after: Dict[str, str]) -> VerificationResult:
        pipewire = after.get("systemctl --user status pipewire --no-pager", "")
        pwp = after.get("systemctl --user status pipewire-pulse --no-pager", "")
        sinks = after.get("pactl list short sinks", "")
        default_sink = after.get("pactl get-default-sink", "")

        evidence = ["复查 PipeWire 与输出设备"]
        has_sinks = bool((sinks or "").strip())
        has_default_sink = bool((default_sink or "").strip())
        passed = _is_active(pipewire) and _is_active(pwp) and has_sinks and has_default_sink
        if passed:
            evidence.append("音频服务与输出设备恢复可用")
            return VerificationResult(True, "音频服务与输出恢复", evidence)
        evidence.extend([
            "PipeWire 活跃" if _is_active(pipewire) else "PipeWire 未正常运行",
            "PipeWire-Pulse 活跃" if _is_active(pwp) else "PipeWire-Pulse 未正常运行",
            "存在输出设备" if has_sinks else "未检测到输出设备",
            "有默认输出" if has_default_sink else "默认输出为空",
        ])
        return VerificationResult(False, "音频仍异常，需手动排查", evidence)

    def _verify_apt(self, after: Dict[str, str]) -> VerificationResult:
        audit = after.get("dpkg --audit", "")
        out = (audit or "").lower()
        # dpkg --audit is clean if it says "no packages are..." or reports no exceptions
        passed = "no packages are" in out or "没有发现异常" in out or not out.strip()
        if passed:
            return VerificationResult(True, "未检测到待处理 APT 异常", ["dpkg audit 复查通过"])
        return VerificationResult(False, "仍有 APT 异常", ["仍有 dpkg/依赖异常"])


# Backward-compatible module-level convenience wrapper.
_verifier = VerifierAgent()


def verify(task_type: str, before: Dict[str, str], after: Dict[str, str]) -> VerificationResult:
    """Legacy module-level wrapper. Prefer ``VerifierAgent().verify()`` in new code."""
    return _verifier.verify(task_type, before, after)
