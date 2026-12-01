# Visual Task Factory

**Innodata AI Hackathon (Hack2Skill) - Challenge 02 "Visual Task Factory".**
A Python system that *generates* synthetic visual tasks (charts, counting scenes, spatial layouts, tables,
clocks), *proves* each task's answer from the pixels it actually rendered, and *measures* where a multimodal model
succeeds or breaks, knob by knob.

```
seed ──► generator ──► rendered PNG + ground truth (from generating params)
                            │
                            ▼
                    oracle self-validation  ── re-measures the PIXELS (bar heights, wedge areas, hand angles,
                            │                    connected components, template-matched table cells) and
                            │                    rejects ambiguous samples (near-ties < 2 px, overlapping hands,
                            │                    occluded line vertices, indistinguishable colours, ...)
                            ▼
                   dedup + diversity check  ──► tasks.jsonl (+ images)
                            │
                            ▼
              model adapter (Gemini / oracle / random / yours)
                            │
                            ▼
              robust verifier (typed answers + tolerances)  ──► results.jsonl ──► report (JSON / MD / HTML)
```

![sample tasks: one per family per difficulty](docs/samples_grid.png)

## Headline result (real Gemini run)

<!--HEADLINE-->

Full report: [`runs/gemini-3.5-flash-lite/report.md`](runs/gemini-3.5-flash-lite/report.md)
(also `report.html`, machine-readable `summary.json`, raw replies in `results.jsonl`).

## Task families and difficulty knobs

7 families, 25 question types, 3 difficulty presets. Each preset moves several *independent* knobs, and every task
records the exact knob values it was built with, so the report can show accuracy as a function of each knob.

| family | questions (answer type) | knobs (easy / medium / hard) |
|---|---|---|
| **bar** | argmax, argmin, compare (choice); value_read (float, ±4% of axis); count_above (int) | bars 3-5 / 6-8 / 10-14; top-2 & bottom-2 gap 15-30% / 5-10% / 1.5-4% of max; label rotation 0 / 0-30 / 60-90°; gridlines on/on/off; same colour never / 50% / always; horizontal 0 / 30 / 50% |
| **line** | argmax year (choice); value_read (float ±4); trend (choice); count_rises (int) | points 5-7 / 8-11 / 13-16; series 1 / 2 / 3 (legend); min step 8 / 5 / 3 units; markers on/on/off; grid on/on/off; peak gap 10 / 5 / 3 |
| **pie** | largest, smallest, compare (choice); percent_read (float ±3 pp) | slices 3-4 / 5-6 / 7-8; gap 10-18 / 4-7 / 2-3 pp; labels names+% / names / legend only; colours distinct / distinct / single-hue shades |
| **count** | count colour+shape, shape, colour, total (int) | objects 3-6 / 8-13 / 16-26; colours 2 / 3 / 5; radius 26-34 / 16-30 / 10-26 px; grey clutter lines 0 / 4 / 12; pixel noise σ 0 / 6 / 12 |
| **spatial** | left_of, above (yes/no); extreme (leftmost/topmost/... colour); nearest (colour) | objects 3 / 5 / 7; minimum decisive margin 90 / 45 / 18 px; similar shades (light/dark blue/green) on hard; noise σ 0 / 4 / 8 |
| **table** | lookup (int, exact); argmax_col (choice); count_gt (int) | rows 3-4 / 5-7 / 9-12; cols 2-3 / 4 / 5-6; font 20 / 15 / 11 px; digits 2 / 3 / 4; rotation 0 / ±2.5 / ±6°; blur 0/0/0.7; noise σ 0/4/8 |
| **clock** | read_time (time, ±0 / 1 / 2 min, 12-h circular) | numerals all / 12-3-6-9 / none; minute ticks yes/yes/no; red second-hand distractor no/no/yes; minute step 5 / 1 / 1; hour:minute hand-length ratio 0.61 / 0.65 / 0.79 (hard: hands look alike) |

`python -m vtf families` prints the same list from the code.

## Why the answers can be trusted (Accuracy & Validation)

1. **Ground truth never comes from a model.** It is computed from the generating parameters (the bar values,
   the percentages, the object list, the clock time, the table matrix).
2. **Pixel oracle per family** re-derives the answer from the *rendered image* and must agree with the stored answer:
   - bar: scans each bar's column/row for its colour, converts pixel height back to a value (max error ≤ 1.5 units),
     re-computes argmax/argmin/compare/threshold counts from pixels; requires ≥ 2 px decisive gap.
   - line: every vertex of the queried series must be visible in its colour (rejects occlusion by other series),
     pixel rows re-derive peak, trend and rises; value reads are re-measured through a fitted axis map.
   - pie: wedge angles must equal the data; per-colour pixel area must match each share within 2.5 pp; colours must be
     separable (min RGB distance ≥ 18) or the sample is rejected.
   - count: colour segmentation + connected components must find exactly the generated objects; each component's
     shape is classified (fill ratio / convex-hull solidity) and must match; the count is recomputed from pixels.
   - spatial: each object is located by colour mask; relations (left/above/extreme/nearest) are recomputed from pixel
     centroids with a decisive margin.
   - table: every numeric cell is template-matched (ink IoU ≥ 0.97) against its claimed value; text must fit its cell.
   - clock: hand angles are recovered by ray-casting from the hub; the time read from pixels must match; samples whose
     hands are within 12° (ambiguous) are rejected.
3. **Ambiguity rejection.** Generators drop questions without a decisive answer (ties, flat trends, near-equal
   neighbours); the oracle drops renders whose visual evidence is weaker than the question requires.
4. **Mutation test.** `vtf validate` corrupts every stored answer and checks that the oracle rejects it - proving the
   oracle actually checks the answer and is not a rubber stamp.
5. **Reproducibility.** Every task stores its seed; `vtf validate` regenerates each one and checks the PNG is
   byte-identical (sha256) and the question/answer are unchanged.
6. **End-to-end harness check.** An `oracle` adapter replies with the truth wrapped in chatty markdown (must score
   100%), and a `random` adapter gives the chance baseline.

<!--VALIDATION-->

## Meaningful variation

* Knobs change *what makes the task hard* (gap size, density, occlusion, OCR scale, missing visual cues, colour
  similarity, distractors), not just the random seed - tests assert that easy and hard differ in ≥ 2 knobs.
* Question types are cycled per family so each type is covered; answer positions within the option list are spread
  (see `dataset_stats.json -> choice_answer_position_hist`).
* Dedup: exact image hash + (same question, same answer, perceptual aHash distance ≤ 3) are rejected; per-family
  pairwise aHash distances are reported.

## Setup

```bash
git clone https://github.com/Amit590590/visual-task-factory && cd visual-task-factory
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # or: pip install -r requirements.txt
export GEMINI_API_KEY=...          # only needed for `evaluate --model gemini`
```

## Usage

```bash
# 1. generate a seeded, self-validated dataset (10 tasks / family / difficulty = 210 tasks)
python -m vtf generate --out data/my_set --n 10 --seed 42

# 2. validate: reproducibility + oracle re-check + mutation test (exit code 1 on any failure)
python -m vtf validate --data data/my_set

# 3. evaluate a model (resumable; re-run the same command to continue an interrupted run)
python -m vtf evaluate --data data/my_set --run runs/gemini --model gemini \
       --primary gemini-3.5-flash --fallback gemini-3.5-flash-lite --workers 4
python -m vtf evaluate --data data/my_set --run runs/random --model random   # chance baseline
python -m vtf evaluate --data data/my_set --run runs/oracle --model oracle   # harness sanity check (100%)

# 4. report: summary.json + report.md + report.html + charts + example failures
python -m vtf report --data data/my_set --run runs/gemini --baseline runs/random

# tests
pytest -q
```

The committed evaluation set is `data/eval` (seed 2026, n = 12 → 252 tasks). Its images are git-ignored because they are
regenerated byte-for-byte: `python -m vtf generate --out data/eval --n 12 --seed 2026` then `python -m vtf validate --data data/eval`
(checks every sha256 in `tasks.jsonl`). `data/sample` (seed 7, 42 tasks) is committed with images.

### Adding a model

```python
from vtf.adapters import ModelAdapter, ModelResponse, ADAPTERS

class MyModel(ModelAdapter):
    name = "my-model"
    def answer(self, image_png: bytes, prompt: str, task) -> ModelResponse:
        text = call_my_api(image_png, prompt)
        return ModelResponse(text=text, model=self.name, latency_s=0.0)

ADAPTERS["my-model"] = MyModel
```

The Gemini adapter uses the official `google-genai` SDK, streams responses (keeps long "thinking" calls alive),
falls back from the primary to the fallback model on 503/504/timeouts or an exhausted daily quota, and backs off on
per-minute 429s using the server's retry hint.

### Adding a task family

Write `make_scene(rng, difficulty) -> Scene` (image + params + knobs + candidate `Question`s with `AnswerSpec`s) and
`oracle(scene, question) -> dict` (raise `Rejected` when the pixels do not support the answer), then `register(Family(...))`.

## Verifier

Prompts ask for a final `ANSWER: <x>` line. The verifier takes the last `ANSWER:` (or the last line), strips markdown,
and parses by type: numbers (thousands separators, `%`, units, number words), choices (case/punctuation-insensitive,
yes/no synonyms, longest-match so "light blue" ≠ "blue"), times (12/24 h, `.`/`:` separators, circular 12-h
distance). Wrong answers are classified: `wrong_choice`, `off_by_one`, `near_miss` (within 2× tolerance),
`wrong_value`, `hands_swapped`, `wrong_hour` (clock), `out_of_choices`, `parse_error`, `api_error`.
Reports re-score stored raw replies with the current verifier, so scores never depend on when a run happened.

## Repository layout

```
vtf/core.py            data model (AnswerSpec, Task, Scene, Question), seeding, registry
vtf/render_util.py     matplotlib→exact pixel buffer, colour masks, connected components
vtf/families/          charts.py (bar, line, pie) · shapes.py (count, spatial) · clock_table.py (clock, table)
vtf/dataset.py         build (generate → oracle → dedup), diversity stats, validate (repro + mutation)
vtf/verifier.py        answer parsing + judging + failure-mode taxonomy
vtf/adapters/          ModelAdapter, GeminiAdapter, OracleAdapter, RandomAdapter
vtf/harness.py         concurrent, resumable evaluation
vtf/report.py          summary.json, report.md/html, charts, example failures
tests/                 pytest: generators, determinism, oracle mutation, verifier
data/sample/           42 sample tasks with images
data/eval/             252-task evaluation set (tasks.jsonl, stats, validation.json; images regenerate from seed)
runs/                  gemini-3.5-flash-lite (real run), random baseline, oracle sanity run
```

## Technical explanation (short)

Each family is a pure function of a seed: `numpy.default_rng(sha256(master_seed, family, difficulty, index,
attempt))` drives every choice, and rendering uses bundled DejaVu fonts and matplotlib's Agg rasteriser so output is
byte-identical across runs. Charts are rasterised in-process and the oracle reads the very same buffer, using
matplotlib's data→pixel transforms only to know *where* to look, never *what* is there. Samples that fail the oracle
are re-drawn with the next attempt seed; rejection counts per reason are logged in `dataset_stats.json`, which doubles
as evidence of what the filters catch. Evaluation is model-agnostic: a task is an image + a prompt + a typed
`AnswerSpec`; adapters only turn (image, prompt) into text, and the verifier alone decides correctness.

## Limitations / next steps

* The real run used `gemini-3.5-flash-lite`; `gemini-3.5-flash` is wired as the default primary but its free-tier
  daily quota (20 requests/day) was exhausted on the build day. Re-run with
  `--primary gemini-3.5-flash` to compare; the harness resumes and the report compares against any baseline run.
* Each family has three presets; finer-grained sweeps (e.g. bar gap from 1% to 30% in 10 steps) are a small change to
  the presets and would give smooth accuracy-vs-knob curves.
* More families that fit the same oracle pattern: gauges, scatter plots (correlation sign), maps/grids, rotated text.

MIT licence.
