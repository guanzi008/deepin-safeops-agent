"""Network diagnostic helpers."""
from __future__ import annotations

from typing import Dict, List

from app.core.schemas import CommandResult
from app.tools.command_runner import CommandRunner

MOCK_OUTPUTS = {
    "nmcli dev status": "wlp2s0: connected",
    "nmcli conn show --active": "enp0s25  接入    192.168.1.10",
}


def collect_network(runner: CommandRunner, *, mock: bool) -> Dict[str, CommandResult]:
    commands = [
        "nmcli dev status",
        "nmcli conn show --active",
    ]
    results: Dict[str, CommandResult] = {}
    for command in commands:
        results[command] = runner.run(
            command,
            dry_run_override=mock,
            dry_run_output=MOCK_OUTPUTS.get(command),
        )
    return results


def diagnose_network(data: Dict[str, CommandResult]) -> List[str]:
    """Derive evidence strings from network command results."""
    evidence: List[str] = []

    dev_status = data.get("nmcli dev status")
    if dev_status is not None:
        out = (dev_status.stdout or "").strip().lower()
        if "connected" in out:
            evidence.append("nmcli: 网络设备已连接")
        elif "disconnected" in out or "unavailable" in out:
            evidence.append("nmcli: 存在未连接的网络设备")
        else:
            evidence.append(f"nmcli dev status: {dev_status.stdout[:200]}")

    conn_show = data.get("nmcli conn show --active")
    if conn_show is not None:
        out = (conn_show.stdout or "").strip()
        if out:
            evidence.append("nmcli: 存在活跃连接")
        else:
            evidence.append("nmcli: 无活跃连接")

    return evidence
