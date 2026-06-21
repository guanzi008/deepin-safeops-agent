"""Baidu ERNIE model router following the activity dual-model setup."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from app.models.base_llm import BaseLLM
from app.models.ernie_client import ErnieClient

MODEL_LITE = "ernie-lite"
MODEL_STRONG = "ernie-3.5"

MODEL_ROUTING: Dict[str, str] = {
    "intent": "lite",
    "summary": "lite",
    "classify": "lite",
    "general": "lite",
    "email": "strong",
    "email_report": "strong",
    "diagnosis": "strong",
    "printer": "strong",
    "audio": "strong",
    "network": "strong",
    "apt": "strong",
    "report": "strong",
}


@dataclass
class RoutedModel:
    level: str
    model: str


class BaiduModelRouter(BaseLLM):
    """Route SafeOps text-generation tasks to two Baidu ERNIE models."""

    def __init__(
        self,
        *,
        lite_client: ErnieClient,
        strong_client: ErnieClient,
        lite_model: str = MODEL_LITE,
        strong_model: str = MODEL_STRONG,
    ) -> None:
        self.lite_client = lite_client
        self.strong_client = strong_client
        self.lite_model = lite_model
        self.strong_model = strong_model

    def get_model_for_task(self, task_type: str) -> RoutedModel:
        level = MODEL_ROUTING.get(task_type, "lite")
        model = self.strong_model if level == "strong" else self.lite_model
        return RoutedModel(level=level, model=model)

    def generate(self, prompt: str, system_prompt: str = "") -> str:
        return self.generate_for_task("diagnosis", prompt, system_prompt)

    def generate_for_task(self, task_type: str, prompt: str, system_prompt: str = "") -> str:
        routed = self.get_model_for_task(task_type)
        if routed.level == "strong":
            try:
                return self.strong_client.generate(prompt, system_prompt)
            except Exception:
                return self.lite_client.generate(prompt, system_prompt)
        return self.lite_client.generate(prompt, system_prompt)

    def status(self) -> Dict[str, object]:
        return {
            "lite_model": self.lite_model,
            "strong_model": self.strong_model,
            "routing_table": MODEL_ROUTING,
        }
