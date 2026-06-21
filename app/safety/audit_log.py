"""JSONL audit logging."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Dict


class AuditLogger:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _append(self, payload: Dict[str, Any]) -> None:
        payload = dict(payload)
        payload.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
        with self._lock, self.path.open("a", encoding="utf-8") as fp:
            fp.write(json.dumps(payload, ensure_ascii=False) + "\n")

    def log_state(
        self,
        *,
        task_id: str,
        state_from: str,
        state_to: str,
        action: str,
        risk_level: str = "readonly",
        requires_confirmation: bool = False,
        user_confirmed: bool = False,
        result_summary: str = "",
    ) -> None:
        self._append(
            {
                "task_id": task_id,
                "state_from": state_from,
                "state_to": state_to,
                "action": action,
                "risk_level": risk_level,
                "requires_confirmation": requires_confirmation,
                "user_confirmed": user_confirmed,
                "result_summary": result_summary,
            }
        )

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
        self._append(
            {
                "task_id": task_id,
                "state_from": "",
                "state_to": "",
                "action": command,
                "risk_level": "command",
                "requires_confirmation": requires_confirmation,
                "user_confirmed": user_confirmed,
                "result_summary": result_summary,
                "exit_code": exit_code,
                "duration_ms": duration_ms,
                "stdout": stdout[:1000],
                "stderr": stderr[:1000],
            }
        )
