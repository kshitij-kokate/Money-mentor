from __future__ import annotations

import json
from typing import TypeVar

from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

from ..config import settings
from ..logging import logger

try:
    import google.generativeai as genai
except Exception:  # pragma: no cover
    genai = None


TModel = TypeVar("TModel", bound=BaseModel)


class GeminiService:
    def __init__(self) -> None:
        self._configured = bool(settings.gemini_api_key and genai)
        self._model = None
        if self._configured:
            genai.configure(api_key=settings.gemini_api_key)
            self._model = genai.GenerativeModel(settings.gemini_model)

    @property
    def configured(self) -> bool:
        return self._configured and self._model is not None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(initial=1, max=6), reraise=True)
    async def generate_json(self, prompt: str, schema: type[TModel]) -> TModel:
        if not self.configured:
            raise RuntimeError("Gemini is not configured")

        response = await self._model.generate_content_async(
            prompt,
            generation_config={
                "temperature": 0.2,
                "response_mime_type": "application/json",
            },
        )

        text = (response.text or "").strip()
        if not text:
            raise RuntimeError("Gemini returned empty response")

        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            # last-ditch extraction in case provider wraps json
            start = text.find("{")
            end = text.rfind("}")
            if start < 0 or end <= start:
                raise
            payload = json.loads(text[start : end + 1])

        return schema.model_validate(payload)

    async def safe_generate_json(self, prompt: str, schema: type[TModel]) -> TModel | None:
        if not self.configured:
            return None
        try:
            return await self.generate_json(prompt, schema)
        except Exception as exc:
            logger.warning("Gemini structured call failed: %s", exc)
            return None
