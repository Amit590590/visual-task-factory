"""Visual Task Factory - live demo (Streamlit).

Generate a seeded synthetic visual task, see its pixel-verified ground truth, try answering it yourself,
and browse the real Gemini benchmark results."""
from __future__ import annotations

import json
import os
import random

import streamlit as st

from vtf import families  # noqa: F401  (registers families)
from vtf.core import ALL_DIFFICULTIES, REGISTRY, Rejected
from vtf.dataset import make_task
from vtf.verifier import verify

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(ROOT, "runs", "gemini-3.5-flash-lite")
STRESS = os.path.join(ROOT, "runs", "gemini-3.5-flash-lite-stress")

st.set_page_config(page_title="Visual Task Factory", page_icon="🏭", layout="wide")
st.title("🏭 Visual Task Factory")
st.caption("Innodata AI Hackathon - Challenge 02 · Team SaafHawa Labs · "
           "[GitHub](https://github.com/Amit590590/visual-task-factory)")
st.write("Generates synthetic visual tasks (charts, counting, spatial, tables, clocks), **proves each answer "
         "from the rendered pixels**, and measures where multimodal models break.")

tab_gen, tab_res, tab_about = st.tabs(["Generate a task", "Benchmark results", "How it works"])


@st.cache_data(show_spinner=False)
def build(family: str, difficulty: str, qtype: str, seed: int):
    for k in range(60):
        try:
            task, img, _ = make_task(family, difficulty, qtype, seed + k)
            return task.to_dict(), img
        except Rejected:
            continue
    return None, None


with tab_gen:
    c1, c2, c3, c4 = st.columns(4)
    fam = c1.selectbox("Family", list(REGISTRY.keys()))
    diff = c2.selectbox("Difficulty", list(ALL_DIFFICULTIES), index=1)
    qtype = c3.selectbox("Question type", list(REGISTRY[fam].qtypes))
    if "seed" not in st.session_state:
        st.session_state.seed = 42
    if c4.button("🎲 New random seed"):
        st.session_state.seed = random.randint(0, 10**6)
    seed = c4.number_input("Seed", min_value=0, max_value=10**9, key="seed")

    with st.spinner("Rendering and self-validating..."):
        task, img = build(fam, diff, qtype, int(seed))
    if task is None:
        st.warning("Every attempt was rejected by the oracle as ambiguous. Try another seed.")
    else:
        left, right = st.columns([3, 2])
        left.image(img, width="stretch")
        with right:
            st.subheader("Question")
            st.write(task["question"])
            from vtf.core import AnswerSpec
            spec = AnswerSpec(**task["answer"])
            st.caption(spec.format_instruction())
            guess = st.text_input("Your answer", key=f"g-{fam}-{diff}-{qtype}-{seed}")
            if guess:
                v = verify(spec, guess)
                (st.success if v.correct else st.error)(
                    f"{'Correct' if v.correct else 'Not quite'} · verdict: `{v.failure_mode}`")
            with st.expander("Ground truth and oracle checks"):
                st.write(f"**Answer:** `{spec.value}`" + (f" (tolerance ±{spec.tolerance})" if spec.tolerance else ""))
                st.write("**Oracle checks (re-measured from pixels):**")
                st.json(task["validation"])
                st.write("**Difficulty knobs used:**")
                st.json(task["knobs"])
            st.caption(f"Task `{task['task_id']}` · seed {task['seed']} · sha256 {task['image_sha256'][:12]}… "
                       "(same seed → byte-identical image)")

with tab_res:
    st.subheader("gemini-3.5-flash-lite · 308 tasks · temperature 0 · 0 API errors")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Standard set", "96%", "241/252")
    m2.metric("Stress tier", "82%", "46/56")
    m3.metric("Random baseline", "13% / 12%")
    m4.metric("Weakest", "Dense count 50%")
    heat = os.path.join(RUN, "charts", "heatmap_family_difficulty.png")
    if os.path.exists(heat):
        st.image(heat, caption="Accuracy by family × difficulty", width="stretch")
    cols = st.columns(2)
    for i, name in enumerate(["accuracy_by_qtype.png", "failure_modes.png"]):
        p = os.path.join(RUN, "charts", name)
        if os.path.exists(p):
            cols[i].image(p, width="stretch")
    sp = os.path.join(ROOT, "docs", "stress_tier.png")
    if os.path.exists(sp):
        st.image(sp, caption="Stress tier", width="stretch")
    for label, d in [("Standard summary.json", RUN), ("Stress summary.json", STRESS)]:
        p = os.path.join(d, "summary.json")
        if os.path.exists(p):
            with st.expander(label):
                s = json.load(open(p))
                st.json({k: s[k] for k in ("overall", "by_family", "by_difficulty", "failure_modes") if k in s})

with tab_about:
    grid = os.path.join(ROOT, "docs", "samples_grid.png")
    if os.path.exists(grid):
        st.image(grid, caption="One sample per family per difficulty", width="stretch")
    st.markdown("""
**Pipeline:** seed → generator → rendered PNG + ground truth → **oracle self-validation** (re-measures bar heights,
wedge areas, hand angles, connected components, table cells; rejects near-ties and ambiguity) → dedup + diversity →
model adapter (Gemini / oracle / random) → robust typed verifier → reports.

**7 families, 25 question types, 4 difficulty tiers**, every task fully reproducible from its seed.

**Findings:** analog clocks are the weak spot at every tier; dense counting collapses to 50% on the stress tier;
pie charts break when only legend shades identify slices; tables and spatial relations stay at 100%.
""")
