import json

import numpy as np
import pytest

from vtf import families  # noqa: F401
from vtf.core import ALL_DIFFICULTIES, REGISTRY, Rejected, derive_seed
from vtf.dataset import build, diversity_stats, make_task, mutate, validate

FAMS = sorted(REGISTRY)


def _first_valid(fam, diff, qtype, base=0):
    for a in range(80):
        s = derive_seed("test", fam, diff, qtype, base, a)
        try:
            return make_task(fam, diff, qtype, s)
        except Rejected:
            continue
    pytest.fail(f"no valid sample for {fam}/{diff}/{qtype}")


def test_registry_has_all_families():
    assert set(FAMS) >= {"bar", "line", "pie", "count", "spatial", "table", "clock"}


@pytest.mark.parametrize("fam", FAMS)
@pytest.mark.parametrize("diff", ALL_DIFFICULTIES)
def test_every_qtype_generates_and_validates(fam, diff):
    for qt in REGISTRY[fam].qtypes:
        task, img, _ = _first_valid(fam, diff, qt)
        assert task.qtype == qt and task.difficulty == diff
        assert img[:8] == b"\x89PNG\r\n\x1a\n"
        assert task.validation, "oracle must record its checks"
        json.dumps(task.to_dict())  # serialisable


@pytest.mark.parametrize("fam", FAMS)
def test_same_seed_same_task(fam):
    qt = REGISTRY[fam].qtypes[0]
    t1, img1, _ = _first_valid(fam, "medium", qt)
    t2, img2, _ = make_task(fam, "medium", qt, t1.seed)
    assert img1 == img2
    assert t1.answer == t2.answer and t1.question == t2.question and t1.knobs == t2.knobs


@pytest.mark.parametrize("fam", FAMS)
def test_different_seeds_differ(fam):
    qt = REGISTRY[fam].qtypes[0]
    a, _, _ = _first_valid(fam, "medium", qt, base=1)
    b, _, _ = _first_valid(fam, "medium", qt, base=2)
    assert a.image_sha256 != b.image_sha256


@pytest.mark.parametrize("fam", FAMS)
def test_difficulty_knobs_actually_change(fam):
    """Hard must differ from easy in at least one knob (meaningful variation, not just re-seeding)."""
    qt = REGISTRY[fam].qtypes[0]
    e, _, _ = _first_valid(fam, "easy", qt)
    h, _, _ = _first_valid(fam, "hard", qt)
    diff = [k for k in e.knobs if e.knobs[k] != h.knobs.get(k)]
    assert len(diff) >= 2, (e.knobs, h.knobs)


@pytest.mark.parametrize("fam", FAMS)
def test_oracle_catches_wrong_answer(fam):
    rng = np.random.default_rng(0)
    for qt in REGISTRY[fam].qtypes:
        task, _, (scene, q) = _first_valid(fam, "medium", qt)
        q.answer = mutate(q.answer, rng)
        with pytest.raises(Rejected):
            REGISTRY[fam].oracle(scene, q)


def test_bar_ground_truth_matches_values():
    task, _, (scene, q) = _first_valid("bar", "hard", "argmax")
    vals, labels = scene.params["values"], scene.params["labels"]
    assert q.answer.value == labels[int(np.argmax(vals))]
    assert task.validation["decisive_gap_px"] >= 2.0


def test_clock_rejects_overlapping_hands():
    from vtf.core import AnswerSpec, Question, Scene
    from vtf.families.clock_table import clock_oracle, clock_scene

    sc = clock_scene(np.random.default_rng(1), "easy")
    q = Question("read_time", "t", AnswerSpec("time", "12:00"), {"hour_ang": 0.0, "min_ang": 0.0})
    with pytest.raises(Rejected, match="overlap"):
        clock_oracle(Scene(sc.image, sc.params, sc.knobs, [q]), q)


def test_build_validate_and_diversity(tmp_path):
    stats = build(str(tmp_path), n=2, seed=7, log=lambda *a: None)
    assert stats["n_tasks"] == 2 * 3 * len(FAMS)
    from vtf.core import load_tasks

    tasks = load_tasks(str(tmp_path))
    res = validate(str(tmp_path), tasks, log=lambda *a: None)
    assert res["reproducible"] == res["n"] == res["oracle_pass"] == res["file_hash_ok"] == res["mutation_caught"]
    d = diversity_stats(tasks)
    for f, v in d["families"].items():
        assert v["unique_images"] == v["n"]
