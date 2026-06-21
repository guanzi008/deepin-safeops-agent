"""Build markdown/json/email artifacts."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, List

from app.core.schemas import CommandResult, DiagnosisResult, EnvironmentContext, ReportBundle, VerificationResult
from app.safety.privacy_guard import sanitize_dict
from app.tools import email_assistant, report_tool
from app.storage.artifact_store import ArtifactStore


def _action_lines(actions: Iterable[str]) -> List[str]:
    return [f"{idx+1}. {action}" for idx, action in enumerate(actions)]


class ReporterAgent:
    def build(
        self,
        *,
        store: ArtifactStore,
        task_id: str,
        task_type: str,
        request_text: str,
        evidence: Iterable[str],
        suggested_actions: Iterable[str],
        verification: VerificationResult,
        collect_snapshot: str,
        environment_context: EnvironmentContext | None = None,
        skill_plan: Iterable[dict] | None = None,
        llm=None,
    ) -> ReportBundle:
        evidence_list = list(evidence)
        action_list = list(suggested_actions)
        skill_items = list(skill_plan or [])
        environment_text = environment_context.compact_text() if environment_context else ""
        diagnosis_text = verification.summary if verification else "无额外诊断"
        if llm is not None:
            prompt = "\n".join(
                [
                    "请基于以下证据生成一段面向用户的 deepin 系统诊断说明。",
                    "不要编造已经执行的结果，不要要求直接执行危险命令。",
                    f"任务类型: {task_type}",
                    f"用户问题: {request_text}",
                    f"桌面上下文: {environment_text}",
                    f"智能体分工: {skill_items}",
                    f"系统快照: {collect_snapshot}",
                    f"诊断证据: {evidence_list}",
                    f"建议动作: {action_list}",
                    f"验证状态: {diagnosis_text}",
                ]
            )
            try:
                if hasattr(llm, "generate_for_task"):
                    diagnosis_text = llm.generate_for_task("diagnosis", prompt)
                else:
                    diagnosis_text = llm.generate(prompt)
            except Exception:
                diagnosis_text = verification.summary if verification else "模型增强不可用，已使用规则诊断摘要"

        context = {
            "task_id": task_id,
            "task_type": task_type,
            "request": request_text,
            "system_snapshot": collect_snapshot,
            "evidence": evidence_list,
            "actions": _action_lines(action_list),
            "diagnosis": diagnosis_text,
            "status": verification.summary if verification else "未验证",
            "environment_context": environment_text,
            "skill_plan": skill_items,
        }

        markdown_path = Path(store.markdown_path)
        md_content = report_tool.render_markdown_report(context)
        report_md = report_tool.write_markdown(markdown_path, md_content)

        if task_type == "email_report" and environment_context is not None:
            email_subject, email_body = email_assistant.compose_work_order(
                request_text=request_text,
                task_id=task_id,
                task_type=task_type,
                context=environment_context,
                evidence=evidence_list,
                actions=_action_lines(action_list),
                status=verification.summary if verification else "",
                diagnosis=diagnosis_text,
            )
            if llm is not None:
                prompt = "\n".join(
                    [
                        "请把以下邮件草稿润色成自然、清晰、不过度客套的中文邮件。",
                        "保留事实，不要编造收件人、执行结果或已发送状态。",
                        email_body,
                    ]
                )
                try:
                    if hasattr(llm, "generate_for_task"):
                        enhanced = llm.generate_for_task("email_report", prompt)
                    else:
                        enhanced = llm.generate(prompt)
                    if enhanced and len(enhanced.strip()) > 20:
                        email_body = enhanced.strip() + "\n"
                except Exception:
                    pass
            Path(store.email_path).write_text(email_body, encoding="utf-8")
        else:
            email_subject = f"[deepin 诊断] {task_type} 任务 {task_id}"
            report_tool.write_email_draft(
                Path(store.email_path),
                subject=email_subject,
                request=request_text,
                system_snapshot=collect_snapshot,
                evidence=evidence_list,
                actions=_action_lines(action_list),
                status=verification.summary if verification else "",
                environment_context=environment_text,
                skill_plan=skill_items,
            )

        json_payload = {
            "task_id": task_id,
            "task_type": task_type,
            "request": request_text,
            "system_snapshot": collect_snapshot,
            "environment_context": environment_context.to_dict() if environment_context else {},
            "skill_plan": skill_items,
            "evidence": evidence_list,
            "actions": list(_action_lines(action_list)),
            "model_diagnosis": diagnosis_text,
            "verification": verification.__dict__ if verification else {},
        }

        json_path = report_tool.write_json(Path(store.json_path), sanitize_dict(json_payload))
        support_bundle_path = report_tool.write_support_bundle(
            Path(store.support_path),
            [
                "Deepin SafeOps Agent 工单支持材料",
                f"task_id={task_id}",
                f"task_type={task_type}",
                f"markdown={markdown_path.name}",
                f"json={Path(store.json_path).name}",
                f"email={Path(store.email_path).name}",
            ],
        )

        return ReportBundle(
            markdown_path=report_md,
            json_path=json_path,
            email_subject=email_subject,
            email_body=Path(store.email_path).read_text(encoding="utf-8"),
            email_body_path=str(store.email_path),
            repair_script_path=str(store.script_path),
            support_bundle_path=support_bundle_path,
            artifact_path=str(store.path),
            task_id=task_id,
        )
