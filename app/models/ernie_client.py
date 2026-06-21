from __future__ import annotations

import json
import urllib.parse
import urllib.request

from app import config
from app.models.base_llm import BaseLLM

SAFEOPS_SYSTEM_PROMPT = """你是 deepin SafeOps Agent 的诊断规划助手。
你只能生成解释、总结、计划和报告。
你不能要求系统直接执行危险命令。
你不能编造已经执行的结果。
所有系统修改都必须要求用户确认。
如果证据不足，请明确说明需要继续采集。"""


class ErnieClient(BaseLLM):
    def __init__(
        self,
        api_key: str | None = None,
        secret_key: str | None = None,
        *,
        access_token: str | None = None,
        model: str | None = None,
        endpoint: str | None = None,
        timeout_seconds: int = 30,
    ) -> None:
        self.api_key = api_key or config.ERNIE_API_KEY or ""
        self.secret_key = secret_key or config.ERNIE_SECRET_KEY or ""
        self.access_token = access_token or ""
        self.model = model or config.ERNIE_MODEL
        self.endpoint = endpoint or "https://qianfan.baidubce.com/v2/chat/completions"
        self.timeout_seconds = timeout_seconds

    def generate(self, prompt: str, system_prompt: str = "") -> str:
        if not (self.access_token or (self.api_key and self.secret_key)):
            raise RuntimeError("ErnieClient missing Baidu API credentials")

        if self.access_token:
            try:
                return self._generate_with_erniebot(prompt, system_prompt)
            except ImportError:
                pass

        token = self.access_token or self._fetch_access_token()
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt or SAFEOPS_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        endpoint = self.endpoint
        headers = {"Content-Type": "application/json"}

        if "{access_token}" in self.endpoint:
            endpoint = endpoint.format(
                access_token=urllib.parse.quote(token),
                model=urllib.parse.quote(self.model),
            )
        elif "{model}" in self.endpoint:
            endpoint = endpoint.format(model=urllib.parse.quote(self.model))
        elif "access_token=" not in endpoint:
            headers["Authorization"] = f"Bearer {token}"

        request = urllib.request.Request(endpoint, data=data, headers=headers, method="POST")
        with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
        return self._extract_text(body)

    def _generate_with_erniebot(self, prompt: str, system_prompt: str = "") -> str:
        import erniebot  # type: ignore

        erniebot.api_type = "aistudio"
        erniebot.access_token = self.access_token
        response = erniebot.ChatCompletion.create(
            model=self.model,
            messages=[
                {"role": "user", "content": f"{system_prompt or SAFEOPS_SYSTEM_PROMPT}\n\n{prompt}"},
            ],
            temperature=0.2,
        )
        if hasattr(response, "get_result"):
            return str(response.get_result())
        if isinstance(response, dict):
            return self._extract_text(response)
        return str(response)

    def _fetch_access_token(self) -> str:
        params = urllib.parse.urlencode(
            {
                "grant_type": "client_credentials",
                "client_id": self.api_key,
                "client_secret": self.secret_key,
            }
        )
        url = f"https://aip.baidubce.com/oauth/2.0/token?{params}"
        with urllib.request.urlopen(url, timeout=self.timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
        token = body.get("access_token")
        if not token:
            raise RuntimeError(f"Failed to fetch Baidu access token: {body}")
        return str(token)

    @staticmethod
    def _extract_text(body: dict) -> str:
        choices = body.get("choices")
        if isinstance(choices, list) and choices:
            message = choices[0].get("message", {})
            if isinstance(message, dict) and message.get("content"):
                return str(message["content"])
        for key in ("result", "output_text", "content"):
            if body.get(key):
                return str(body[key])
        return json.dumps(body, ensure_ascii=False)
