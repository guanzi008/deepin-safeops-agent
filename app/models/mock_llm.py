from __future__ import annotations

from app.models.base_llm import BaseLLM


class MockLLM(BaseLLM):
    """无外部依赖的默认 LLM 回退。"""

    def generate(self, prompt: str, system_prompt: str = "") -> str:
        _ = prompt, system_prompt
        return "这是 MockLLM 的诊断说明：已按规则完成结构化分析与修复建议提取。"
