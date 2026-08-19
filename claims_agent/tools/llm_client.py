"""
A thin LLM client wrapper.

Why this exists instead of calling anthropic.Anthropic() directly inside
every agent: it gives us one place to add retries, one place to swap
providers, and — critically for testing — a mock mode that lets the whole
graph run without hitting a real API. Senior engineers separate "the
agent's logic" from "how we talk to the model" for exactly this reason:
testability. You should be able to unit-test an agent's decision logic
without spending a single real token.
"""

from __future__ import annotations
import json
import os
import time
from typing import Any


class LLMError(Exception):
    pass


class LLMClient:
    def __init__(self, model: str = "claude-sonnet-4-6", mock_mode: bool | None = None):
        self.model = model
        # If no API key is set, fall back to mock mode automatically rather
        # than crashing — degrade gracefully instead of hard-failing on
        # missing config.
        self.mock_mode = mock_mode if mock_mode is not None else not bool(
            os.environ.get("ANTHROPIC_API_KEY")
        )
        if not self.mock_mode:
            import anthropic  # local import: don't require the package in mock mode
            self._client = anthropic.Anthropic()

    def structured_call(
        self,
        system_prompt: str,
        user_prompt: str,
        mock_response: dict[str, Any] | None = None,
        max_retries: int = 2,
    ) -> dict[str, Any]:
        """
        Calls the model and expects a JSON object back. Retries on
        malformed JSON (models occasionally wrap output in prose or
        markdown fences) rather than failing the whole pipeline on the
        first hiccup.
        """
        if self.mock_mode:
            if mock_response is None:
                raise LLMError("mock_mode is on but no mock_response was provided")
            return mock_response

        last_error: Exception | None = None
        for attempt in range(max_retries + 1):
            try:
                resp = self._client.messages.create(
                    model=self.model,
                    max_tokens=1024,
                    system=system_prompt + "\n\nRespond with ONLY a valid JSON object, no prose, no markdown fences.",
                    messages=[{"role": "user", "content": user_prompt}],
                )
                text = resp.content[0].text.strip()
                text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                return json.loads(text)
            except (json.JSONDecodeError, IndexError) as e:
                last_error = e
                time.sleep(0.5 * (attempt + 1))  # simple backoff before retrying
        raise LLMError(f"Failed to get valid JSON after {max_retries + 1} attempts: {last_error}")