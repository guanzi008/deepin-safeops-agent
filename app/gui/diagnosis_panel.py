"""Diagnosis panel — displays plan, evidence, and results during a task."""
from __future__ import annotations

from typing import Dict, List

from app.core.schemas import CommandResult, DiagnosisResult, VerificationResult


def format_plan(plan_text: str) -> str:
    """Format the diagnosis plan for display."""
    return plan_text


def format_evidence(evidence: List[str]) -> str:
    """Format evidence items for display."""
    if not evidence:
        return "无"
    return "\n".join(f"• {item}" for item in evidence)


def format_result(diagnosis: DiagnosisResult) -> str:
    """Format a DiagnosisResult for display."""
    lines = [
        f"结论: {diagnosis.root_cause}",
        f"置信度: {diagnosis.confidence:.0%}",
        f"证据:",
        format_evidence(diagnosis.evidence),
    ]
    if diagnosis.suggested_actions:
        lines.append("建议修复:")
        for action in diagnosis.suggested_actions:
            lines.append(f"  [{action.risk.value}] {action.title}: {action.command}")
    return "\n".join(lines)


def format_verification(verification: VerificationResult) -> str:
    """Format a VerificationResult for display."""
    status = "✅ 通过" if verification.passed else "❌ 未通过"
    lines = [
        f"验证结果: {status}",
        f"摘要: {verification.summary}",
    ]
    if verification.evidence:
        lines.append("证据:")
        lines.append(format_evidence(verification.evidence))
    return "\n".join(lines)
