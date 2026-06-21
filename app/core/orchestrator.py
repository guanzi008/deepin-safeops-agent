"""Coordinator for SafeOps diagnosis flow."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional

from app.agents.collector_agent import CollectorAgent, diagnose_from_data
from app.agents.operator_agent import OperatorAgent
from app.agents.planner_agent import PlannerAgent
from app.agents.reporter_agent import ReporterAgent
from app.agents.router_agent import RouterAgent
from app.agents.verifier_agent import verify
from app.context.environment_sensor import EnvironmentSensor
from app.core.schemas import CommandResult, DiagnosisPlan, DiagnosisResult, EnvironmentContext, TaskType, UserRequest
from app.core.task_state import InvalidTransitionError, TaskState, TaskStateMachine
from app.safety.audit_log import AuditLogger
from app.skills.registry import SkillRegistry
from app.storage.artifact_store import ArtifactStore
from app.tools.command_runner import CommandRunner
from app.safety.privacy_guard import sanitize_dict
from app.config import task_timestamp


class Orchestrator:
    def __init__(self, *, mock: bool = True, root: Path | None = None, llm=None) -> None:
        self.mock = mock
        self.root = root
        self.llm = llm
        self.router = RouterAgent()
        self.planner = PlannerAgent()
        self.collector = CollectorAgent()
        self.state_machine = TaskStateMachine()
        self.environment_sensor = EnvironmentSensor()
        self.skill_registry = SkillRegistry()

    def _new_task_id(self, request: str) -> str:
        return f"task-{task_timestamp()}-{abs(hash(request)) % 10000:04d}"

    def _snapshot_to_text(
        self,
        task_type: TaskType,
        collect_result: Dict[str, CommandResult],
        environment_context: EnvironmentContext | None = None,
    ) -> str:
        if not collect_result:
            return "未采集到系统环境"
        context_text = environment_context.compact_text() if environment_context else ""
        if task_type == TaskType.EMAIL_REPORT:
            os_release = collect_result.get("cat /etc/os-release")
            parts = []
            if os_release and os_release.stdout.strip():
                parts.append(os_release.stdout.strip())
            if context_text:
                parts.append(context_text)
            return "\n".join(parts)
        keys = [
            "cat /etc/os-release",
            "uname -a",
            "df -h",
            "free -h",
            "nmcli dev status",
            "nmcli conn show --active",
            "dpkg --audit",
            "apt-cache policy",
            "systemctl status cups --no-pager",
            "systemctl --user status pipewire --no-pager",
            "systemctl --user status pipewire-pulse --no-pager",
        ]
        lines = []
        for key in keys:
            value = collect_result.get(key)
            if value is None:
                continue
            snippet = (value.stdout or "").replace("\n", " ").strip()
            if snippet:
                lines.append(f"{key}: {snippet}")
        if context_text:
            lines.append("environment_context: " + context_text.replace("\n", " | "))
        # Fallback: use all available keys not in the expected list
        if not lines:
            for key, value in collect_result.items():
                snippet = (value.stdout or "").replace("\n", " ").strip()
                if snippet:
                    lines.append(f"{key}: {snippet}")
        return "\n".join(lines) if lines else "系统快照为空"

    def _transition(self, audit: AuditLogger, task_id: str, target: TaskState, **kwargs: object) -> None:
        prev = self.state_machine.state.value
        self.state_machine.transition(target)
        audit.log_state(
            task_id=task_id,
            state_from=prev,
            state_to=target.value,
            action=target.value,
            risk_level=kwargs.get("risk_level", "readonly"),
            requires_confirmation=bool(kwargs.get("requires_confirmation", False)),
            user_confirmed=bool(kwargs.get("user_confirmed", False)),
            result_summary=kwargs.get("result_summary", "") if isinstance(kwargs.get("result_summary", ""), str) else "",
        )

    def run(
        self,
        request_text: str,
        *,
        confirmation_cb: Optional[Callable[[object], bool]] = None,
    ) -> Dict[str, object]:
        self.state_machine = TaskStateMachine()
        confirmation_cb = confirmation_cb or (lambda action: False)
        task_id = self._new_task_id(request_text)
        store = ArtifactStore(task_id=task_id, root=self.root)
        audit = AuditLogger(store.audit_log)
        command_audit = AuditLogger(store.commands_log)
        runner = CommandRunner(
            dry_run=self.mock,
            timeout_seconds=10,
            task_id=task_id,
            audit_logger=command_audit,
        )
        operator = OperatorAgent(runner)
        request = UserRequest(text=request_text, created_at=datetime.utcnow().isoformat(), task_id=task_id)
        environment_context = self.environment_sensor.capture(request_text, mock=self.mock)
        report = None

        def transition(target: TaskState, **kwargs: object) -> None:
            self._transition(audit, task_id, target, **kwargs)

        try:
            transition(TaskState.ROUTING)
            task_type = self.router.route(request_text, environment_context)
            skill_plan = self.skill_registry.match(task_type, environment_context, request_text)

            transition(TaskState.PLANNING)
            plan: DiagnosisPlan = self.planner.plan(task_type, environment_context=environment_context)

            transition(TaskState.COLLECTING)
            collect_result = self.collector.collect(
                task_type,
                runner,
                mock=self.mock,
                environment_context=environment_context,
            )
            evidence = diagnose_from_data(task_type, collect_result, environment_context=environment_context)
            root_cause = evidence[0] if evidence else "未产生诊断结论"

            transition(TaskState.DIAGNOSING)
            if task_type == TaskType.UNKNOWN:
                suggested = []
                confidence = 0.5
            else:
                suggested = [step for step in plan.repair_steps]
                confidence = 0.9 if evidence else 0.7

            diagnosis = DiagnosisResult(
                task_type=task_type,
                root_cause=root_cause,
                evidence=list(evidence),
                suggested_actions=suggested,
                confidence=confidence,
            )

            collect_snapshot = self._snapshot_to_text(task_type, collect_result, environment_context)
            verification_input_before = {k: v.stdout for k, v in collect_result.items()}
            executed_actions: List[CommandResult] = []
            script_steps = []

            if suggested:
                transition(TaskState.WAITING_CONFIRMATION)
                run_result = operator.execute(
                    suggested,
                    confirmation_cb=confirmation_cb,
                    mock=self.mock,
                )
                executed_actions = run_result["executed"]
                script_steps = run_result["script_steps"]
                if executed_actions:
                    transition(TaskState.EXECUTING)
                    transition(TaskState.VERIFYING)
                    after_collect = self.collector.collect(
                        task_type,
                        runner,
                        mock=self.mock,
                        environment_context=environment_context,
                    )
                    verification = verify(task_type.value, verification_input_before, {k: v.stdout for k, v in after_collect.items()})
                    transition(TaskState.REPORTING)
                elif script_steps:
                    verification = verify(task_type.value, verification_input_before, verification_input_before)
                    transition(TaskState.REPORTING)
                else:
                    verification = verify(task_type.value, verification_input_before, verification_input_before)
                    transition(TaskState.REPORTING)
            else:
                transition(TaskState.VERIFYING)
                verification = verify(task_type.value, verification_input_before, verification_input_before)
                transition(TaskState.REPORTING)

            report = ReporterAgent().build(
                store=store,
                task_id=task_id,
                task_type=task_type.value,
                request_text=request_text,
                evidence=diagnosis.evidence,
                suggested_actions=[step.command for step in diagnosis.suggested_actions],
                verification=verification,
                collect_snapshot=collect_snapshot,
                environment_context=environment_context,
                skill_plan=[item.to_dict() for item in skill_plan],
                llm=self.llm,
            )

            if script_steps:
                report_tool_path = report.repair_script_path
                from app.tools import report_tool as report_tool_module

                report_tool_module.generate_repair_script(
                    Path(report_tool_path),
                    steps=[s.command for s in script_steps],
                    task_id=task_id,
                )

            transition(TaskState.DONE)

            task_payload = {
                "task_id": task_id,
                "request": request.__dict__,
                "task_type": task_type.value,
                "state": self.state_machine.state.value,
                "environment_context": sanitize_dict(environment_context.to_dict()),
                "skill_plan": sanitize_dict([item.to_dict() for item in skill_plan]),
                "plan": {
                    "collect": [s.__dict__ for s in plan.collect_steps],
                    "repair": [s.__dict__ for s in plan.repair_steps],
                },
                "collect": {k: sanitize_dict(v.__dict__) for k, v in collect_result.items()},
                "diagnosis": sanitize_dict(
                    {
                        "task_type": diagnosis.task_type.value,
                        "root_cause": diagnosis.root_cause,
                        "evidence": diagnosis.evidence,
                        "suggested_actions": [s.__dict__ for s in diagnosis.suggested_actions],
                        "confidence": diagnosis.confidence,
                    }
                ),
                "verification": sanitize_dict(verification.__dict__),
                "executed": [r.__dict__ for r in executed_actions],
                "report": sanitize_dict(report.__dict__),
            }
            store.write_task_json(task_payload)

            return {
                "task_id": task_id,
                "task_type": task_type.value,
                "state": self.state_machine.state.value,
                "diagnosis": diagnosis,
                "verification": verification,
                "report": report,
                "artifact_dir": str(store.path),
            }
        except InvalidTransitionError as exc:
            try:
                transition(TaskState.FAILED)
            except Exception:
                pass
            store.write_task_json({"task_id": task_id, "error": str(exc)})
            return {"task_id": task_id, "state": self.state_machine.state.value, "error": str(exc)}
        except Exception as exc:
            try:
                transition(TaskState.FAILED, result_summary=str(exc))
            except Exception:
                pass
            store.write_task_json({"task_id": task_id, "error": str(exc)})
            return {"task_id": task_id, "state": self.state_machine.state.value, "error": str(exc)}
