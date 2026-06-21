"""Action confirmation dialog — shows pending actions with risk level and requires user approval."""
from __future__ import annotations

from typing import List

from app.core.schemas import ActionStep


def format_action_summary(steps: List[ActionStep]) -> str:
    """Format a human-readable summary of pending actions."""
    lines = []
    for step in steps:
        lines.append(f"[{step.risk.value}] {step.title}")
        lines.append(f"    命令: {step.command}")
        lines.append(f"    原因: {step.reason}")
        lines.append("")
    return "\n".join(lines)
