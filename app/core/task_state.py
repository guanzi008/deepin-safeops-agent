"""Simple task state machine implementation."""
from __future__ import annotations

from enum import Enum
from typing import Dict, List


class TaskState(str, Enum):
    CREATED = "CREATED"
    ROUTING = "ROUTING"
    PLANNING = "PLANNING"
    COLLECTING = "COLLECTING"
    DIAGNOSING = "DIAGNOSING"
    WAITING_CONFIRMATION = "WAITING_CONFIRMATION"
    EXECUTING = "EXECUTING"
    VERIFYING = "VERIFYING"
    REPORTING = "REPORTING"
    DONE = "DONE"
    FAILED = "FAILED"


class InvalidTransitionError(ValueError):
    pass


class TaskStateMachine:
    transitions: Dict[TaskState, List[TaskState]] = {
        TaskState.CREATED: [TaskState.ROUTING, TaskState.FAILED],
        TaskState.ROUTING: [TaskState.PLANNING, TaskState.FAILED],
        TaskState.PLANNING: [TaskState.COLLECTING, TaskState.FAILED],
        TaskState.COLLECTING: [TaskState.DIAGNOSING, TaskState.FAILED],
        TaskState.DIAGNOSING: [TaskState.WAITING_CONFIRMATION, TaskState.VERIFYING, TaskState.REPORTING, TaskState.FAILED],
        TaskState.WAITING_CONFIRMATION: [TaskState.EXECUTING, TaskState.REPORTING, TaskState.FAILED],
        TaskState.EXECUTING: [TaskState.VERIFYING, TaskState.FAILED],
        TaskState.VERIFYING: [TaskState.REPORTING, TaskState.PLANNING, TaskState.FAILED],
        TaskState.REPORTING: [TaskState.DONE, TaskState.FAILED],
        TaskState.DONE: [],
        TaskState.FAILED: [],
    }

    def __init__(self) -> None:
        self.state = TaskState.CREATED

    def can(self, target: TaskState) -> bool:
        return target in self.transitions.get(self.state, [])

    def transition(self, target: TaskState) -> TaskState:
        if not self.can(target):
            raise InvalidTransitionError(f"非法状态转移: {self.state} -> {target}")
        self.state = target
        return self.state
