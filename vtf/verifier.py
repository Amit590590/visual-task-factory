"""Parse free-form model output and judge it against an AnswerSpec.

Robust to: 'ANSWER:' lines anywhere (last one wins), markdown/bold/quotes, units and % signs,
thousands separators, number words, yes/no synonyms, choice synonyms/substrings, 12/24h times."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from .core import AnswerSpec

NUM_WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen twenty".split())}
NUM_WORDS.update({"thirty": 30, "forty": 40, "fifty": 50})
YES = {"yes", "y", "true", "correct", "yeah", "yep"}
NO = {"no", "n", "false", "incorrect", "nope"}
NUM_RE = re.compile(r"-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?\d+(?:\.\d+)?")


@dataclass
class Verdict:
    correct: bool
    parsed: object
    failure_mode: str  # ok | parse_error | wrong_choice | off_by_one | near_miss | wrong_value | out_of_choices
    error: float | None = None

    def to_dict(self):
        return asdict(self)


def norm(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"[*_`\"'“”‘’]", "", s)
    s = re.sub(r"[^\w\s:.%\-]", " ", s)
    return re.sub(r"\s+", " ", s).strip(" .")


def extract_answer(text: str) -> str:
    if text is None:
        return ""
    t = text.strip()
    m = re.findall(r"answer\s*[:：]\s*(.+)", t, flags=re.I)
    if m:
        return m[-1].strip()
    lines = [ln for ln in t.splitlines() if ln.strip()]
    return lines[-1].strip() if lines else ""


def parse_number(s: str):
    s2 = re.sub(r"[*_`\"'“”‘’~≈]", "", s.lower())
    m = NUM_RE.search(s2)
    if m:
        return float(m.group(0).replace(",", ""))
    for w in norm(s2).split():
        if w in NUM_WORDS:
            return float(NUM_WORDS[w])
    return None


def parse_time(s: str):
    s2 = norm(s)
    m = re.search(r"(\d{1,2})\s*[:.]\s*(\d{2})", s2)
    if not m:
        m2 = re.search(r"\b(\d{1,2})\s*(o clock|oclock)", s2)
        if not m2:
            return None
        return int(m2.group(1)) % 12, 0
    h, mi = int(m.group(1)), int(m.group(2))
    if mi >= 60 or h > 24:
        return None
    return h % 12, mi


def parse_choice(s: str, choices: list[str]):
    s2 = norm(s)
    cn = {norm(c): c for c in choices}
    if s2 in cn:
        return cn[s2]
    if set(cn) <= {"yes", "no"}:
        first = s2.split()[0] if s2 else ""
        if first in YES:
            return cn.get("yes")
        if first in NO:
            return cn.get("no")
    # longest choice that appears as a whole word/phrase (handles 'light blue' vs 'blue')
    hits = [c for c in sorted(cn, key=len, reverse=True) if re.search(r"(?<![\w])" + re.escape(c) + r"(?![\w])", s2)]
    if hits:
        # drop hits that are substrings of a longer hit
        best = [h for h in hits if not any(h != o and h in o for o in hits)]
        if len(best) == 1:
            return cn[best[0]]
    return None


def verify(spec: AnswerSpec, raw_text: str) -> Verdict:
    ans = extract_answer(raw_text)
    if spec.type in ("int", "float"):
        v = parse_number(ans)
        if v is None:
            v = parse_number(raw_text.splitlines()[-1] if raw_text and raw_text.strip() else "")
        if v is None:
            return Verdict(False, None, "parse_error")
        err = abs(v - float(spec.value))
        if err <= spec.tolerance + 1e-9:
            return Verdict(True, v, "ok", err)
        if spec.type == "int" and err == 1:
            return Verdict(False, v, "off_by_one", err)
        if err <= max(2 * spec.tolerance, 1e-9) or (spec.type == "int" and err <= max(2, 0.15 * abs(spec.value))):
            return Verdict(False, v, "near_miss", err)
        return Verdict(False, v, "wrong_value", err)
    if spec.type == "time":
        t = parse_time(ans) or parse_time(raw_text or "")
        if t is None:
            return Verdict(False, None, "parse_error")
        h, m = spec.value.split(":")
        truth = (int(h) % 12) * 60 + int(m)
        pred = t[0] * 60 + t[1]
        err = abs((pred - truth + 360) % 720 - 360)
        parsed = f"{t[0] or 12}:{t[1]:02d}"
        if err <= spec.tolerance:
            return Verdict(True, parsed, "ok", err)
        # classic analog failure: hour and minute hands swapped
        if abs(((int(m) // 5) % 12) - t[0]) == 0 and abs(((int(h) % 12) * 5) - t[1]) <= 5:
            return Verdict(False, parsed, "hands_swapped", err)
        if err <= 10:
            return Verdict(False, parsed, "near_miss", err)
        if abs(t[1] - int(m)) <= spec.tolerance + 1:
            return Verdict(False, parsed, "wrong_hour", err)
        return Verdict(False, parsed, "wrong_value", err)
    if spec.type == "choice":
        c = parse_choice(ans, spec.choices or []) or parse_choice(raw_text or "", spec.choices or [])
        if c is None:
            return Verdict(False, None, "parse_error" if not ans else "out_of_choices")
        ok = norm(c) == norm(str(spec.value))
        return Verdict(ok, c, "ok" if ok else "wrong_choice")
    ok = norm(ans) == norm(str(spec.value))
    return Verdict(ok, ans, "ok" if ok else "wrong_value")
