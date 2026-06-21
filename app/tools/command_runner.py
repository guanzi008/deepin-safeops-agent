"""Safe command runner for all system operations."""
from __future__ import annotations

import shlex
import subprocess
import time
from typing import Callable, Optional

from app.core.schemas import CommandResult
from app.safety.command_policy import CommandCategory, CommandPolicy


class _NoopAudit:
    def log_command(
        self,
        *,
        task_id: str,
        command: str,
        exit_code: int,
        duration_ms: int,
        stdout: str,
        stderr: str,
        result_summary: str,
        requires_confirmation: bool = False,
        user_confirmed: bool = False,
    ) -> None:
        _ = (
            task_id,
            command,
            exit_code,
            duration_ms,
            stdout,
            stderr,
            result_summary,
            requires_confirmation,
            user_confirmed,
        )


class CommandExecutionError(RuntimeError):
    pass


class CommandRunner:
    def __init__(
        self,
        policy: Optional[CommandPolicy] = None,
        *,
        task_id: str = "",
        audit_logger: Optional[object] = None,
        dry_run: bool = False,
        timeout_seconds: int = 10,
        max_stdout_chars: int = 24000,
        command_output_provider: Optional[Callable[[str], str]] = None,
    ) -> None:
        self.policy = policy or CommandPolicy()
        self.task_id = task_id
        self.audit_logger = audit_logger or _NoopAudit()
        self.dry_run = dry_run
        self.timeout_seconds = timeout_seconds
        self.max_stdout_chars = max_stdout_chars
        self.command_output_provider = command_output_provider

    def _truncate(self, text: str) -> str:
        if text is None:
            return ""
        text = text.strip()
        if len(text) <= self.max_stdout_chars:
            return text
        return text[: self.max_stdout_chars - 200] + "\n... [truncated]"

    def run(
        self,
        command: str,
        *,
        task_id: Optional[str] = None,
        timeout: Optional[int] = None,
        dry_run_override: Optional[bool] = None,
        dry_run_output: Optional[str] = None,
        force_execute: bool = False,
        user_confirmed: bool = False,
        allow_script_execute: bool = False,
    ) -> CommandResult:
        decision = self.policy.classify(command)
        if decision.category == CommandCategory.DENY:
            raise CommandExecutionError(f"命令被拒绝: {command} ({decision.reason})")

        if decision.category == CommandCategory.SCRIPT_ONLY and not allow_script_execute and not force_execute:
            raise CommandExecutionError(f"高风险命令只能生成脚本执行: {command} ({decision.reason})")

        effective_dry = self.dry_run if dry_run_override is None else dry_run_override
        if effective_dry:
            mocked = dry_run_output
            if mocked is None and self.command_output_provider is not None:
                mocked = self.command_output_provider(command)
            if mocked is None:
                mocked = ""
            result = CommandResult(
                command=command,
                exit_code=0,
                stdout=self._truncate(mocked if mocked else "[mock] command skipped"),
                stderr="",
                duration_ms=0,
                skipped=True,
            )
            self.audit_logger.log_command(
                task_id=task_id or self.task_id,
                command=command,
                exit_code=result.exit_code,
                duration_ms=result.duration_ms,
                stdout=result.stdout,
                stderr=result.stderr,
                result_summary="dry-run",
                requires_confirmation=decision.requires_confirmation,
                user_confirmed=user_confirmed,
            )
            return result

        timeout = self.timeout_seconds if timeout is None else timeout
        start = time.perf_counter()
        try:
            completed = subprocess.run(
                shlex.split(command),
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            out = self._truncate(completed.stdout)
            err = self._truncate(completed.stderr)
            result = CommandResult(
                command=command,
                exit_code=completed.returncode,
                stdout=out,
                stderr=err,
                duration_ms=int((time.perf_counter() - start) * 1000),
                skipped=False,
            )
            self.audit_logger.log_command(
                task_id=task_id or self.task_id,
                command=command,
                exit_code=result.exit_code,
                duration_ms=result.duration_ms,
                stdout=result.stdout,
                stderr=result.stderr,
                result_summary=f"exit={result.exit_code}",
                requires_confirmation=decision.requires_confirmation,
                user_confirmed=user_confirmed,
            )
            return result
        except subprocess.TimeoutExpired as exc:
            duration_ms = int((time.perf_counter() - start) * 1000)
            result = CommandResult(
                command=command,
                exit_code=124,
                stdout="",
                stderr=f"command timeout: {exc}",
                duration_ms=duration_ms,
                skipped=False,
            )
            self.audit_logger.log_command(
                task_id=task_id or self.task_id,
                command=command,
                exit_code=result.exit_code,
                duration_ms=result.duration_ms,
                stdout=result.stdout,
                stderr=result.stderr,
                result_summary="timeout",
                requires_confirmation=decision.requires_confirmation,
                user_confirmed=user_confirmed,
            )
            return result
        except Exception as exc:  # pragma: no cover
            raise CommandExecutionError(f"command failed: {command} -> {exc}")
