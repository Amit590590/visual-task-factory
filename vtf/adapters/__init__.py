"""Pluggable model adapters. Add a model by subclassing ModelAdapter and registering it in ADAPTERS."""
from __future__ import annotations

import os
import random
import re
import threading
import time
from dataclasses import dataclass, field

from ..core import Task


@dataclass
class ModelResponse:
    text: str
    model: str
    latency_s: float
    error: str | None = None
    usage: dict = field(default_factory=dict)


class ModelAdapter:
    name = "base"

    def answer(self, image_png: bytes, prompt: str, task: Task) -> ModelResponse:  # pragma: no cover
        raise NotImplementedError


class OracleAdapter(ModelAdapter):
    """Answers with the ground truth wrapped in chatty text: checks the harness + verifier end-to-end (must be 100%)."""

    name = "oracle"

    def answer(self, image_png, prompt, task):
        v = task.answer.value
        if task.answer.type == "choice":
            v = str(v).upper() if random.Random(task.seed).random() < 0.5 else f"**{v}**"
        return ModelResponse(f"Looking at the image carefully...\nThe result is {v}.\nANSWER: {v}", self.name, 0.0)


class RandomAdapter(ModelAdapter):
    """Chance baseline: uniform over choices; numeric guesses from a fixed broad prior (never sees the truth)."""

    name = "random"

    def answer(self, image_png, prompt, task):
        r = random.Random(task.seed ^ 0xABCD)
        a = task.answer
        if a.type == "choice":
            g = r.choice(a.choices)
        elif a.type == "int":
            g = r.randint(0, 12)
        elif a.type == "float":
            g = r.uniform(0, 100)
        elif a.type == "time":
            g = f"{r.randint(1, 12)}:{r.randint(0, 59):02d}"
        else:
            g = ""
        return ModelResponse(f"ANSWER: {g}", self.name, 0.0)


class GeminiAdapter(ModelAdapter):
    """Google Gemini via the official google-genai SDK.

    Primary model with automatic fallback on 503/504/timeouts; a small circuit breaker routes straight to the
    fallback after repeated primary failures and re-probes the primary periodically."""

    name = "gemini"

    def __init__(self, model="gemini-3.5-flash", fallback="gemini-3.5-flash-lite", timeout_s=240, temperature=0.0,
                 breaker_after=10**9, reprobe_every=25):
        from google import genai
        from google.genai import types

        self.types = types
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        self.client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=int(timeout_s * 1000)))
        self.model, self.fallback = model, fallback
        self.temperature = temperature
        self.breaker_after, self.reprobe_every = breaker_after, reprobe_every
        self._fails = 0
        self._since_open = 0
        self._lock = threading.Lock()
        self.name = f"gemini:{model}"

    def _call(self, model, image_png, prompt):
        t = self.types
        cfg = t.GenerateContentConfig(temperature=self.temperature, max_output_tokens=8192)
        # Streaming keeps the connection alive while the model "thinks" (non-streaming calls to thinking models
        # can sit idle long enough for intermediaries to drop them).
        text, u, version = "", None, None
        for ch in self.client.models.generate_content_stream(
            model=model,
            contents=[t.Part.from_bytes(data=image_png, mime_type="image/png"), prompt],
            config=cfg,
        ):
            text += ch.text or ""
            u = getattr(ch, "usage_metadata", None) or u
            version = getattr(ch, "model_version", None) or version
        usage = {k: getattr(u, k, None) for k in ("prompt_token_count", "candidates_token_count", "thoughts_token_count")} if u else {}
        usage["model_version"] = version
        return text, usage

    @staticmethod
    def _retryable(e: Exception) -> bool:
        s = f"{type(e).__name__} {e}".lower()
        return any(k in s for k in ("503", "504", "unavailable", "deadline", "timeout", "timed out", "overloaded", "500"))

    def answer(self, image_png, prompt, task):
        with self._lock:
            use_primary = self._fails < self.breaker_after or self._since_open % self.reprobe_every == 0
            if self._fails >= self.breaker_after:
                self._since_open += 1
        order = [self.model, self.fallback] if use_primary else [self.fallback]
        last_err = None
        for model in order:
            for attempt in range(8):
                t0 = time.time()
                try:
                    text, usage = self._call(model, image_png, prompt)
                    if model != self.model and last_err:
                        usage["fallback_reason"] = last_err
                    if model == self.model:
                        with self._lock:
                            self._fails, self._since_open = 0, 0
                    return ModelResponse(text, model, time.time() - t0, None, usage)
                except Exception as e:  # noqa: BLE001
                    last_err = f"{type(e).__name__}: {str(e)[:600]}"
                    s = last_err.lower()
                    if "429" in s or "resource_exhausted" in s:
                        if "per day" in s or "perday" in s:
                            break  # daily quota gone for this model: try the fallback
                        m = re.search(r"retry in ([\d.]+)s", str(e))
                        time.sleep(min(60.0, (float(m.group(1)) if m else 10.0) + 2 + 3 * attempt))
                        continue
                    if self._retryable(e):
                        if model == self.model:
                            with self._lock:
                                self._fails += 1
                        break  # go to fallback
                    return ModelResponse("", model, time.time() - t0, last_err)
        return ModelResponse("", order[-1], 0.0, last_err)


ADAPTERS = {"oracle": OracleAdapter, "random": RandomAdapter, "gemini": GeminiAdapter}


def get_adapter(name: str, **kw) -> ModelAdapter:
    return ADAPTERS[name](**kw)
