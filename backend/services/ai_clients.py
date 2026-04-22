from __future__ import annotations

from typing import Optional

import httpx

from backend.core.config import settings


class LLMClient:
    def generate_sql(self, system_prompt: str, prompt: str) -> Optional[str]:
        if settings.llm_provider == "openai" and settings.openai_api_key:
            return self._call_openai(system_prompt, prompt)
        if settings.llm_provider == "ollama":
            return self._call_ollama(system_prompt, prompt)
        return None

    def _call_openai(self, system_prompt: str, prompt: str) -> str:
        response = httpx.post(
            f"{settings.openai_base_url.rstrip('/')}/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.openai_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.openai_model,
                "temperature": 0,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=30.0,
        )
        response.raise_for_status()
        payload = response.json()
        return payload["choices"][0]["message"]["content"]

    def _call_ollama(self, system_prompt: str, prompt: str) -> str:
        response = httpx.post(
            f"{settings.ollama_base_url.rstrip('/')}/api/generate",
            json={
                "model": settings.ollama_model,
                "prompt": f"{system_prompt}\n\n{prompt}",
                "stream": False,
                "options": {"temperature": 0},
            },
            timeout=30.0,
        )
        response.raise_for_status()
        payload = response.json()
        return payload.get("response", "")
