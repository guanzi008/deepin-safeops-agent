"""Operator agent executes user-confirmed fix actions."""
from __future__ import annotations

from typing import Callable, List

from app.core.schemas import ActionStep, CommandResult, RiskLevel
from app.tools.command_runner import CommandRunner, CommandExecutionError


class OperatorAgent:
    def __init__(self, runner: CommandRunner) -> None:
        self.runner = runner

    def execute(
        self,
        steps: List[ActionStep],
        *,
        confirmation_cb: Callable[[ActionStep], bool],
        mock: bool,
    ) -> dict:
        executed: List[CommandResult] = []
        script_steps: List[ActionStep] = []

        for step in steps:
            if step.risk in (RiskLevel.MEDIUM, RiskLevel.HIGH):
                script_steps.append(step)
                continue

            if step.requires_confirmation and not confirmation_cb(step):
                continue

            try:
                executed.append(
                    self.runner.run(
                        step.command,
                        dry_run_override=mock,
                        dry_run_output=f"[mock] {step.command}",
                        user_confirmed=True,
                    )
                )
            except CommandExecutionError as exc:
                executed.append(
                    CommandResult(
                        command=step.command,
                        exit_code=1,
                        stdout="",
                        stderr=str(exc),
                        duration_ms=0,
                        skipped=False,
                    )
                )

        return {
            "executed": executed,
            "script_steps": script_steps,
        }
