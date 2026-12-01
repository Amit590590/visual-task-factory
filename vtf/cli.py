"""Command line: generate | validate | evaluate | report | families."""
from __future__ import annotations

import argparse
import json
import os
import sys

from .core import ALL_DIFFICULTIES, DIFFICULTIES, REGISTRY, load_tasks


def main(argv=None):
    from . import families  # noqa: F401

    ap = argparse.ArgumentParser(prog="vtf", description="Visual Task Factory")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="generate a seeded, self-validated dataset")
    g.add_argument("--out", required=True)
    g.add_argument("--n", type=int, default=10, help="tasks per family per difficulty")
    g.add_argument("--seed", type=int, default=0)
    g.add_argument("--families", nargs="*", default=None, choices=sorted(REGISTRY))
    g.add_argument("--difficulties", nargs="*", default=list(DIFFICULTIES), choices=list(ALL_DIFFICULTIES))

    v = sub.add_parser("validate", help="re-generate from seeds, re-run oracle, mutation-test answers")
    v.add_argument("--data", required=True)
    v.add_argument("--out", default=None, help="write validation.json here (default: <data>/validation.json)")

    e = sub.add_parser("evaluate", help="run a model over a dataset (resumable)")
    e.add_argument("--data", required=True)
    e.add_argument("--run", required=True, help="run directory for results.jsonl")
    e.add_argument("--model", default="gemini", help="adapter: gemini | oracle | random")
    e.add_argument("--primary", default="gemini-3.5-flash")
    e.add_argument("--fallback", default="gemini-3.5-flash-lite")
    e.add_argument("--workers", type=int, default=6)
    e.add_argument("--limit", type=int, default=None)
    e.add_argument("--max-seconds", type=float, default=None)

    r = sub.add_parser("report", help="build JSON + Markdown + HTML report for a run")
    r.add_argument("--data", required=True)
    r.add_argument("--run", required=True)
    r.add_argument("--baseline", default=None, help="optional run dir of a baseline (e.g. random) to compare against")

    sub.add_parser("families", help="list task families, question types and difficulty knobs")

    a = ap.parse_args(argv)
    if a.cmd == "generate":
        from .dataset import build

        stats = build(a.out, a.n, a.seed, a.families, tuple(a.difficulties))
        print(json.dumps(stats["generation"]["acceptance_rate"], indent=1))
    elif a.cmd == "validate":
        from .dataset import validate

        res = validate(a.data, load_tasks(a.data))
        path = a.out or os.path.join(a.data, "validation.json")
        with open(path, "w") as f:
            json.dump(res, f, indent=2)
        print(json.dumps({k: res[k] for k in res if k != "failures"}, indent=1))
        ok = res["reproducible"] == res["n"] == res["oracle_pass"] and res["mutation_caught"] == res["n"]
        sys.exit(0 if ok else 1)
    elif a.cmd == "evaluate":
        from .adapters import get_adapter
        from .harness import evaluate

        kw = dict(model=a.primary, fallback=a.fallback) if a.model == "gemini" else {}
        adapter = get_adapter(a.model, **kw)
        evaluate(a.data, load_tasks(a.data), adapter, a.run, workers=a.workers, max_seconds=a.max_seconds, limit=a.limit)
    elif a.cmd == "report":
        from .report import build_report

        s = build_report(a.data, a.run, a.baseline)
        print(json.dumps(s["overall"], indent=1))
    elif a.cmd == "families":
        for f in REGISTRY.values():
            print(f"{f.name}: {f.description}\n  questions: {', '.join(f.qtypes)}")
            for k, d in f.knobs_doc.items():
                print(f"  - {k}: {d}  (easy / medium / hard)")


if __name__ == "__main__":
    main()
