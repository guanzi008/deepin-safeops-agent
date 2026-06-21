"""Artifact directory management."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

from app import config


@dataclass
class ArtifactStore:
    task_id: str
    root: Path | None = None

    def __post_init__(self) -> None:
        if self.root is None:
            self.root = Path(config.default_artifact_root())
        self.root = Path(self.root)
        self.path = self.root / self.task_id
        self.path.mkdir(parents=True, exist_ok=True)
        self.task_json = self.path / "task.json"
        self.audit_log = self.path / "audit.jsonl"
        self.commands_log = self.path / "commands.jsonl"
        self.markdown_path = self.path / "diagnosis.md"
        self.json_path = self.path / "diagnosis.json"
        self.email_path = self.path / "email_draft.md"
        self.script_path = self.path / "repair_script.sh"
        self.support_path = self.path / "support_bundle.txt"

    def write_task_json(self, payload: Dict[str, Any]) -> None:
        with self.task_json.open("w", encoding="utf-8") as fp:
            json.dump(payload, fp, ensure_ascii=False, indent=2)
