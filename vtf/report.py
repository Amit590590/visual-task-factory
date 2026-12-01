"""Turn results.jsonl into summary.json + report.md + report.html with charts and example failures."""
from __future__ import annotations

import html
import json
import math
import os
import shutil
from collections import Counter, defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .core import ALL_DIFFICULTIES  # noqa: E402

DIFFICULTIES = ALL_DIFFICULTIES


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def _acc(rs):
    k, n = sum(r["correct"] for r in rs), len(rs)
    lo, hi = wilson(k, n)
    return {"n": n, "correct": k, "acc": round(k / n, 4) if n else None, "ci95": [round(lo, 3), round(hi, 3)]}


def load(run):
    with open(os.path.join(run, "results.jsonl")) as f:
        return [json.loads(line) for line in f if line.strip()]


def _knob_slices(rs):
    """Accuracy as a function of each difficulty knob (numeric knobs binned into <=4 bins)."""
    out = {}
    knobs = sorted({k for r in rs for k in r["knobs"]})
    for k in knobs:
        vals = [r["knobs"].get(k) for r in rs if k in r["knobs"]]
        uniq = sorted({json.dumps(v) for v in vals})
        if len(uniq) < 2:
            continue
        groups = defaultdict(list)
        numeric = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals)
        if numeric and len(uniq) > 4:
            qs = np.quantile(vals, [0, 1 / 3, 2 / 3, 1])
            for r in rs:
                v = r["knobs"][k]
                b = 0 if v <= qs[1] else (1 if v <= qs[2] else 2)
                groups[(b, f"{qs[b]:g}-{qs[b + 1]:g}")].append(r)
            out[k] = {lab: _acc(g) for (_, lab), g in sorted(groups.items())}
        else:
            for r in rs:
                groups[json.dumps(r["knobs"][k])].append(r)
            out[k] = {lab: _acc(g) for lab, g in sorted(groups.items(), key=lambda kv: kv[0])}
    return out


def summarise(rs):
    global DIFFICULTIES
    DIFFICULTIES = tuple(d for d in ALL_DIFFICULTIES if any(r["difficulty"] == d for r in rs))
    fams = sorted({r["family"] for r in rs})
    s = {"overall": _acc(rs), "by_family": {}, "by_difficulty": {}, "by_family_difficulty": {}, "by_qtype": {},
         "failure_modes": {}, "knob_effects": {}, "models_used": dict(Counter(r["model"] for r in rs)),
         "api_errors": sum(r["failure_mode"] == "api_error" for r in rs)}
    for d in DIFFICULTIES:
        s["by_difficulty"][d] = _acc([r for r in rs if r["difficulty"] == d])
    for f in fams:
        fr = [r for r in rs if r["family"] == f]
        s["by_family"][f] = _acc(fr)
        s["by_family_difficulty"][f] = {d: _acc([r for r in fr if r["difficulty"] == d]) for d in DIFFICULTIES}
        s["by_qtype"][f] = {q: _acc([r for r in fr if r["qtype"] == q]) for q in sorted({r["qtype"] for r in fr})}
        s["failure_modes"][f] = dict(Counter(r["failure_mode"] for r in fr if not r["correct"]))
        s["knob_effects"][f] = _knob_slices(fr)
    lat = [r["latency_s"] for r in rs if r.get("latency_s")]
    s["latency_s"] = {"median": round(float(np.median(lat)), 1), "p90": round(float(np.percentile(lat, 90)), 1)} if lat else {}
    return s


def _charts(s, base, outdir, title):
    paths = {}
    fams = list(s["by_family"])
    # 1. accuracy by family vs baseline
    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=110)
    x = np.arange(len(fams))
    acc = [s["by_family"][f]["acc"] * 100 for f in fams]
    err = np.array([[a - s["by_family"][f]["ci95"][0] * 100, s["by_family"][f]["ci95"][1] * 100 - a] for f, a in zip(fams, acc)]).T
    ax.bar(x - 0.2 if base else x, acc, 0.4 if base else 0.6, yerr=err, capsize=3, color="#3b6fb6", label=title)
    if base:
        ax.bar(x + 0.2, [base["by_family"].get(f, {}).get("acc", 0) * 100 for f in fams], 0.4, color="#bbbbbb", label="random baseline")
    ax.set_xticks(x)
    ax.set_xticklabels(fams)
    ax.set_ylim(0, 105)
    ax.set_ylabel("accuracy %")
    ax.set_title("Accuracy by task family (95% Wilson CI)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    paths["by_family"] = "charts/accuracy_by_family.png"
    fig.savefig(os.path.join(outdir, paths["by_family"]))
    plt.close(fig)
    # 2. heatmap family x difficulty
    M = np.array([[s["by_family_difficulty"][f][d]["acc"] * 100 if s["by_family_difficulty"][f][d]["n"] else np.nan
                   for d in DIFFICULTIES] for f in fams])
    fig, ax = plt.subplots(figsize=(5, 0.5 * len(fams) + 1.2), dpi=110)
    im = ax.imshow(M, cmap="RdYlGn", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(DIFFICULTIES)))
    ax.set_xticklabels(DIFFICULTIES)
    ax.set_yticks(range(len(fams)))
    ax.set_yticklabels(fams)
    for i in range(len(fams)):
        for j in range(len(DIFFICULTIES)):
            if not np.isnan(M[i, j]):
                ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=9)
    ax.set_title("Accuracy % by family x difficulty")
    fig.colorbar(im, ax=ax, fraction=0.04)
    fig.tight_layout()
    paths["heatmap"] = "charts/heatmap_family_difficulty.png"
    fig.savefig(os.path.join(outdir, paths["heatmap"]))
    plt.close(fig)
    # 3. failure modes
    modes = sorted({m for f in fams for m in s["failure_modes"][f]})
    fig, ax = plt.subplots(figsize=(8, 3.6), dpi=110)
    bottom = np.zeros(len(fams))
    cmap = plt.get_cmap("tab10")
    for k, m in enumerate(modes):
        v = np.array([s["failure_modes"][f].get(m, 0) for f in fams], dtype=float)
        ax.bar(fams, v, bottom=bottom, label=m, color=cmap(k % 10))
        bottom += v
    ax.set_ylabel("# wrong answers")
    ax.set_title("Failure modes by family")
    if modes:
        ax.legend(fontsize=7, ncol=3)
    fig.tight_layout()
    paths["failures"] = "charts/failure_modes.png"
    fig.savefig(os.path.join(outdir, paths["failures"]))
    plt.close(fig)
    # 4. per-qtype accuracy
    items = [(f"{f}/{q}", v["acc"] * 100, v["n"]) for f in fams for q, v in s["by_qtype"][f].items()]
    fig, ax = plt.subplots(figsize=(8, 0.28 * len(items) + 1), dpi=110)
    ax.barh([i[0] for i in items][::-1], [i[1] for i in items][::-1], color="#5a9e6f")
    ax.set_xlim(0, 100)
    ax.set_xlabel("accuracy %")
    ax.set_title("Accuracy by question type")
    fig.tight_layout()
    paths["qtype"] = "charts/accuracy_by_qtype.png"
    fig.savefig(os.path.join(outdir, paths["qtype"]))
    plt.close(fig)
    return paths


def rescore(rs, data_dir):
    """Re-verify every stored raw reply with the current verifier (scores never depend on when a run happened)."""
    from .core import load_tasks
    from .verifier import verify

    tasks = {t.task_id: t for t in load_tasks(data_dir)}
    for r in rs:
        if r.get("error"):
            r["correct"], r["failure_mode"] = False, "api_error"
            continue
        v = verify(tasks[r["task_id"]].answer, r["raw"])
        if isinstance(v.parsed, float) and v.parsed.is_integer():
            v.parsed = int(v.parsed)
        r["correct"], r["failure_mode"], r["parsed"], r["abs_error"] = v.correct, v.failure_mode, v.parsed, v.error
    return rs


def build_report(data_dir, run, baseline_run=None, n_fail_examples=2):
    rs = rescore(load(run), data_dir)
    base = summarise(rescore(load(baseline_run), data_dir)) if baseline_run else None
    s = summarise(rs)  # last call fixes the difficulty columns to this run's
    s["baseline"] = {"run": baseline_run, "overall": base["overall"], "by_family": base["by_family"]} if base else None
    for name in ("dataset_stats.json", "validation.json"):
        p = os.path.join(data_dir, name)
        if os.path.exists(p):
            with open(p) as f:
                s[name.replace(".json", "")] = json.load(f)
    os.makedirs(os.path.join(run, "charts"), exist_ok=True)
    os.makedirs(os.path.join(run, "failures"), exist_ok=True)
    title = ", ".join(sorted(s["models_used"]))
    charts = _charts(s, base, run, title)
    # example failures: hardest-first variety, n per family, copy images next to the report
    ex = []
    for f in s["by_family"]:
        wrong = [r for r in rs if r["family"] == f and not r["correct"] and r["failure_mode"] != "api_error"]
        wrong.sort(key=lambda r: -DIFFICULTIES.index(r["difficulty"]))
        picked, seen = [], set()
        for r in wrong:  # prefer distinct question types, hardest tier first
            if r["qtype"] not in seen and len(picked) < n_fail_examples:
                picked.append(r)
                seen.add(r["qtype"])
        for r in wrong:  # then fill up, hardest first
            if len(picked) < n_fail_examples and r not in picked:
                picked.append(r)
        for r in picked:
            dst = os.path.join("failures", os.path.basename(r["image"]))
            src = os.path.join(data_dir, r["image"])
            if os.path.exists(src):
                shutil.copy(src, os.path.join(run, dst))
            ex.append({**{k: r[k] for k in ("task_id", "family", "difficulty", "qtype", "question", "truth", "parsed",
                                            "failure_mode", "model", "knobs")}, "image": dst,
                       "reasoning_tail": (r["raw"] or "")[-300:]})
    s["example_failures"] = ex
    with open(os.path.join(run, "summary.json"), "w") as f:
        json.dump(s, f, indent=2)
    md = _markdown(s, charts)
    with open(os.path.join(run, "report.md"), "w") as f:
        f.write(md)
    with open(os.path.join(run, "report.html"), "w") as f:
        f.write(_html(s, charts))
    return s


def _pct(a):
    return "-" if a is None or a.get("acc") is None else f"{a['acc'] * 100:.0f}% ({a['correct']}/{a['n']})"


def _markdown(s, charts):
    L = ["# Evaluation report", ""]
    L.append(f"Models answering: {', '.join(f'`{k}` x{v}' for k, v in s['models_used'].items())}; "
             f"API errors: {s['api_errors']}; median latency {s.get('latency_s', {}).get('median', '-')} s.")
    L.append("")
    L.append(f"**Overall accuracy: {_pct(s['overall'])}**, 95% CI {s['overall']['ci95']}" +
             (f"; random baseline {_pct(s['baseline']['overall'])}" if s.get("baseline") else ""))
    L += ["", f"![by family]({charts['by_family']})", "", "## Accuracy by family and difficulty", "",
          "| family | " + " | ".join(DIFFICULTIES) + " | all |" + (" random |" if s.get("baseline") else ""),
          "|---|" + "---|" * (len(DIFFICULTIES) + 1) + ("---|" if s.get("baseline") else "")]
    for f in s["by_family"]:
        row = f"| {f} | " + " | ".join(_pct(s["by_family_difficulty"][f][d]) for d in DIFFICULTIES) + f" | **{_pct(s['by_family'][f])}** |"
        if s.get("baseline"):
            row += f" {_pct(s['baseline']['by_family'].get(f))} |"
        L.append(row)
    L.append("| **all** | " + " | ".join(_pct(s["by_difficulty"][d]) for d in DIFFICULTIES) + f" | **{_pct(s['overall'])}** |" +
             (f" {_pct(s['baseline']['overall'])} |" if s.get("baseline") else ""))
    L += ["", f"![heatmap]({charts['heatmap']})", "", "## Accuracy by question type", "", f"![qtype]({charts['qtype']})", ""]
    for f, qs in s["by_qtype"].items():
        L.append(f"- **{f}**: " + ", ".join(f"{q} {_pct(v)}" for q, v in qs.items()))
    L += ["", "## Failure modes", "", f"![failures]({charts['failures']})", ""]
    for f, m in s["failure_modes"].items():
        L.append(f"- **{f}**: " + (", ".join(f"{k} x{v}" for k, v in sorted(m.items(), key=lambda kv: -kv[1])) or "none"))
    L += ["", "## What drives errors: accuracy vs individual difficulty knobs", ""]
    for f, ks in s["knob_effects"].items():
        rows = [f"{k}: " + ", ".join(f"{lab}={v['acc'] * 100:.0f}%/{v['n']}" for lab, v in d.items()) for k, d in ks.items()]
        if rows:
            L.append(f"- **{f}**")
            L += [f"  - {r}" for r in rows]
    L += ["", "## Example failures", ""]
    for e in s["example_failures"]:
        L += [f"### {e['task_id']} ({e['qtype']}, {e['failure_mode']})", "",
              f"![{e['task_id']}]({e['image']})", "",
              f"- Q: {e['question']}", f"- Ground truth: `{e['truth']}` | model ({e['model']}): `{e['parsed']}`",
              f"- Knobs: `{json.dumps(e['knobs'])}`", ""]
    if s.get("validation"):
        v = s["validation"]
        L += ["## Dataset self-validation", "",
              f"- Reproducible from seed (byte-identical PNG + same answer): {v['reproducible']}/{v['n']}",
              f"- Oracle re-check passed: {v['oracle_pass']}/{v['n']}",
              f"- Mutated (wrong) answers caught by the oracle: {v['mutation_caught']}/{v['n']}", ""]
    return "\n".join(L) + "\n"


def _html(s, charts):
    esc = html.escape
    md = _markdown(s, charts)
    body = []
    for line in md.splitlines():
        if line.startswith("!["):
            src = line[line.index("(") + 1: -1]
            body.append(f'<img src="{esc(src)}" style="max-width:640px;border:1px solid #ddd;margin:6px 0">')
        elif line.startswith("### "):
            body.append(f"<h3>{esc(line[4:])}</h3>")
        elif line.startswith("## "):
            body.append(f"<h2>{esc(line[3:])}</h2>")
        elif line.startswith("# "):
            body.append(f"<h1>{esc(line[2:])}</h1>")
        elif line.startswith("|"):
            if set(line) <= set("|-"):
                continue
            cells = [c.strip().replace("**", "") for c in line.strip("|").split("|")]
            body.append("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in cells) + "</tr>")
        elif line.strip():
            body.append(f"<p>{esc(line.replace('**', '').replace('`', ''))}</p>")
    out, in_tbl = [], False
    for b in body:
        if b.startswith("<tr>") and not in_tbl:
            out.append("<table>")
            in_tbl = True
        if not b.startswith("<tr>") and in_tbl:
            out.append("</table>")
            in_tbl = False
        out.append(b)
    if in_tbl:
        out.append("</table>")
    css = ("body{font-family:system-ui,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;color:#222}"
           "table{border-collapse:collapse}td{border:1px solid #ccc;padding:4px 8px;font-size:14px}p{margin:4px 0}")
    return f"<!doctype html><meta charset=utf-8><title>Visual Task Factory report</title><style>{css}</style>" + "\n".join(out)
