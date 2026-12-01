"""Core data model: answer specs, tasks, scenes, seeding and the family registry."""
from __future__ import annotations

import hashlib
import io
import json
import os
from dataclasses import asdict, dataclass, field
from typing import Any, Callable

import numpy as np
from PIL import Image

DIFFICULTIES = ("easy", "medium", "hard")  # default tiers
ALL_DIFFICULTIES = DIFFICULTIES + ("extreme",)  # optional stress tier
IMG_FORMAT = "PNG"

_FONT_DIR = None


def font_path(bold: bool = False) -> str:
    """Path to a bundled TrueType font (DejaVu ships with matplotlib) -> identical rendering everywhere."""
    global _FONT_DIR
    if _FONT_DIR is None:
        import matplotlib

        _FONT_DIR = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
    return os.path.join(_FONT_DIR, "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")


@dataclass
class AnswerSpec:
    """Ground-truth answer and how a model answer is judged.

    type: int | float | choice | string | time
      int/float: |pred - value| <= tolerance (absolute)
      choice:    normalised pred must equal value (one of `choices`)
      string:    normalised exact match (case/whitespace/punctuation-insensitive)
      time:      "H:MM" on a 12-hour dial; circular distance in minutes <= tolerance
    """

    type: str
    value: Any
    tolerance: float = 0.0
    choices: list[str] | None = None
    unit: str | None = None

    def format_instruction(self) -> str:
        if self.type == "int":
            return "Answer with a single whole number."
        if self.type == "float":
            u = f" (in {self.unit})" if self.unit else ""
            return f"Answer with a single number{u}; your best estimate is fine."
        if self.type == "choice":
            return "Answer with exactly one of: " + ", ".join(self.choices or []) + "."
        if self.type == "time":
            return "Answer with the time in H:MM format (12-hour clock, no AM/PM)."
        return "Answer with the exact text."


@dataclass
class Task:
    task_id: str
    family: str
    qtype: str
    difficulty: str
    seed: int
    question: str
    answer: AnswerSpec
    image: str  # path relative to dataset root
    knobs: dict = field(default_factory=dict)  # difficulty parameters actually used
    scene: dict = field(default_factory=dict)  # generating parameters (the source of truth)
    validation: dict = field(default_factory=dict)  # oracle checks that passed
    image_sha256: str = ""
    ahash: str = ""

    def prompt(self) -> str:
        return (
            f"{self.question}\n{self.answer.format_instruction()}\n"
            "Think briefly if needed, then finish with a final line of the form 'ANSWER: <answer>'."
        )

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "Task":
        d = dict(d)
        d["answer"] = AnswerSpec(**d["answer"])
        return Task(**d)


@dataclass
class Question:
    qtype: str
    text: str
    answer: AnswerSpec
    check: dict = field(default_factory=dict)  # info the oracle needs to re-verify this question


@dataclass
class Scene:
    """One rendered image + the parameters that produced it + candidate questions."""

    image: Image.Image
    params: dict
    knobs: dict
    questions: list[Question]
    render_info: dict = field(default_factory=dict)  # e.g. pixel geometry used by the oracle (not serialised)


class Rejected(Exception):
    """Raised by a generator/oracle when a sample is ambiguous or fails self-validation."""


# ---------------------------------------------------------------- seeding

def derive_seed(*parts: Any) -> int:
    h = hashlib.sha256("|".join(str(p) for p in parts).encode()).digest()
    return int.from_bytes(h[:8], "big") & 0x7FFFFFFFFFFFFFFF


def rng_for(*parts: Any) -> np.random.Generator:
    return np.random.default_rng(derive_seed(*parts))


# ---------------------------------------------------------------- images

def png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format=IMG_FORMAT, optimize=False)
    return buf.getvalue()


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def average_hash(img: Image.Image, size: int = 16) -> str:
    g = np.asarray(img.convert("L").resize((size, size), Image.BILINEAR), dtype=np.float32)
    bits = (g > g.mean()).flatten()
    return "".join("1" if b else "0" for b in bits)


def hamming(a: str, b: str) -> int:
    return sum(x != y for x, y in zip(a, b))


# ---------------------------------------------------------------- registry

@dataclass
class Family:
    name: str
    description: str
    make_scene: Callable[[np.random.Generator, str], Scene]
    oracle: Callable[["Scene", "Question"], dict]  # returns dict of checks; raises Rejected on failure
    qtypes: tuple[str, ...]
    knobs_doc: dict


REGISTRY: dict[str, Family] = {}


def register(fam: Family) -> Family:
    REGISTRY[fam.name] = fam
    return fam


def load_tasks(root: str) -> list[Task]:
    with open(os.path.join(root, "tasks.jsonl")) as f:
        return [Task.from_dict(json.loads(line)) for line in f if line.strip()]
