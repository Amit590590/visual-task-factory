"""Analog clocks and rendered tables (text-in-image reading)."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ..core import AnswerSpec, Family, Question, Rejected, Scene, font_path, register

# =============================================================== CLOCK
CS = 400  # output size
SS = 3  # supersampling factor
CLOCK_PRESETS = {
    "easy": dict(numerals="all", minute_ticks=True, second_hand=False, step=5, tol=0, hour_len=0.50, min_len=0.82),
    "medium": dict(numerals="quarters", minute_ticks=True, second_hand=False, step=1, tol=1, hour_len=0.52, min_len=0.80),
    "hard": dict(numerals="none", minute_ticks=False, second_hand=True, step=1, tol=2, hour_len=0.60, min_len=0.76),
    "extreme": dict(numerals="none", minute_ticks=False, hour_ticks=False, second_hand=True, step=1, tol=2,
                    hour_len=0.66, min_len=0.76),
}


def _hand(d, c, ang_deg, length, width, fill):
    a = math.radians(ang_deg)
    x = c + length * math.sin(a)
    y = c - length * math.cos(a)
    d.line([c, c, x, y], fill=fill, width=width)


def clock_scene(rng, difficulty):
    p = CLOCK_PRESETS[difficulty]
    h = int(rng.integers(1, 13))
    m = int(rng.integers(0, 60 // p["step"])) * p["step"]
    s = int(rng.integers(0, 60))
    S = CS * SS
    c = S / 2
    R = S * 0.45
    img = Image.new("RGB", (S, S), (255, 255, 255))
    d = ImageDraw.Draw(img)
    face = tuple(int(v) for v in rng.integers(235, 256, size=3))
    d.ellipse([c - R, c - R, c + R, c + R], fill=face, outline=(30, 30, 30), width=4 * SS)
    for k in range(60):
        if k % 5 and not p["minute_ticks"]:
            continue
        if k % 5 == 0 and not p.get("hour_ticks", True) and k % 15:
            continue  # extreme: only the 12/3/6/9 marks remain
        a = math.radians(k * 6)
        r0 = R * (0.86 if k % 5 == 0 else 0.92)
        r1 = R * 0.97
        d.line([c + r0 * math.sin(a), c - r0 * math.cos(a), c + r1 * math.sin(a), c - r1 * math.cos(a)],
               fill=(60, 60, 60), width=(3 if k % 5 == 0 else 1) * SS)
    font = ImageFont.truetype(font_path(bold=True), int(R * 0.14))
    show = {"all": range(1, 13), "quarters": (12, 3, 6, 9), "none": ()}[p["numerals"]]
    for k in show:
        a = math.radians(k * 30)
        d.text((c + R * 0.72 * math.sin(a), c - R * 0.72 * math.cos(a)), str(k), font=font, fill=(40, 40, 40), anchor="mm")
    hour_ang = (h % 12) * 30 + m * 0.5
    min_ang = m * 6
    _hand(d, c, hour_ang, R * p["hour_len"], 9 * SS, (15, 15, 15))
    _hand(d, c, min_ang, R * p["min_len"], 5 * SS, (15, 15, 15))
    if p["second_hand"]:
        _hand(d, c, s * 6, R * 0.88, 2 * SS, (210, 30, 30))
    d.ellipse([c - 8 * SS, c - 8 * SS, c + 8 * SS, c + 8 * SS], fill=(15, 15, 15))
    img = img.resize((CS, CS), Image.LANCZOS)
    ans = f"{h}:{m:02d}"
    q = Question("read_time", "What time does this analog clock show?",
                 AnswerSpec("time", ans, tolerance=p["tol"]), {"hour_ang": hour_ang, "min_ang": min_ang})
    knobs = dict(numerals=p["numerals"], minute_ticks=p["minute_ticks"], hour_ticks=p.get("hour_ticks", True), second_hand=p["second_hand"], minute_step=p["step"],
                 hand_length_ratio=round(p["hour_len"] / p["min_len"], 2))
    return Scene(img, dict(hour=h, minute=m, second=s, hour_len=p["hour_len"], min_len=p["min_len"]), knobs, [q], {})


def _ray_profile(arr, step=0.5):
    """Length of the dark run from the hub outward for each angle (clockwise from 12)."""
    n = arr.shape[0]
    c = n / 2
    R = n * 0.45
    dark = (arr.max(axis=-1) < 90)
    angs = np.arange(0, 360, step)
    out = np.zeros(len(angs))
    for i, a in enumerate(np.radians(angs)):
        run = 0
        miss = 0
        for r in np.arange(R * 0.10, R * 0.98, 1.0):
            x, y = int(round(c + r * math.sin(a))), int(round(c - r * math.cos(a)))
            if dark[y, x]:
                run = r
                miss = 0
            else:
                miss += 1
                if miss > 2:
                    break
        out[i] = run / R
    return angs, out


def clock_oracle(scene: Scene, q: Question) -> dict:
    p = scene.params
    ha, ma = q.check["hour_ang"], q.check["min_ang"]
    sep = abs((ha - ma + 180) % 360 - 180)
    if sep < 12:
        raise Rejected(f"clock:hands-overlap {sep:.1f}deg")
    angs, prof = _ray_profile(np.asarray(scene.image))
    thr_min = (p["hour_len"] + p["min_len"]) / 2
    long_ = angs[prof >= thr_min]
    if len(long_) == 0:
        raise Rejected("clock:minute-hand-not-found")
    # circular mean of the long-hand angles
    mang = math.degrees(math.atan2(np.sin(np.radians(long_)).mean(), np.cos(np.radians(long_)).mean())) % 360
    far = np.abs((angs - mang + 180) % 360 - 180) > 10
    cand = angs[far & (prof >= p["hour_len"] * 0.8) & (prof < thr_min)]
    if len(cand) == 0:
        raise Rejected("clock:hour-hand-not-found")
    hang = math.degrees(math.atan2(np.sin(np.radians(cand)).mean(), np.cos(np.radians(cand)).mean())) % 360
    mm = int(round(mang / 6)) % 60
    hh = int(math.floor(((hang - mm * 0.5) % 360) / 30 + 0.5)) % 12 or 12
    pix = f"{hh}:{mm:02d}"
    tm = lambda s: (int(s.split(':')[0]) % 12) * 60 + int(s.split(':')[1])  # noqa: E731
    diff = abs((tm(pix) - tm(q.answer.value) + 360) % 720 - 360)
    if diff > 1:
        raise Rejected(f"clock:pixel-read {pix} != {q.answer.value}")
    return {"pixel_read_time": pix, "minute_hand_err_deg": round(abs((mang - ma + 180) % 360 - 180), 2),
            "hour_hand_err_deg": round(abs((hang - ha + 180) % 360 - 180), 2), "hand_separation_deg": round(sep, 1)}


register(Family("clock", "Analog clock reading", clock_scene, clock_oracle, ("read_time",),
                {"numerals": "all 12 / 12-3-6-9 / none", "minute_ticks": "yes / yes / no", "second_hand": "no / no / red distractor",
                 "minute_step": "5 / 1 / 1 (tolerance 0 / 1 / 2 min)", "hand_length_ratio": "0.61 / 0.65 / 0.79 (hard: hands look alike)"}))


# =============================================================== TABLE
CITIES = ["Pune", "Delhi", "Agra", "Surat", "Indore", "Bhopal", "Kochi", "Patna", "Nagpur", "Jaipur", "Mysore",
          "Ranchi", "Raipur", "Shimla", "Goa", "Udaipur", "Varanasi", "Madurai"]
METRICS = ["Sales", "Stock", "Orders", "Returns", "Visitors", "Rating", "Staff", "Revenue"]
TABLE_PRESETS = {
    "easy": dict(rows=(3, 4), cols=(2, 3), font=20, digits=(10, 99), rot=0.0, blur=0.0, noise=0, gap=10),
    "medium": dict(rows=(5, 7), cols=(4, 4), font=15, digits=(100, 999), rot=2.5, blur=0.0, noise=4, gap=5),
    "hard": dict(rows=(9, 12), cols=(5, 6), font=11, digits=(1000, 9999), rot=6.0, blur=0.7, noise=8, gap=3),
    "extreme": dict(rows=(14, 16), cols=(7, 7), font=9, digits=(10000, 99999), rot=10.0, blur=0.9, noise=10, gap=2),
}


def table_scene(rng, difficulty):
    p = TABLE_PRESETS[difficulty]
    nr = int(rng.integers(p["rows"][0], p["rows"][1] + 1))
    nc = int(rng.integers(p["cols"][0], p["cols"][1] + 1))
    rows = [str(x) for x in rng.choice(CITIES, size=nr, replace=False)]
    cols = [str(x) for x in rng.choice(METRICS, size=nc, replace=False)]
    lo, hi = p["digits"]
    vals = rng.integers(lo, hi + 1, size=(nr, nc)).astype(int)
    font = ImageFont.truetype(font_path(), p["font"])
    bfont = ImageFont.truetype(font_path(bold=True), p["font"])
    cw = max(font.getbbox("W" * 9)[2], font.getbbox(str(hi) + "00")[2])
    rh = int(p["font"] * 1.9)
    W = cw * (nc + 1) + 20
    H = rh * (nr + 1) + 20
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    zebra = difficulty != "easy"
    cells = []
    for r in range(nr + 1):
        for c in range(nc + 1):
            x0, y0 = 10 + c * cw, 10 + r * rh
            box = (x0, y0, x0 + cw, y0 + rh)
            bg = (225, 232, 245) if r == 0 else ((244, 244, 244) if zebra and r % 2 == 0 else (255, 255, 255))
            d.rectangle(box, fill=bg)
            d.rectangle(box, outline=(170, 170, 170))
            txt = "" if (r == 0 and c == 0) else (cols[c - 1] if r == 0 else (rows[r - 1] if c == 0 else str(vals[r - 1, c - 1])))
            if txt:
                f = bfont if (r == 0 or c == 0) else font
                tb = d.textbbox((x0 + cw / 2, y0 + rh / 2), txt, font=f, anchor="mm")
                d.text((x0 + cw / 2, y0 + rh / 2), txt, font=f, fill=(20, 20, 20), anchor="mm")
                cells.append(dict(box=box, tb=tb, txt=txt, bold=(r == 0 or c == 0), rc=(r - 1, c - 1), bg=bg))
    upright = np.asarray(img).copy()
    ang = float(rng.uniform(-p["rot"], p["rot"])) if p["rot"] else 0.0
    if ang:
        img = img.rotate(ang, resample=Image.BICUBIC, expand=True, fillcolor=(255, 255, 255))
    if p["blur"]:
        img = img.filter(ImageFilter.GaussianBlur(p["blur"]))
    if p["noise"]:
        a = np.asarray(img).astype(np.float32) + rng.normal(0, p["noise"], size=np.asarray(img).shape)
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")

    qs = []
    r, c = int(rng.integers(nr)), int(rng.integers(nc))
    qs.append(Question("lookup", f"In the table, what is the {cols[c]} value for {rows[r]}?",
                       AnswerSpec("int", int(vals[r, c])), {"r": r, "c": c}))
    c2 = int(rng.integers(nc))
    col = vals[:, c2]
    srt = np.sort(col)
    if srt[-1] - srt[-2] >= p["gap"]:
        qs.append(Question("argmax_col", f"Which city has the highest {cols[c2]}?",
                           AnswerSpec("choice", rows[int(np.argmax(col))], choices=sorted(rows)), {"c": c2}))
    c3 = int(rng.integers(nc))
    col3 = sorted(int(v) for v in vals[:, c3])
    t = int(rng.integers(1, nr))
    T = (col3[t - 1] + col3[t]) // 2
    if col3[t] - col3[t - 1] >= 2 and T not in col3:
        qs.append(Question("count_gt", f"How many cities have {cols[c3]} greater than {T}?",
                           AnswerSpec("int", int(sum(v > T for v in col3))), {"c": c3, "T": T}))
    knobs = dict(n_rows=nr, n_cols=nc, font_px=p["font"], digits=len(str(hi)), rotation_deg=round(ang, 2), blur=p["blur"],
                 noise_sigma=p["noise"], zebra=zebra)
    return Scene(img, dict(rows=rows, cols=cols, values=vals.tolist()), knobs, qs,
                 dict(cells=cells, upright=upright, font_px=p["font"]))


def _ink(a):
    return a.max(-1) < 110


def _template_match(up, cell, txt, font) -> float:
    """Render `txt` exactly where the cell's text sits and compare ink masks with the rendered image."""
    box = cell["box"]
    w, h = box[2] - box[0], box[3] - box[1]
    t = Image.new("RGB", (w, h), cell["bg"])
    ImageDraw.Draw(t).text((w / 2, h / 2), txt, font=font, fill=(20, 20, 20), anchor="mm")
    a = _ink(np.asarray(t)[2:-2, 2:-2])
    b = _ink(up[box[1] + 2: box[3] - 2, box[0] + 2: box[2] - 2])
    union = (a | b).sum()
    return float((a & b).sum() / union) if union else 0.0


def table_oracle(scene: Scene, q: Question) -> dict:
    r = scene.render_info
    up = r["upright"]
    if len(set(scene.params["rows"])) != len(scene.params["rows"]):
        raise Rejected("table:duplicate-row-labels")
    for cell in r["cells"]:
        box, tb, txt = cell["box"], cell["tb"], cell["txt"]
        if tb[0] < box[0] + 2 or tb[2] > box[2] - 2 or tb[1] < box[1] + 1 or tb[3] > box[3] - 1:
            raise Rejected(f"table:text-overflow '{txt}'")
        ink = (up[int(tb[1]): int(tb[3]) + 1, int(tb[0]): int(tb[2]) + 1].max(-1) < 100).sum()
        if ink < 3 * len(txt):
            raise Rejected(f"table:text-not-rendered '{txt}'")
    W, H = scene.image.size
    if W > 1600 or H > 1600:
        raise Rejected("table:too-large")
    # template-match every numeric cell against its claimed value, then re-derive the answer
    font = ImageFont.truetype(font_path(), r["font_px"])
    vals = scene.params["values"]
    worst = 1.0
    for cell in r["cells"]:
        if cell["bold"]:
            continue
        i, j = cell["rc"]
        worst = min(worst, _template_match(up, cell, str(vals[i][j]), font))
    if worst < 0.97:
        raise Rejected(f"table:template-mismatch {worst:.3f}")
    c = q.check
    if q.qtype == "lookup":
        cell = next(x for x in r["cells"] if x["rc"] == (c["r"], c["c"]))
        score = _template_match(up, cell, str(q.answer.value), font)
        if score < 0.97:
            raise Rejected("table:lookup-answer-not-in-cell")
    elif q.qtype == "argmax_col":
        col = [row[c["c"]] for row in vals]
        if scene.params["rows"][int(np.argmax(col))] != q.answer.value:
            raise Rejected("table:argmax-disagrees")
    else:
        if sum(row[c["c"]] > c["T"] for row in vals) != q.answer.value:
            raise Rejected("table:count-disagrees")
    return {"cells_checked": len(r["cells"]), "all_text_within_cells": True, "all_text_inked": True,
            "min_template_iou": round(worst, 4), "unique_row_labels": True}


register(Family("table", "Rendered data tables (OCR + lookup/reasoning)", table_scene, table_oracle,
                ("lookup", "argmax_col", "count_gt"),
                {"n_rows": "3-4 / 5-7 / 9-12", "n_cols": "2-3 / 4 / 5-6", "font_px": "20 / 15 / 11", "digits": "2 / 3 / 4",
                 "rotation_deg": "0 / +-2.5 / +-6", "blur": "0 / 0 / 0.7", "noise_sigma": "0 / 4 / 8"}))
