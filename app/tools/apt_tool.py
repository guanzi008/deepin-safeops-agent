"""APT diagnostic helpers."""
from __future__ import annotations

from typing import Dict, List

from app.core.schemas import CommandResult
from app.tools.command_runner import CommandRunner

MOCK_OUTPUTS = {
    "dpkg --audit": "",
    "apt-cache policy": "Package: cups\n  Installed: (none)",
}


def collect_apt(runner: CommandRunner, *, mock: bool) -> Dict[str, CommandResult]:
    commands = [
        "dpkg --audit",
        "apt-cache policy",
    ]
    results: Dict[str, CommandResult] = {}
    for command in commands:
        results[command] = runner.run(
            command,
            dry_run_override=mock,
            dry_run_output=MOCK_OUTPUTS.get(command),
        )
    return results


def diagnose_apt(data: Dict[str, CommandResult]) -> List[str]:
    """Derive evidence strings from APT command results."""
    evidence: List[str] = []

    audit = data.get("dpkg --audit")
    if audit is not None:
        out = (audit.stdout or "").strip().lower()
        if not out:
            evidence.append("dpkg --audit: 无异常")
        elif "no packages" in out or "没有发现异常" in out:
            evidence.append("dpkg --audit: 无待处理包")
        else:
            evidence.append(f"dpkg --audit 发现异常: {audit.stdout[:200]}")

    policy = data.get("apt-cache policy")
    if policy is not None:
        out = policy.stdout or ""
        if "(none)" in out:
            evidence.append("apt-cache policy 显示部分包未安装")
        else:
            evidence.append("apt-cache policy: 源列表可用")

    return evidence
