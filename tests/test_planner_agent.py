from app.agents.planner_agent import PlannerAgent
from app.core.schemas import TaskType


def test_planner_generates_printer_steps():
    agent = PlannerAgent()
    plan = agent.plan(TaskType.PRINTER)
    assert plan.task_type == TaskType.PRINTER
    assert len(plan.collect_steps) > 0
    assert len(plan.repair_steps) > 0
    for step in plan.collect_steps:
        assert step.id
        assert step.command


def test_planner_generates_audio_steps():
    agent = PlannerAgent()
    plan = agent.plan(TaskType.AUDIO)
    assert plan.task_type == TaskType.AUDIO
    assert len(plan.collect_steps) > 0


def test_planner_generates_apt_steps():
    agent = PlannerAgent()
    plan = agent.plan(TaskType.APT)
    assert plan.task_type == TaskType.APT
    assert len(plan.repair_steps) > 0


def test_planner_handles_unknown():
    agent = PlannerAgent()
    plan = agent.plan(TaskType.UNKNOWN)
    assert plan.task_type == TaskType.UNKNOWN
