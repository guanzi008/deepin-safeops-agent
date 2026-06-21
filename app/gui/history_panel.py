"""History panel — displays recent diagnosis tasks."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List


def load_recent_tasks(root: Path | None = None) -> List[Dict]:
    """Load recent task summaries from artifact directories."""
    if root is None:
        from app.config import default_artifact_root
        root = default_artifact_root()

    root = Path(root)
    if not root.exists():
        return []

    tasks = []
    for task_dir in sorted(root.iterdir(), reverse=True)[:20]:
        task_json = task_dir / "task.json"
        if task_json.exists():
            with task_json.open("r", encoding="utf-8") as fp:
                tasks.append(json.load(fp))
    return tasks


def get_task_summary(task: Dict) -> str:
    """One-line summary for a task."""
    task_id = task.get("task_id", "?")
    task_type = task.get("task_type", "?")
    state = task.get("state", "?")
    return f"{task_id}  [{task_type}]  状态: {state}"
