from __future__ import annotations

import json
import logging

from mistralai.client import Mistral
from mistralai.client.errors import SDKError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

logger = logging.getLogger(__name__)


class MistralClient:
    def __init__(self, api_key: str, model: str = "codestral-latest") -> None:
        self.client = Mistral(api_key=api_key, timeout_ms=30_000)
        self.model = model

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type(SDKError),
        reraise=True,
    )
    async def complete(
        self,
        system: str,
        user: str,
        temperature: float = 0.1,
        max_tokens: int = 4096,
        json_mode: bool = True,
    ) -> str:
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        kwargs: dict = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        response = await self.client.chat.complete_async(**kwargs)
        content = response.choices[0].message.content or ""
        logger.debug("Mistral response length: %d chars", len(content))
        return content

    async def complete_json(self, system: str, user: str, **kwargs) -> dict:
        raw = await self.complete(system, user, json_mode=True, **kwargs)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("Mistral returned non-JSON: %s", raw[:200])
            return {}
