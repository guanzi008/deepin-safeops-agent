"""Audio diagnostics helpers."""
from __future__ import annotations

from typing import Dict

from app.core.schemas import CommandResult
from app.tools.command_runner import CommandRunner

MOCK_OUTPUTS = {
    "systemctl --user status pipewire --no-pager": "Active: inactive (dead)",
    "systemctl --user status pipewire-pulse --no-pager": "Active: failed (result: exit-code)",
    "pactl info": "Server Name: PipeWire",
    "pactl list short sinks": "", 
    "pactl get-default-sink": "",
}


def collect_audio(runner: CommandRunner, *, mock: bool) -> Dict[str, CommandResult]:
    commands = [
        "systemctl --user status pipewire --no-pager",
        "systemctl --user status pipewire-pulse --no-pager",
        "pactl info",
        "pactl list short sinks",
        "pactl get-default-sink",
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
    pipewire = results.get("systemctl --user status pipewire --no-pager")
    if pipewire and "active" not in pipewire.stdout.lower():
        evidence.append("PipeWire 用户服务未运行")
    pwp = results.get("systemctl --user status pipewire-pulse --no-pager")
    if pwp and "active" not in pwp.stdout.lower():
        evidence.append("pipewire-pulse 异常")
    sinks = results.get("pactl list short sinks")
    if not sinks or not sinks.stdout.strip():
        evidence.append("未检测到可用输出设备")
    default_sink = results.get("pactl get-default-sink")
    if default_sink is not None and not default_sink.stdout.strip():
        evidence.append("默认音频输出为空")
    if not evidence:
        evidence.append("未检测到明显音频异常")
    return evidence
