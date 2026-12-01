"""Evaluation harness: send each task to a model adapter, verify the reply, append to results.jsonl.

Resumable: tasks already present in results.jsonl are skipped, so long runs can be chunked (--max-seconds)."""
from __future__ import annotations

import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from .adapters import ModelAdapter
from .core import Task
from .verifier import verify


def _done_ids(path):
    if not os.path.exists(path):
        return set()
    with open(path) as f:
        return {json.loads(line)["task_id"] for line in f if line.strip()}


def evaluate(root: str, tasks: list[Task], adapter: ModelAdapter, out_dir: str, workers: int = 4,
             max_seconds: float | None = None, limit: int | None = None, log=print) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "results.jsonl")
    done = _done_ids(path)
    todo = [t for t in tasks if t.task_id not in done]
    if limit is not None:
        todo = todo[:limit]
    t_start = time.time()
    lock = threading.Lock()
    n_ok = n_new = 0

    def run(t: Task):
        if max_seconds and time.time() - t_start > max_seconds:
            return None
        with open(os.path.join(root, t.image), "rb") as f:
            img = f.read()
        resp = adapter.answer(img, t.prompt(), t)
        v = verify(t.answer, resp.text)
        rec = {
            "task_id": t.task_id, "family": t.family, "qtype": t.qtype, "difficulty": t.difficulty, "knobs": t.knobs,
            "question": t.question, "truth": t.answer.value, "answer_type": t.answer.type, "tolerance": t.answer.tolerance,
            "image": t.image, "raw": resp.text, "parsed": v.parsed, "correct": v.correct and resp.error is None,
            "failure_mode": ("api_error" if resp.error else v.failure_mode), "abs_error": v.error,
            "model": resp.model, "latency_s": round(resp.latency_s, 2), "error": resp.error, "usage": resp.usage,
        }
        return rec

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(run, t) for t in todo]
        for fu in as_completed(futs):
            rec = fu.result()
            if rec is None:
                continue
            with lock:
                with open(path, "a") as f:
                    f.write(json.dumps(rec) + "\n")
                n_new += 1
                n_ok += rec["correct"]
    remaining = len([t for t in tasks if t.task_id not in _done_ids(path)])
    log(f"evaluated {n_new} new tasks ({n_ok} correct) in {time.time() - t_start:.0f}s; {remaining} remaining")
    return {"new": n_new, "correct": n_ok, "remaining": remaining}
