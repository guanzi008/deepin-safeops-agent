"""Printer diagnostics helpers."""
from __future__ import annotations

from typing import Dict

from app.core.schemas import CommandResult
from app.tools.command_runner import CommandRunner


MOCK_OUTPUTS = {
    "cat /etc/os-release": "NAME=deepin\nVERSION=25\n",
    "uname -a": "Linux deepin 6.1.0 #1 SMP\n",
    "systemctl status cups --no-pager": "Active: inactive (dead)",
    "lpstat -t": "No printers added.\n",
    "lpinfo -v": "No local printers found.",
    "journalctl -u cups --no-pager -n 120": "filter failed: cups-driverdb\npermission denied reading /usr/share/cups/mime",
}


def collect_printer_diagnostics(runner: CommandRunner, *, mock: bool) -> Dict[str, CommandResult]:
    commands = [
        "cat /etc/os-release",
        "uname -a",
        "systemctl status cups --no-pager",
        "lpstat -t",
        "lpinfo -v",
        "journalctl -u cups --no-pager -n 120",
    ]
    results: Dict[str, CommandResult] = {}
    for command in commands:
        results[command] = runner.run(
            command,
            dry_run_output=MOCK_OUTPUTS.get(command),
            dry_run_override=mock,
        )
    return results


def diagnose_from_results(results: Dict[str, CommandResult]) -> list[str]:
    evidence = []
    cups_status = (results.get("systemctl status cups --no-pager", None) or None)
    if cups_status and "active" not in cups_status.stdout.lower():
        evidence.append("cups 服务未处于 active 状态")
    lpstat = (results.get("lpstat -t") or None)
    if lpstat and "no printers" in lpstat.stdout.lower():
        evidence.append("未发现打印队列")
    lpinfo = (results.get("lpinfo -v") or None)
    if lpinfo and "no local printers" in lpinfo.stdout.lower():
        evidence.append("未发现可用打印设备")
    log = (results.get("journalctl -u cups --no-pager -n 120") or None)
    if log and ("filter failed" in log.stdout.lower() or "permission denied" in log.stdout.lower()):
        evidence.append("日志提示过滤链或权限异常")
    if not evidence:
        evidence.append("未检测到明确错误，建议按硬件与权限继续排查")
    return evidence
