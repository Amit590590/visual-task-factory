"""Dataset builder: seeded generation -> oracle self-validation -> dedup -> tasks.jsonl + images.

Every task stores the exact seed that produced it; `make_task(family, difficulty, qtype, seed)` rebuilds
the identical image (byte-for-byte) and answer, which `validate` checks."""
from __future__ import annotations

import copy
import json
import os
from collections import Counter, defaultdict

import numpy as np

from . import families  # noqa: F401  (registers families)
from .core import DIFFICULTIES, REGISTRY, AnswerSpec, Rejected, Task, average_hash, derive_seed, hamming, png_bytes, sha256

NEAR_DUP_BITS = 3  # same question + same answer + aHash (256-bit) distance <= this -> near-duplicate


def make_task(family: str, difficulty: str, qtype: str, seed: int, index: int = 0) -> tuple[Task, bytes, object]:
    fam = REGISTRY[family]
    rng = np.random.default_rng(seed)
    scene = fam.make_scene(rng, difficulty)
    q = next((q for q in scene.questions if q.qtype == qtype), None)
    if q is None:
        raise Rejected(f"ambiguous:{qtype}")
    checks = fam.oracle(scene, q)
    img_bytes = png_bytes(scene.image)
    tid = f"{family}-{difficulty}-{index:04d}"
    task = Task(
        task_id=tid, family=family, qtype=qtype, difficulty=difficulty, seed=seed, question=q.text, answer=q.answer,
        image=f"images/{family}/{tid}.png", knobs=scene.knobs, scene=_jsonable(scene.params), validation=checks,
        image_sha256=sha256(img_bytes), ahash=average_hash(scene.image),
    )
    return task, img_bytes, (scene, q)


def _jsonable(o):
    return json.loads(json.dumps(o, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x)))


def build(out: str, n: int, seed: int = 0, fams: list[str] | None = None, diffs=DIFFICULTIES, max_attempts: int = 60,
          log=print) -> dict:
    fams = fams or list(REGISTRY)
    os.makedirs(out, exist_ok=True)
    tasks, rejections, attempts = [], defaultdict(Counter), Counter()
    seen_q = set()
    hashes = defaultdict(list)
    for fam_name in fams:
        fam = REGISTRY[fam_name]
        os.makedirs(os.path.join(out, "images", fam_name), exist_ok=True)
        for diff in diffs:
            for i in range(n):
                qtype = fam.qtypes[i % len(fam.qtypes)]
                for a in range(max_attempts):
                    s = derive_seed(seed, fam_name, diff, i, a)
                    attempts[fam_name] += 1
                    try:
                        task, img, _ = make_task(fam_name, diff, qtype, s, index=i)
                    except Rejected as e:
                        rejections[fam_name][str(e).split(" ")[0]] += 1
                        continue
                    key = (task.question, json.dumps(task.answer.value), task.image_sha256)
                    hk = (fam_name, task.question, json.dumps(task.answer.value))
                    near = any(hamming(task.ahash, h) <= NEAR_DUP_BITS for h in hashes[hk])
                    if key in seen_q or near:
                        rejections[fam_name]["duplicate"] += 1
                        continue
                    seen_q.add(key)
                    hashes[hk].append(task.ahash)
                    task.task_id = f"{fam_name}-{diff}-{i:04d}"
                    task.image = f"images/{fam_name}/{task.task_id}.png"
                    with open(os.path.join(out, task.image), "wb") as f:
                        f.write(img)
                    tasks.append(task)
                    break
                else:
                    log(f"  ! gave up on {fam_name}/{diff}/{i} ({qtype})")
        log(f"  {fam_name}: {sum(t.family == fam_name for t in tasks)} tasks, {attempts[fam_name]} attempts, "
            f"rejected {dict(rejections[fam_name])}")
    with open(os.path.join(out, "tasks.jsonl"), "w") as f:
        for t in tasks:
            f.write(json.dumps(t.to_dict()) + "\n")
    stats = diversity_stats(tasks)
    stats["generation"] = {
        "seed": seed, "n_per_family_difficulty": n, "attempts": dict(attempts),
        "rejections": {k: dict(v) for k, v in rejections.items()},
        "acceptance_rate": {f: round(sum(t.family == f for t in tasks) / max(1, attempts[f]), 3) for f in fams},
    }
    with open(os.path.join(out, "dataset_stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    return stats


def diversity_stats(tasks: list[Task]) -> dict:
    by_fam = defaultdict(list)
    for t in tasks:
        by_fam[t.family].append(t)
    out = {"n_tasks": len(tasks), "families": {}}
    for f, ts in by_fam.items():
        hs = [t.ahash for t in ts]
        d = [hamming(hs[i], hs[j]) for i in range(len(hs)) for j in range(i + 1, len(hs))]
        ans = Counter()
        pos = Counter()
        for t in ts:
            if t.answer.type == "choice":
                ans[str(t.answer.value)] += 1
                if t.answer.choices:
                    pos[t.answer.choices.index(t.answer.value)] += 1
            else:
                ans["numeric"] += 1
        out["families"][f] = {
            "n": len(ts), "qtypes": dict(Counter(t.qtype for t in ts)), "difficulties": dict(Counter(t.difficulty for t in ts)),
            "unique_images": len({t.image_sha256 for t in ts}), "unique_questions": len({t.question for t in ts}),
            "mean_pairwise_ahash_dist": round(float(np.mean(d)), 1) if d else None,
            "min_pairwise_ahash_dist": int(min(d)) if d else None,
            "distinct_answers": len({json.dumps(t.answer.value) for t in ts}),
            "choice_answer_position_hist": {str(k): v for k, v in sorted(pos.items())},
        }
    return out


def mutate(spec: AnswerSpec, rng) -> AnswerSpec:
    m = copy.deepcopy(spec)
    if spec.type == "choice":
        m.value = str(rng.choice([c for c in spec.choices if c != spec.value]))
    elif spec.type == "time":
        h, mi = map(int, spec.value.split(":"))
        mi = (mi + 15) % 60
        m.value = f"{h}:{mi:02d}"
    else:
        m.value = spec.value + max(3 * spec.tolerance, 2) * (1 if rng.random() < 0.5 else -1)
        if spec.type == "int":
            m.value = int(round(m.value))
    return m


def validate(root: str, tasks: list[Task], log=print) -> dict:
    """1) reproducibility: regenerate from seed -> identical PNG bytes + answer.
    2) oracle re-run passes.
    3) mutation test: corrupt the stored answer and confirm the oracle *rejects* it (shows the oracle checks the
       answer against the rendered pixels / source data rather than rubber-stamping)."""
    res = {"n": len(tasks), "reproducible": 0, "file_hash_ok": 0, "oracle_pass": 0, "mutation_caught": 0, "failures": []}
    per = defaultdict(lambda: Counter())
    rng = np.random.default_rng(123)
    for t in tasks:
        try:
            t2, img, (scene, q) = make_task(t.family, t.difficulty, t.qtype, t.seed)
        except Rejected as e:
            res["failures"].append({"task": t.task_id, "error": str(e)})
            continue
        res["oracle_pass"] += 1
        same = (t2.image_sha256 == t.image_sha256 and t2.answer == t.answer and t2.question == t.question)
        res["reproducible"] += same
        p = os.path.join(root, t.image)
        if os.path.exists(p):
            with open(p, "rb") as f:
                res["file_hash_ok"] += sha256(f.read()) == t.image_sha256
        q.answer = mutate(q.answer, rng)
        try:
            REGISTRY[t.family].oracle(scene, q)
            caught = False
        except Rejected:
            caught = True
        res["mutation_caught"] += caught
        k = f"{t.family}/{t.qtype}"
        per[k]["n"] += 1
        per[k]["caught"] += caught
    res["mutation_by_qtype"] = {k: f"{v['caught']}/{v['n']}" for k, v in sorted(per.items())}
    return res
