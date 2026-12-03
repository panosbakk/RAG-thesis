"""
Client for a language model served by Ollama through its HTTP API.

Every LLM call in the project goes through `LLMClient.generate()`, so the
server address, the model, timeouts and caching are configured in ONE place.

Configuration:
    - Server address: the `base_url` argument, or the OLLAMA_BASE_URL
      environment variable, or http://localhost:11434.
    - Model: the `model` argument (default below).

Requires:  pip install requests
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import requests

DEFAULT_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DEFAULT_MODEL = "nemotron-3-nano:4b"
DEFAULT_CACHE_DIR = Path("./.chunk_cache")


class LLMError(Exception):
    """Raised when the LLM server cannot be reached or returns an unusable answer."""


class LLMClient:
    """
    Sends chat requests to Ollama's /api/chat endpoint.

    Answers are cached on disk: asking the same question (same model, system
    prompt, prompt and options) a second time returns the saved answer instead
    of calling the model again. This makes re-running the chunking pipeline free.
    """

    def __init__(
        self,
        model = DEFAULT_MODEL,
        base_url = DEFAULT_BASE_URL,
        think = False,
        timeout = 120.0,
        cache_dir = DEFAULT_CACHE_DIR,
    ):
        """
        Args:
            model:     Name of the Ollama model, e.g. "nemotron-3-nano:4b".
            base_url:  Address of the Ollama server, e.g. "http://localhost:11434".
            think:     Whether the model may produce a "thinking" phase first.
                       Off by default: faster, and the answer is what we need.
            timeout:   Seconds to wait for one answer before giving up.
            cache_dir: Folder for the answer cache. None disables caching.
        """
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.think = think
        self.timeout = timeout
        self.cache_dir = Path(cache_dir) if cache_dir else None

    # ------------------------------------------------------------------ #
    def generate(
        self,
        prompt,
        system,
        temperature = 0.1,
        num_predict = 512,
    ):
        """
        Ask the model one question and return its answer.

        Args:
            prompt:      The user message (e.g. the text to summarize).
            system:      The system message (the instructions for the model).
            temperature: Randomness. 0.0 = as deterministic as possible.
            num_predict: Maximum number of tokens in the answer.

        Returns:
            The answer text, stripped of surrounding whitespace.

        Raises:
            LLMError: if the server is unreachable or its reply is not valid.
        """
        payload = {
            "model": self.model,
            "stream": False,  # get the whole answer in one response
            "think": self.think,
            "options": {"temperature": temperature, "num_predict": num_predict},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }

        cache_file = self._cache_file(payload)
        cached = self._read_cache(cache_file)
        if cached is not None:
            return cached

        answer = self._post_chat(payload)
        if answer:  # never cache an empty answer: it would be served forever
            self._write_cache(cache_file, answer)
        return answer

    def is_available(self):
        """Return True if the Ollama server answers (quick health check)."""
        try:
            return requests.get(f"{self.base_url}/api/tags", timeout=5).ok
        except requests.RequestException:
            return False

    # ------------------------------------------------------------------ #
    def _post_chat(self, payload):
        """Send the request to /api/chat and return the answer text."""
        url = f"{self.base_url}/api/chat"
        try:
            response = requests.post(url, json=payload, timeout=self.timeout)
            response.raise_for_status()
            return response.json()["message"]["content"].strip()
        except (requests.RequestException, KeyError, ValueError) as exc:
            # RequestException: network problem or HTTP error status
            # KeyError / ValueError: the reply was not the JSON we expected
            raise LLMError(f"LLM request to {url} failed: {exc}") from exc

    # ---- cache -------------------------------------------------------- #
    def _cache_file(self, payload):
        """Path of the cache file for this exact request (None if caching is off)."""
        if self.cache_dir is None:
            return None
        key = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        digest = hashlib.md5(key.encode("utf-8")).hexdigest()
        return self.cache_dir / f"llm_{digest}.json"

    @staticmethod
    def _read_cache(path):
        """Return the cached answer, or None if there is none (or it is unreadable)."""
        if path is None or not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))["response"]
        except (ValueError, KeyError):
            return None  # corrupt cache file: ignore it and ask the model again

    @staticmethod
    def _write_cache(path, answer):
        """Save an answer to the cache (does nothing if caching is off)."""
        if path is None:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"response": answer}, ensure_ascii=False, indent=2), encoding="utf-8")