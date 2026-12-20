"""A small client for any OpenAI-compatible chat API (OpenRouter, Ollama, ...).

Settings come from environment variables (or a .env file, never committed):
  OPENROUTER_API_KEY  - API key (not needed for a local Ollama server)
  RENTGUARD_MODEL     - model id, e.g. a free model from https://openrouter.ai/models?q=free
  RENTGUARD_BASE_URL  - default https://openrouter.ai/api/v1 ; for Ollama: http://localhost:11434/v1

Every answer is cached on disk (.cache/llm/) by a hash of the request. Running the
evaluation twice therefore costs no extra requests, which matters with the free
limit of 50 requests per day, and the demo still works if the network fails.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Protocol

import requests

CACHE_DIR = Path(__file__).resolve().parent.parent / ".cache" / "llm"


class LLM(Protocol):
    name: str

    def complete(self, system: str, user: str) -> str: ...


class LLMError(RuntimeError):
    pass


class ChatAPI:
    def __init__(
        self,
        model: str | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
        use_cache: bool = True,
        min_interval_s: float = 3.5,  # free OpenRouter models: 20 requests per minute
        total_timeout_s: int | None = None,  # limit for one whole request, default 300 s
    ):
        try:  # read .env if python-dotenv is installed
            from dotenv import load_dotenv

            load_dotenv()
        except ImportError:
            pass
        self.model = model or os.getenv("RENTGUARD_MODEL")
        if not self.model:
            raise LLMError("Set RENTGUARD_MODEL (see .env.example).")
        self.base_url = (base_url or os.getenv("RENTGUARD_BASE_URL") or "https://openrouter.ai/api/v1").rstrip("/")
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        self.use_cache = use_cache
        self.min_interval_s = min_interval_s
        self.total_timeout_s = total_timeout_s or int(os.getenv("RENTGUARD_TIMEOUT_S", "300"))
        # Reasoning models (e.g. GLM) can "think" for many minutes. OpenRouter accepts
        # {"reasoning": {"effort": "low"}} to make the thinking short. Empty = do not send it.
        self.reasoning_effort = os.getenv("RENTGUARD_REASONING_EFFORT", "").strip().lower()
        self._last_call = 0.0
        self.name = self.model

    def _post(self, url: str, headers: dict, body: dict) -> requests.Response:
        """POST with a limit on the WHOLE request, not only on each read.

        While a model is "thinking", OpenRouter keeps the connection alive by sending empty
        bytes. A normal requests timeout restarts on every byte, so the call could hang for
        half an hour (this happened on 21 Dec, see DECISIONS.md). We read the answer in chunks
        and stop when total_timeout_s has passed.
        """
        start = time.time()
        resp = requests.post(url, headers=headers, json=body, timeout=(15, 60), stream=True)
        chunks = []
        for chunk in resp.iter_content(chunk_size=4096):
            chunks.append(chunk)
            if time.time() - start > self.total_timeout_s:
                resp.close()
                raise LLMError(
                    f"The model did not answer within {self.total_timeout_s // 60} minutes. "
                    "Free models are sometimes overloaded: try again later or set another RENTGUARD_MODEL."
                )
        resp._content = b"".join(chunks)  # so resp.json() and resp.text work as usual
        return resp

    def _cache_path(self, system: str, user: str) -> Path:
        # The reasoning setting changes the answer, so it is part of the key. When it is not set we keep
        # the old key, so answers cached before this setting existed stay valid.
        parts = [self.model, system, user] + ([self.reasoning_effort] if self.reasoning_effort else [])
        key = hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:32]
        return CACHE_DIR / f"{key}.json"

    def complete(self, system: str, user: str) -> str:
        path = self._cache_path(system, user)
        if self.use_cache and path.exists():
            return json.loads(path.read_text(encoding="utf-8"))["content"]

        wait = self.min_interval_s - (time.time() - self._last_call)
        if wait > 0:
            time.sleep(wait)
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        body = {
            "model": self.model,
            "temperature": 0,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        if self.reasoning_effort in ("low", "medium", "high"):
            body["reasoning"] = {"effort": self.reasoning_effort}
        for attempt in range(3):
            self._last_call = time.time()
            try:
                resp = self._post(f"{self.base_url}/chat/completions", headers, body)
            except requests.RequestException as e:  # no internet, timeout, connection dropped
                raise LLMError(f"Network problem while calling the model: {type(e).__name__}") from e
            if resp.status_code == 429 and attempt < 2:  # rate limited: wait and retry
                time.sleep(20 * (attempt + 1))
                continue
            if resp.status_code != 200:
                raise LLMError(f"LLM API error {resp.status_code}: {resp.text[:300]}")
            break
        data = resp.json()
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError(f"Unexpected API answer: {str(data)[:300]}") from e
        if not content:
            raise LLMError("The model returned an empty answer.")
        if "{" not in content:  # not JSON at all: do not cache it, or every rerun returns the same garbage
            return content
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"model": self.model, "content": content}, ensure_ascii=False), encoding="utf-8")
        return content
