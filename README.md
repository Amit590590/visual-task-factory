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

Model: **`gemini-3.5-flash-lite`** via the official `google-genai` SDK, temperature 0, one call per task,
308 tasks total (252 standard + 56 stress), 0 API errors. Random-guess baseline on the same tasks for reference.

| family | easy | medium | hard | **extreme** (stress tier) | random baseline (std / stress) |
|---|---|---|---|---|---|
| bar | 100% (12/12) | 100% (12/12) | 100% (12/12) | 88% (7/8) | 14% / 0% |
| line | 100% (12/12) | 100% (12/12) | 100% (12/12) | 75% (6/8) | 14% / 12% |
| pie | 100% (12/12) | 100% (12/12) | 83% (10/12) | 88% (7/8) | 19% / 12% |
| count | 100% (12/12) | 100% (12/12) | 92% (11/12) | **50% (4/8)** | 8% / 12% |
| spatial | 100% (12/12) | 100% (12/12) | 100% (12/12) | 100% (8/8) | 25% / 38% |
| table | 100% (12/12) | 100% (12/12) | 100% (12/12) | 100% (8/8) | 11% / 12% |
| clock | 83% (10/12) | **67% (8/12)** | 83% (10/12) | 75% (6/8) | 0% / 0% |
| **all** | 98% (82/84) | 95% (80/84) | 94% (79/84) | 82% (46/56) | 13% / 12% |

Standard set: **96% (241/252)**, 95% CI 92-98%. Stress tier: **82% (46/56)**, 95% CI 70-90%.

What the run reveals:

* **Analog clocks are the weak spot at every tier** (78% overall, even 83% with all 12 numerals): errors are off by a
  few minutes (`near_miss`, e.g. 9:55 read as 9:54) or the hour is wrong when the hour hand sits just before/after a
  numeral (`wrong_hour`, e.g. 12:28 read as 1:26).
* **Dense counting collapses**: 30-42 small objects with 6 colours, clutter lines and noise → 50%, mostly
  off-by-one/near misses, and total counts are the worst (0/2 on stress, 8/9 on hard).
* **Pie charts break when only a legend + single-hue shades identify slices** (hard and extreme `largest`/`smallest`
  errors): the model must match near-identical blues between legend and wedge.
* **Near-ties in long charts**: with 18-24 same-colour bars and a 1-unit gap the model picks the wrong minimum; with 4
  overlapping series and 20+ points it misses the peak year by one and miscounts rises by one.
* **Robust**: table OCR (up to 16x7 cells, 5-digit numbers, 9 px font, ±10° rotation, blur, noise) and spatial relations
  (down to 8 px margins, light/dark colour shades) stayed at 100% - so those families need still harder knobs (or a
  harder model target) to discriminate.


Full reports (charts, per-question-type accuracy, accuracy-vs-knob breakdowns, example failures with images):
[`runs/gemini-3.5-flash-lite/report.md`](runs/gemini-3.5-flash-lite/report.md) (standard) and
[`runs/gemini-3.5-flash-lite-stress/report.md`](runs/gemini-3.5-flash-lite-stress/report.md) (stress tier).
Each run folder also has `report.html`, machine-readable `summary.json` and every raw model reply in `results.jsonl`.

![accuracy heatmap](runs/gemini-3.5-flash-lite/charts/heatmap_family_difficulty.png)

## Task families and difficulty knobs

7 families, 25 question types, 3 standard difficulty presets plus an optional `extreme` stress tier
(`--difficulties extreme`: e.g. 18-24 bars with 0.8-1.5% gaps, 4 line series x 20-24 points, 9-10 pie slices 1-2 pp
apart, 30-42 objects with 6 colours, 8 px spatial margins, 16x7 tables with 5-digit 9 px text rotated ±10°, clocks with
no numerals and only 12/3/6/9 marks). Each preset moves several *independent* knobs, and every task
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

Evidence committed in this repo (`data/*/validation.json`, `data/*/dataset_stats.json`, `runs/oracle/`):

| check | standard set (252) | stress set (56) | sample set (42) |
|---|---|---|---|
| regenerated from seed: byte-identical PNG + same Q/A | 252/252 | 56/56 | 42/42 |
| oracle re-check passes | 252/252 | 56/56 | 42/42 |
| corrupted answer rejected by oracle (mutation test) | 252/252 | 56/56 | 42/42 |
| oracle adapter end-to-end (truth in chatty markdown) | 252/252 = 100% | - | - |

Samples the filters threw away while building the standard set (they were re-drawn with the next seed):
bar 13 (no room for the required gaps), line 12 (4 flat trends, 5 near-tie peaks, 2 occluded vertices, 1 hidden
value), spatial 9 (no decisive left/extreme/nearest answer), pie 2 (near-duplicates), clock 1 (overlapping hands),
table 1 (threshold tie). In the stress tier the count oracle rejected 7 of 15 renders whose noisy, crowded objects no
longer segmented into exactly the generated objects, and 2 clocks with overlapping hands.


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

The committed evaluation sets are `data/eval` (seed 2026, n = 12 → 252 tasks) and `data/stress` (seed 99, n = 8,
extreme tier → 56 tasks). Their images are git-ignored because they regenerate byte-for-byte with the pinned versions
in `requirements.txt`:

```bash
python -m vtf generate --out data/eval --n 12 --seed 2026
python -m vtf generate --out data/stress --n 8 --seed 99 --difficulties extreme
python -m vtf validate --data data/eval      # checks every sha256 recorded in tasks.jsonl
```

`data/sample` (seed 7, 42 tasks) is committed with its images; failure examples are copied into each run's `failures/`.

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

* The real runs used `gemini-3.5-flash-lite`. `gemini-3.5-flash` is wired as the default primary, but the API key's
  free tier allows it only 20 requests/day, which were used up on the build day, so a full flash run was not possible.
  Re-run with `--primary gemini-3.5-flash --fallback gemini-3.5-flash` once quota allows; any run directory can be passed as
  `--baseline` to compare models side by side.
* Per-cell sample sizes are small (8-12 tasks per family x tier), so single-cell differences are within noise; the CIs
  in the reports say so. Generation is free, so a bigger run is just `--n`.
* Each family has three presets; finer-grained sweeps (e.g. bar gap from 1% to 30% in 10 steps) are a small change to
  the presets and would give smooth accuracy-vs-knob curves.
* More families that fit the same oracle pattern: gauges, scatter plots (correlation sign), maps/grids, rotated text.

MIT licence.
