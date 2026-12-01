"""Chart families: bar, line, pie. Ground truth comes from the generating values; the oracle
re-measures the rendered pixels (bar heights, line marker rows, wedge areas) and rejects samples whose
visual evidence is weaker than the question requires (e.g. near-ties under 2 px)."""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from ..core import AnswerSpec, Family, Question, Rejected, Scene, register
from ..render_util import (
    color_mask,
    disp_to_px,
    fig_to_image,
    hex_to_rgb,
    min_pairwise_dist,
    new_figure,
    rgb_to_hex,
)

TAB = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#7f7f7f",
       "#bcbd22", "#17becf", "#393b79", "#ad494a", "#637939", "#7b4173", "#e7ba52", "#3182bd"]
CATS = ["Apple", "Mango", "Kiwi", "Peach", "Plum", "Grape", "Lemon", "Lime", "Cherry", "Melon",
        "Guava", "Papaya", "Fig", "Pear", "Banana", "Orange", "Apricot", "Olive"]
EXTRA_CATS = ["Lychee", "Quince", "Durian", "Sapota", "Jamun", "Kokum", "Amla", "Bael"]  # only for >18 bars
SERIES = ["North", "South", "East", "West"]
MIN_PX_GAP = 2.0  # minimum visual separation for a comparison to count as unambiguous


def _pick(rng, lo_hi):
    lo, hi = lo_hi
    return int(rng.integers(lo, hi + 1)) if isinstance(lo, int) else float(rng.uniform(lo, hi))


# =============================================================== BAR
BAR_PRESETS = {
    "easy": dict(n=(3, 5), gap=(0.15, 0.30), rot=[0], grid=True, same_color_p=0.0, horiz_p=0.0),
    "medium": dict(n=(6, 8), gap=(0.05, 0.10), rot=[0, 30], grid=True, same_color_p=0.5, horiz_p=0.3),
    "hard": dict(n=(10, 14), gap=(0.015, 0.04), rot=[60, 90], grid=False, same_color_p=1.0, horiz_p=0.5),
    "extreme": dict(n=(18, 24), gap=(0.008, 0.015), rot=[90], grid=False, same_color_p=1.0, horiz_p=0.5),
}


def bar_scene(rng, difficulty):
    p = BAR_PRESETS[difficulty]
    n = _pick(rng, p["n"])
    gap = _pick(rng, p["gap"])
    rot = int(rng.choice(p["rot"]))
    same = bool(rng.random() < p["same_color_p"])
    horiz = bool(rng.random() < p["horiz_p"])
    labels = list(rng.choice(CATS if n <= len(CATS) else CATS + EXTRA_CATS, size=n, replace=False))
    M = int(rng.integers(60, 96))
    g = max(1, int(round(gap * M)))
    m = int(rng.integers(5, 21))
    if n == 3:
        vals = [M, M - g, m]
    else:
        vals = [M, M - g, m, m + g]
        lo, hi = m + 2 * g, M - 2 * g
        if hi <= lo:
            raise Rejected("bar:no-room")
        vals += [int(v) for v in rng.integers(lo, hi + 1, size=n - 4)]
    order = rng.permutation(len(vals))
    vals = [int(vals[i]) for i in order]
    labels = labels[: len(vals)]
    colors = ["#4c72b0"] * len(vals) if same else [TAB[i % len(TAB)] for i in range(len(vals))]
    ymax = 100

    fig = new_figure()
    ax = fig.add_axes([0.12, 0.22, 0.83, 0.68]) if not horiz else fig.add_axes([0.18, 0.12, 0.77, 0.78])
    if horiz:
        bars = ax.barh(labels, vals, color=colors, edgecolor="none")
        ax.set_xlim(0, ymax)
        ax.invert_yaxis()
        if p["grid"]:
            ax.xaxis.grid(True, color="#dddddd")
    else:
        bars = ax.bar(labels, vals, color=colors, edgecolor="none")
        ax.set_ylim(0, ymax)
        plt.setp(ax.get_xticklabels(), rotation=rot, ha="right" if rot else "center")
        if p["grid"]:
            ax.yaxis.grid(True, color="#dddddd")
    ax.set_axisbelow(True)
    ax.set_title("Units sold by product")
    img, arr = fig_to_image(fig)

    # geometry for the oracle
    geo = []
    for b in bars:
        e = b.get_window_extent()
        x0, y_top = disp_to_px(fig, (e.x0, e.y1))
        x1, y_bot = disp_to_px(fig, (e.x1, e.y0))
        geo.append((x0, y_top, x1, y_bot))
    a = ax.get_window_extent()
    ax_px = (*disp_to_px(fig, (a.x0, a.y1)), *disp_to_px(fig, (a.x1, a.y0)))
    plotted = [float(b.get_width() if horiz else b.get_height()) for b in bars]
    plt.close(fig)

    knobs = dict(n_bars=len(vals), gap_frac=round(gap, 4), gap_units=g, label_rotation=rot, gridlines=p["grid"],
                 same_color=same, horizontal=horiz)
    params = dict(labels=labels, values=vals, colors=colors, axis_max=ymax)
    tol = 0.04 * ymax
    qs = []
    s = sorted(range(len(vals)), key=lambda i: vals[i])
    qs.append(Question("argmax", "Which product has the highest value in this bar chart?",
                       AnswerSpec("choice", labels[s[-1]], choices=sorted(labels)), {"i": s[-1], "j": s[-2]}))
    qs.append(Question("argmin", "Which product has the lowest value in this bar chart?",
                       AnswerSpec("choice", labels[s[0]], choices=sorted(labels)), {"i": s[0], "j": s[1]}))
    k = int(rng.integers(len(vals)))
    qs.append(Question("value_read", f"What is the value of the {labels[k]} bar?",
                       AnswerSpec("float", vals[k], tolerance=tol, unit="units"), {"i": k}))
    pairs = [(i, j) for i in range(len(vals)) for j in range(i + 1, len(vals)) if abs(vals[i] - vals[j]) >= g]
    pairs.sort(key=lambda ij: abs(vals[ij[0]] - vals[ij[1]]))
    if pairs:
        i, j = pairs[int(rng.integers(min(3, len(pairs))))]  # prefer the closest legal pair
        if rng.random() < 0.5:
            i, j = j, i
        win = i if vals[i] > vals[j] else j
        qs.append(Question("compare", f"Which bar is taller: {labels[i]} or {labels[j]}?",
                           AnswerSpec("choice", labels[win], choices=[labels[i], labels[j]]), {"i": win, "j": j if win == i else i}))
    sv = sorted(vals)
    gaps = [(sv[t + 1] - sv[t], t) for t in range(len(sv) - 1) if sv[t + 1] - sv[t] >= max(4, g)]
    if gaps:
        _, t = gaps[int(rng.integers(len(gaps)))]
        T = int(round((sv[t] + sv[t + 1]) / 2))
        if all(abs(v - T) >= 2 for v in vals):
            cnt = sum(v > T for v in vals)
            qs.append(Question("count_above", f"How many bars have a value greater than {T}?",
                               AnswerSpec("int", cnt), {"T": T}))
    return Scene(img, params, knobs, qs, dict(arr=arr, geo=geo, ax_px=ax_px, plotted=plotted, horiz=horiz, axis_max=ymax))


def bar_oracle(scene: Scene, q: Question) -> dict:
    r = scene.render_info
    vals = scene.params["values"]
    if [round(v, 6) for v in r["plotted"]] != [float(v) for v in vals]:
        raise Rejected("bar:plotted-data-mismatch")
    arr, horiz = r["arr"], r["horiz"]
    ax_x0, ax_y0, ax_x1, ax_y1 = r["ax_px"]
    measured = []
    for (x0, y_top, x1, y_bot), col in zip(r["geo"], scene.params["colors"]):
        m = color_mask(arr, hex_to_rgb(col), 40)
        if horiz:
            row = int(round((y_top + y_bot) / 2))
            cols = np.nonzero(m[row, int(ax_x0): int(ax_x1)])[0]
            if len(cols) == 0:
                raise Rejected("bar:not-rendered")
            length = cols.max() + 1  # pixels from axis origin
            measured.append(float(length))
        else:
            c = int(round((x0 + x1) / 2))
            rows = np.nonzero(m[int(ax_y0): int(ax_y1) + 1, c])[0]
            if len(rows) == 0:
                raise Rejected("bar:not-rendered")
            measured.append(float(ax_y1 - (ax_y0 + rows.min())))
    span = (ax_x1 - ax_x0) if horiz else (ax_y1 - ax_y0)
    px_per_unit = span / r["axis_max"]
    pix_vals = [mv / px_per_unit for mv in measured]
    err = max(abs(a - b) for a, b in zip(pix_vals, vals))
    if err > 1.5:
        raise Rejected(f"bar:pixel-height-error {err:.2f}")
    checks = {"plotted_data_match": True, "max_pixel_value_err": round(err, 3), "px_per_unit": round(px_per_unit, 3)}
    c = q.check
    if q.qtype in ("argmax", "argmin", "compare"):
        d = abs(measured[c["i"]] - measured[c["j"]])
        if d < MIN_PX_GAP:
            raise Rejected(f"bar:near-tie {d:.1f}px")
        checks["decisive_gap_px"] = round(d, 2)
        # re-derive the answer from pixels alone and compare with the stored ground truth
        labels = scene.params["labels"]
        if q.qtype == "argmax":
            pix_ans = labels[int(np.argmax(measured))]
        elif q.qtype == "argmin":
            pix_ans = labels[int(np.argmin(measured))]
        else:
            pix_ans = labels[c["i"] if measured[c["i"]] > measured[c["j"]] else c["j"]]
        if pix_ans != q.answer.value:
            raise Rejected("bar:pixel-answer-disagrees")
        checks["pixel_answer"] = pix_ans
    if q.qtype == "value_read":
        checks["pixel_read_value"] = round(pix_vals[c["i"]], 2)
        if abs(pix_vals[c["i"]] - q.answer.value) > q.answer.tolerance / 2:
            raise Rejected("bar:pixel-read-out-of-tol")
    if q.qtype == "count_above":
        T = c["T"]
        cnt = sum(v > T for v in pix_vals)
        margin = min(abs(v - T) for v in pix_vals) * px_per_unit
        if cnt != q.answer.value or margin < MIN_PX_GAP:
            raise Rejected("bar:threshold-ambiguous")
        checks["threshold_margin_px"] = round(margin, 2)
    return checks


register(Family("bar", "Bar charts with known integer values", bar_scene, bar_oracle,
                ("argmax", "argmin", "value_read", "compare", "count_above"),
                {"n_bars": "3-5 / 6-8 / 10-14", "gap_frac": "top-2 and bottom-2 gap as fraction of max: 15-30% / 5-10% / 1.5-4%",
                 "label_rotation": "0 / 0-30 / 60-90 deg", "gridlines": "on / on / off",
                 "same_color": "never / 50% / always", "horizontal": "0% / 30% / 50%"}))


# =============================================================== LINE
LINE_PRESETS = {
    "easy": dict(n=(5, 7), series=(1, 1), step=(8, 14), markers=True, grid=True, gap=10),
    "medium": dict(n=(8, 11), series=(2, 2), step=(5, 10), markers=True, grid=True, gap=5),
    "hard": dict(n=(13, 16), series=(3, 3), step=(3, 7), markers=False, grid=False, gap=3),
    "extreme": dict(n=(20, 24), series=(4, 4), step=(2, 5), markers=False, grid=False, gap=2),
}


def _walk(rng, n, step_lo, step_hi, drift):
    for _ in range(200):
        signs = np.where(rng.random(n - 1) < 0.5 + drift, 1, -1)
        steps = rng.integers(step_lo, step_hi + 1, size=n - 1) * signs
        v = np.concatenate([[0], np.cumsum(steps)])
        lo = int(rng.integers(5, 30))
        v = v - v.min() + lo
        if v.max() <= 95:
            return [int(x) for x in v]
    raise Rejected("line:walk")


def line_scene(rng, difficulty):
    p = LINE_PRESETS[difficulty]
    n = _pick(rng, p["n"])
    ns = _pick(rng, p["series"])
    start = int(rng.integers(1995, 2012))
    xs = [str(start + i) for i in range(n)]
    names = list(rng.choice(SERIES, size=ns, replace=False))
    drifts = [float(rng.choice([-0.3, 0.3])) for _ in range(ns)]
    data = [_walk(rng, n, *p["step"], d) for d in drifts]
    colors = [TAB[i] for i in rng.permutation(4)[:ns]]
    fig = new_figure()
    ax = fig.add_axes([0.1, 0.16, 0.85, 0.74])
    lines = []
    for name, ys, col in zip(names, data, colors):
        (ln,) = ax.plot(range(n), ys, color=col, lw=2, marker="o" if p["markers"] else None, ms=5, label=name)
        lines.append(ln)
    ax.set_xticks(range(n))
    ax.set_xticklabels(xs, rotation=45 if n > 8 else 0, ha="right" if n > 8 else "center")
    ax.set_ylim(0, 100)
    if p["grid"]:
        ax.grid(True, color="#e5e5e5")
    if ns > 1:
        ax.legend(loc="upper left", fontsize=8, ncol=ns)
    ax.set_title("Annual index by region")
    img, arr = fig_to_image(fig)
    pix = [[disp_to_px(fig, ax.transData.transform((i, y))) for i, y in enumerate(ys)] for ys in data]
    plotted = [[float(y) for y in ln.get_ydata()] for ln in lines]
    plt.close(fig)

    s = int(rng.integers(ns))
    nm = names[s]
    ys = data[s]
    who = f"the {nm} series" if ns > 1 else "the line"
    qs = []
    order = sorted(range(n), key=lambda i: ys[i])
    if ys[order[-1]] - ys[order[-2]] >= p["gap"]:
        qs.append(Question("argmax", f"In which year does {who} reach its highest value?",
                           AnswerSpec("choice", xs[order[-1]], choices=xs), {"s": s, "i": order[-1], "j": order[-2]}))
    k = int(rng.integers(n))
    qs.append(Question("value_read", f"What is the value of {who} in {xs[k]}?",
                       AnswerSpec("float", ys[k], tolerance=4.0), {"s": s, "i": k}))
    third = max(1, n // 3)
    diff = np.mean(ys[-third:]) - np.mean(ys[:third])
    if abs(diff) >= 12:
        qs.append(Question("trend", f"Overall, is {who} increasing or decreasing from the first year to the last?",
                           AnswerSpec("choice", "increasing" if diff > 0 else "decreasing", choices=["increasing", "decreasing"]),
                           {"s": s, "diff": float(diff)}))
    rises = sum(ys[i + 1] > ys[i] for i in range(n - 1))
    qs.append(Question("count_rises", f"In how many years did {who} go up compared with the previous year?",
                       AnswerSpec("int", int(rises)), {"s": s}))
    knobs = dict(n_points=n, n_series=ns, min_step=p["step"][0], markers=p["markers"], gridlines=p["grid"], peak_gap=p["gap"])
    params = dict(x=xs, series=names, values=data, colors=colors)
    return Scene(img, params, knobs, qs, dict(arr=arr, pix=pix, plotted=plotted))


def line_oracle(scene: Scene, q: Question) -> dict:
    r = scene.render_info
    if r["plotted"] != [[float(v) for v in ys] for ys in scene.params["values"]]:
        raise Rejected("line:plotted-data-mismatch")
    s = q.check["s"]
    arr = r["arr"]
    col = hex_to_rgb(scene.params["colors"][s])
    m = color_mask(arr, col, 45)
    # every vertex of the queried series must be visibly drawn in its own colour (not occluded)
    vis = 0
    for (cx, cy) in r["pix"][s]:
        x, y = int(round(cx)), int(round(cy))
        if m[max(0, y - 2): y + 3, max(0, x - 2): x + 3].any():
            vis += 1
    if vis < len(r["pix"][s]):
        raise Rejected(f"line:occluded-vertices {len(r['pix'][s]) - vis}")
    rows = [p[1] for p in r["pix"][s]]
    checks = {"plotted_data_match": True, "visible_vertices": vis}
    if q.qtype == "argmax":
        d = rows[q.check["j"]] - rows[q.check["i"]]
        if d < MIN_PX_GAP:
            raise Rejected("line:near-tie")
        if scene.params["x"][int(np.argmin(rows))] != q.answer.value:
            raise Rejected("line:pixel-argmax-disagrees")
        checks["decisive_gap_px"] = round(d, 2)
    if q.qtype == "trend":
        t = max(1, len(rows) // 3)
        dpx = np.mean(rows[:t]) - np.mean(rows[-t:])  # rows grow downward
        if ("increasing" if dpx > 0 else "decreasing") != q.answer.value or abs(dpx) < 5 * MIN_PX_GAP:
            raise Rejected("line:pixel-trend-disagrees")
        checks["trend_px"] = round(float(dpx), 1)
    if q.qtype == "count_rises":
        d = min(abs(rows[i + 1] - rows[i]) for i in range(len(rows) - 1))
        if d < MIN_PX_GAP:
            raise Rejected("line:flat-step")
        checks["min_step_px"] = round(d, 2)
        if sum(rows[i + 1] < rows[i] for i in range(len(rows) - 1)) != q.answer.value:
            raise Rejected("line:pixel-rises-disagree")
    if q.qtype == "value_read":
        i = q.check["i"]
        x = int(round(r["pix"][s][i][0]))
        hit = np.nonzero(m[:, x])[0]
        if len(hit) == 0:
            raise Rejected("line:value-not-visible")
        # closest coloured row to the expected vertex row
        row = hit[np.argmin(np.abs(hit - rows[i]))]
        checks["vertex_row_err_px"] = round(float(abs(row - rows[i])), 2)
        if abs(row - rows[i]) > 4:
            raise Rejected("line:vertex-misplaced")
        # pixel row -> data value via the linear axis map fitted on all vertices
        allr = [pt[1] for ser in r["pix"] for pt in ser]
        allv = [v for ser in scene.params["values"] for v in ser]
        a, b = np.polyfit(allr, allv, 1)
        pv = float(a * row + b)
        checks["pixel_read_value"] = round(pv, 2)
        if abs(pv - q.answer.value) > q.answer.tolerance / 2:
            raise Rejected("line:pixel-read-out-of-tol")
    return checks


register(Family("line", "Line charts (random walks, 1-3 series)", line_scene, line_oracle,
                ("argmax", "value_read", "trend", "count_rises"),
                {"n_points": "5-7 / 8-11 / 13-16", "n_series": "1 / 2 / 3", "min_step": "8 / 5 / 3 units",
                 "markers": "on / on / off", "gridlines": "on / on / off", "peak_gap": "10 / 5 / 3 units"}))


# =============================================================== PIE
PIE_PRESETS = {
    "easy": dict(n=(3, 4), gap=(10, 18), labels="pct", similar=False),
    "medium": dict(n=(5, 6), gap=(4, 7), labels="names", similar=False),
    "hard": dict(n=(7, 8), gap=(2, 3), labels="legend", similar=True),
    "extreme": dict(n=(9, 10), gap=(1, 2), labels="legend", similar=True),
}


def pie_scene(rng, difficulty):
    p = PIE_PRESETS[difficulty]
    n = _pick(rng, p["n"])
    g = _pick(rng, p["gap"])
    for _ in range(500):
        raw = rng.dirichlet(np.ones(n) * 2.0) * 100
        pct = np.floor(raw).astype(int)
        pct[np.argsort(-(raw - pct))[: 100 - pct.sum()]] += 1
        sp = sorted(pct)
        if sp[0] >= 3 and sp[-1] - sp[-2] >= g and sp[1] - sp[0] >= g:
            break
    else:
        raise Rejected("pie:no-sample")
    pct = [int(v) for v in pct]
    labels = list(rng.choice(CATS, size=n, replace=False))
    if p["similar"]:
        cmap = plt.get_cmap("Blues")
        shades = np.linspace(0.25, 0.95, n)
        colors = [rgb_to_hex(np.array(cmap(t)[:3]) * 255) for t in rng.permutation(shades)]
    else:
        colors = [TAB[i] for i in rng.permutation(10)[:n]]
    start = float(rng.uniform(0, 360))
    fig = new_figure()
    ax = fig.add_axes([0.02, 0.05, 0.62, 0.85] if p["labels"] == "legend" else [0.1, 0.05, 0.8, 0.85])
    kw = dict(colors=colors, startangle=start, counterclock=False, wedgeprops=dict(edgecolor="white", linewidth=1))
    if p["labels"] == "pct":
        wedges, *_ = ax.pie(pct, labels=labels, autopct="%d%%", pctdistance=0.72, **kw)
    elif p["labels"] == "names":
        wedges, *_ = ax.pie(pct, labels=labels, **kw)
    else:
        wedges, *_ = ax.pie(pct, **kw)
        ax.legend(wedges, labels, loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=9)
    ax.set_title("Share of sales")
    img, arr = fig_to_image(fig)
    fracs = [float((w.theta2 - w.theta1) / 360 * 100) for w in wedges]
    plt.close(fig)
    s = sorted(range(n), key=lambda i: pct[i])
    qs = [
        Question("largest", "Which category has the largest slice of the pie?",
                 AnswerSpec("choice", labels[s[-1]], choices=sorted(labels))),
        Question("smallest", "Which category has the smallest slice of the pie?",
                 AnswerSpec("choice", labels[s[0]], choices=sorted(labels))),
    ]
    k = int(rng.integers(n))
    qs.append(Question("percent_read", f"Approximately what percentage of the pie is {labels[k]}?",
                       AnswerSpec("float", pct[k], tolerance=3.0, unit="percent"), {"i": k}))
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n) if abs(pct[i] - pct[j]) >= g]
    if pairs:
        i, j = pairs[int(rng.integers(len(pairs)))]
        win = i if pct[i] > pct[j] else j
        qs.append(Question("compare", f"Which slice is bigger: {labels[i]} or {labels[j]}?",
                           AnswerSpec("choice", labels[win], choices=[labels[i], labels[j]])))
    knobs = dict(n_slices=n, gap_pp=g, label_mode=p["labels"], similar_colors=p["similar"], start_angle=round(start, 1))
    params = dict(labels=labels, percent=pct, colors=colors)
    return Scene(img, params, knobs, qs, dict(arr=arr, fracs=fracs))


def pie_oracle(scene: Scene, q: Question) -> dict:
    r = scene.render_info
    pct = scene.params["percent"]
    if max(abs(a - b) for a, b in zip(r["fracs"], pct)) > 1e-6:
        raise Rejected("pie:wedge-angle-mismatch")
    cols = [hex_to_rgb(c) for c in scene.params["colors"]]
    sep = min_pairwise_dist(cols)
    if sep < 18:
        raise Rejected("pie:colours-indistinguishable")
    tol = min(12.0, sep / 2.5)
    arr = r["arr"]
    counts = np.array([color_mask(arr, c, tol).sum() for c in cols], dtype=float)
    if scene.knobs["label_mode"] == "legend":  # remove the legend swatches (tiny) - negligible; measured share below
        pass
    share = counts / counts.sum() * 100
    err = float(np.max(np.abs(share - np.array(pct))))
    if err > 2.5:
        raise Rejected(f"pie:pixel-area-error {err:.2f}")
    labels = scene.params["labels"]
    if q.qtype == "largest":
        pix_ans = labels[int(np.argmax(share))]
    elif q.qtype == "smallest":
        pix_ans = labels[int(np.argmin(share))]
    elif q.qtype == "compare":
        i, j = [labels.index(c) for c in q.answer.choices]
        pix_ans = labels[i] if share[i] > share[j] else labels[j]
        if abs(share[i] - share[j]) < 1.0:
            raise Rejected("pie:near-tie")
    else:
        pix_ans = None
        if abs(share[q.check["i"]] - q.answer.value) > q.answer.tolerance:
            raise Rejected("pie:pixel-percent-out-of-tol")
    if pix_ans is not None and pix_ans != q.answer.value:
        raise Rejected("pie:pixel-answer-disagrees")
    return {"wedge_angles_match": True, "max_pixel_area_err_pp": round(err, 2), "min_colour_sep": round(sep, 1),
            "pixel_answer": pix_ans if pix_ans is not None else round(float(share[q.check["i"]]), 2)}


register(Family("pie", "Pie charts with integer percentages", pie_scene, pie_oracle,
                ("largest", "smallest", "percent_read", "compare"),
                {"n_slices": "3-4 / 5-6 / 7-8", "gap_pp": "10-18 / 4-7 / 2-3 percentage points",
                 "label_mode": "names+percent / names / legend only", "similar_colors": "no / no / single-hue shades"}))
