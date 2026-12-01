"""Object families drawn with PIL: counting and spatial relations.

The oracle segments the rendered (noisy) image by colour, finds connected components, classifies
shapes by fill-ratio/solidity and recomputes the answer from pixels alone."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import ConvexHull

from ..core import AnswerSpec, Family, Question, Rejected, Scene, register
from ..render_util import color_mask, components

SIZE = 512
BASE_COLORS = {
    "red": (220, 40, 40), "blue": (40, 80, 220), "green": (30, 150, 60), "orange": (245, 140, 20),
    "purple": (130, 50, 170), "yellow": (235, 205, 20), "pink": (240, 110, 180), "brown": (120, 70, 30),
    "black": (20, 20, 20), "cyan": (20, 200, 220),
}
SIMILAR_COLORS = {"light blue": (120, 170, 245), "dark blue": (20, 30, 120), "light green": (130, 220, 120),
                  "dark green": (10, 80, 30)}
SHAPES = ["circle", "square", "triangle", "star"]


def _poly(shape, cx, cy, r):
    if shape == "square":
        return [(cx - r, cy - r), (cx + r, cy - r), (cx + r, cy + r), (cx - r, cy + r)]
    if shape == "triangle":
        return [(cx, cy - r), (cx + r, cy + r), (cx - r, cy + r)]
    if shape == "star":
        pts = []
        for k in range(10):
            ang = -math.pi / 2 + k * math.pi / 5
            rr = r if k % 2 == 0 else r * 0.45
            pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
        return pts
    raise ValueError(shape)


def draw_shape(d: ImageDraw.ImageDraw, shape, cx, cy, r, fill):
    if shape == "circle":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
    else:
        d.polygon(_poly(shape, cx, cy, r), fill=fill)


def classify_shape(mask: np.ndarray) -> str:
    ys, xs = np.nonzero(mask)
    area = len(xs)
    h, w = mask.shape
    fill = area / float(h * w)
    try:
        hull = ConvexHull(np.c_[xs, ys]).volume + (w + h)  # + perimeter-ish correction for pixel grid
        solidity = area / hull
    except Exception:
        solidity = 1.0
    if solidity < 0.75:
        return "star"
    if fill > 0.88:
        return "square"
    if fill > 0.66:
        return "circle"
    return "triangle"


def _place(rng, n, rmin, rmax, margin=8, tries=4000):
    objs = []
    for _ in range(tries):
        if len(objs) == n:
            break
        r = int(rng.integers(rmin, rmax + 1))
        cx = int(rng.integers(r + 6, SIZE - r - 6))
        cy = int(rng.integers(r + 6, SIZE - r - 6))
        if all(math.hypot(cx - o[0], cy - o[1]) > (r + o[2]) * 1.45 + margin for o in objs):
            objs.append((cx, cy, r))
    if len(objs) < n:
        raise Rejected("place:crowded")
    return objs


def _background(rng, clutter, noise):
    img = Image.new("RGB", (SIZE, SIZE), (255, 255, 255))
    d = ImageDraw.Draw(img)
    for _ in range(clutter):
        x0, y0, x1, y1 = [int(v) for v in rng.integers(0, SIZE, size=4)]
        d.line([x0, y0, x1, y1], fill=(170, 170, 170), width=2)
    return img, d


def _add_noise(rng, img, sigma):
    if sigma <= 0:
        return img
    a = np.asarray(img).astype(np.float32) + rng.normal(0, sigma, size=(SIZE, SIZE, 3))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


# =============================================================== COUNTING
COUNT_PRESETS = {
    "easy": dict(n=(3, 6), n_colors=2, r=(26, 34), clutter=0, noise=0),
    "medium": dict(n=(8, 13), n_colors=3, r=(16, 30), clutter=4, noise=6),
    "hard": dict(n=(16, 26), n_colors=5, r=(10, 26), clutter=12, noise=12),
    "extreme": dict(n=(30, 42), n_colors=6, r=(8, 18), clutter=20, noise=16),
}


def count_scene(rng, difficulty):
    p = COUNT_PRESETS[difficulty]
    n = int(rng.integers(p["n"][0], p["n"][1] + 1))
    cnames = list(rng.choice(list(BASE_COLORS)[:8], size=p["n_colors"], replace=False))
    objs = _place(rng, n, *p["r"])
    items = []
    for (cx, cy, r) in objs:
        items.append(dict(cx=cx, cy=cy, r=r, shape=str(rng.choice(SHAPES)), color=str(rng.choice(cnames))))
    img, d = _background(rng, p["clutter"], p["noise"])
    for it in items:
        draw_shape(d, it["shape"], it["cx"], it["cy"], it["r"], BASE_COLORS[it["color"]])
    img = _add_noise(rng, img, p["noise"])
    tc, ts = items[int(rng.integers(n))]["color"], items[int(rng.integers(n))]["shape"]
    cnt = lambda f: sum(1 for it in items if f(it))  # noqa: E731
    qs = [
        Question("count_color_shape", f"How many {tc} {ts}s are in the image?",
                 AnswerSpec("int", cnt(lambda it: it["color"] == tc and it["shape"] == ts)), {"color": tc, "shape": ts}),
        Question("count_shape", f"How many {ts}s are in the image (any colour)?",
                 AnswerSpec("int", cnt(lambda it: it["shape"] == ts)), {"shape": ts}),
        Question("count_color", f"How many {tc} shapes are in the image?",
                 AnswerSpec("int", cnt(lambda it: it["color"] == tc)), {"color": tc}),
        Question("count_total", "How many coloured shapes are there in total? (Ignore any thin grey lines.)",
                 AnswerSpec("int", n), {}),
    ]
    knobs = dict(n_objects=n, n_colors=p["n_colors"], size_range=list(p["r"]), clutter_lines=p["clutter"], noise_sigma=p["noise"])
    return Scene(img, dict(items=items, colors=cnames), knobs, qs, {})


def _segment(img, palette, min_area):
    arr = np.asarray(img)
    found = []
    for name, rgb in palette.items():
        for c in components(color_mask(arr, rgb, 55), min_area=min_area):
            c["color"] = name
            found.append(c)
    return found


def count_oracle(scene: Scene, q: Question) -> dict:
    items = scene.params["items"]
    rmin = min(it["r"] for it in items)
    pal = {c: BASE_COLORS[c] for c in scene.params["colors"]}
    found = _segment(scene.image, pal, min_area=int(0.25 * (rmin ** 2)))
    if len(found) != len(items):
        raise Rejected(f"count:segmentation {len(found)}!={len(items)}")
    for c in found:
        c["shape"] = classify_shape(c["mask"])
    # match each detected component to the generating item (nearest centre) and confirm colour+shape
    mism = 0
    for c in found:
        x0, y0, x1, y1 = c["bbox"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        it = min(items, key=lambda t: math.hypot(t["cx"] - cx, t["cy"] - cy))
        if it["color"] != c["color"] or it["shape"] != c["shape"]:
            mism += 1
    if mism:
        raise Rejected(f"count:classification-mismatch {mism}")
    f = q.check
    pix = sum(1 for c in found if c["color"] == f.get("color", c["color"]) and c["shape"] == f.get("shape", c["shape"]))
    if pix != q.answer.value:
        raise Rejected("count:pixel-count-disagrees")
    return {"components_found": len(found), "pixel_count": pix, "shape_classification_agrees": True}


register(Family("count", "Counting coloured shapes (circle/square/triangle/star)", count_scene, count_oracle,
                ("count_color_shape", "count_shape", "count_color", "count_total"),
                {"n_objects": "3-6 / 8-13 / 16-26", "n_colors": "2 / 3 / 5", "size_range": "26-34 / 16-30 / 10-26 px radius",
                 "clutter_lines": "0 / 4 / 12", "noise_sigma": "0 / 6 / 12"}))


# =============================================================== SPATIAL
SPATIAL_PRESETS = {
    "easy": dict(n=3, margin=90, similar=False, noise=0, r=(28, 36)),
    "medium": dict(n=5, margin=45, similar=False, noise=4, r=(22, 32)),
    "hard": dict(n=7, margin=18, similar=True, noise=8, r=(16, 26)),
    "extreme": dict(n=9, margin=8, similar=True, noise=10, r=(12, 20)),
}


def spatial_scene(rng, difficulty):
    p = SPATIAL_PRESETS[difficulty]
    n = p["n"]
    pool = dict(BASE_COLORS)
    names = []
    if p["similar"]:
        names = list(rng.choice(list(SIMILAR_COLORS), size=2, replace=False))
        pool.update(SIMILAR_COLORS)
        base_pool = [c for c in BASE_COLORS if c not in ("blue", "green")]
    else:
        base_pool = list(BASE_COLORS)
    names += list(rng.choice(base_pool, size=n - len(names), replace=False))
    names = [str(x) for x in rng.permutation(names)]
    objs = _place(rng, n, *p["r"], margin=4)
    items = [dict(cx=o[0], cy=o[1], r=o[2], color=c, shape=str(rng.choice(["circle", "square", "triangle"])))
             for o, c in zip(objs, names)]
    img, d = _background(rng, 0, 0)
    for it in items:
        draw_shape(d, it["shape"], it["cx"], it["cy"], it["r"], pool[it["color"]])
    img = _add_noise(rng, img, p["noise"])
    M = p["margin"]
    desc = lambda it: f"{it['color']} {it['shape']}"  # noqa: E731
    qs = []
    # left_of / above (yes/no, balanced by random order)
    for qtype, axis, word in (("left_of", "cx", "to the left of"), ("above", "cy", "above")):
        pairs = [(a, b) for a in range(n) for b in range(n) if a != b and abs(items[a][axis] - items[b][axis]) >= M]
        if pairs:
            a, b = pairs[int(rng.integers(len(pairs)))]
            ans = "yes" if items[a][axis] < items[b][axis] else "no"
            qs.append(Question(qtype, f"Is the {desc(items[a])} {word} the {desc(items[b])}?",
                               AnswerSpec("choice", ans, choices=["yes", "no"]), {"a": a, "b": b, "axis": axis}))
    # extremes
    ext = [("leftmost", "cx", min), ("rightmost", "cx", max), ("topmost", "cy", min), ("bottom-most", "cy", max)]
    word, axis, fn = ext[int(rng.integers(4))]
    srt = sorted(range(n), key=lambda i: items[i][axis], reverse=(fn is max))
    if abs(items[srt[0]][axis] - items[srt[1]][axis]) >= M:
        qs.append(Question("extreme", f"What is the colour of the {word} object?",
                           AnswerSpec("choice", items[srt[0]]["color"], choices=sorted(names)), {"axis": axis, "max": fn is max}))
    # nearest neighbour
    a = int(rng.integers(n))
    dist = sorted(((math.hypot(items[a]["cx"] - items[b]["cx"], items[a]["cy"] - items[b]["cy"]), b) for b in range(n) if b != a))
    if len(dist) > 1 and dist[1][0] - dist[0][0] >= M / 2:
        qs.append(Question("nearest", f"What is the colour of the object closest to the {desc(items[a])}?",
                           AnswerSpec("choice", items[dist[0][1]]["color"], choices=sorted(c for c in names if c != items[a]["color"])),
                           {"a": a}))
    knobs = dict(n_objects=n, min_margin_px=M, similar_colors=p["similar"], noise_sigma=p["noise"])
    return Scene(img, dict(items=items, palette={c: pool[c] for c in names}), knobs, qs, {})


def spatial_oracle(scene: Scene, q: Question) -> dict:
    items = scene.params["items"]
    pal = {k: tuple(v) for k, v in scene.params["palette"].items()}
    # per-colour tolerance: half the distance to the nearest other palette colour (keeps similar shades apart)
    arr = np.asarray(scene.image)
    pos = {}
    for name, rgb in pal.items():
        others = [np.linalg.norm(np.subtract(rgb, o)) for k, o in pal.items() if k != name] + [np.linalg.norm(np.subtract(rgb, (255, 255, 255)))]
        tol = min(55, min(others) / 2)
        comps = components(color_mask(arr, rgb, tol), min_area=80)
        if len(comps) != 1:
            raise Rejected(f"spatial:{name}-components={len(comps)}")
        x0, y0, x1, y1 = comps[0]["bbox"]
        pos[name] = ((x0 + x1) / 2, (y0 + y1) / 2)
    errs = [math.hypot(pos[it["color"]][0] - it["cx"], pos[it["color"]][1] - it["cy"]) for it in items]
    if max(errs) > 3:
        raise Rejected("spatial:position-mismatch")
    P = [pos[it["color"]] for it in items]
    c = q.check
    M = scene.knobs["min_margin_px"]
    if q.qtype in ("left_of", "above"):
        k = 0 if c["axis"] == "cx" else 1
        dpx = P[c["b"]][k] - P[c["a"]][k]
        if abs(dpx) < M - 3 or (("yes" if dpx > 0 else "no") != q.answer.value):
            raise Rejected("spatial:relation-disagrees")
        margin = abs(dpx)
    elif q.qtype == "extreme":
        k = 0 if c["axis"] == "cx" else 1
        srt = sorted(range(len(P)), key=lambda i: P[i][k], reverse=c["max"])
        if items[srt[0]]["color"] != q.answer.value:
            raise Rejected("spatial:extreme-disagrees")
        margin = abs(P[srt[0]][k] - P[srt[1]][k])
    else:
        a = c["a"]
        ds = sorted((math.hypot(P[a][0] - P[b][0], P[a][1] - P[b][1]), b) for b in range(len(P)) if b != a)
        if items[ds[0][1]]["color"] != q.answer.value:
            raise Rejected("spatial:nearest-disagrees")
        margin = ds[1][0] - ds[0][0]
    return {"objects_located": len(P), "max_position_err_px": round(max(errs), 2), "decisive_margin_px": round(margin, 1)}


register(Family("spatial", "Spatial relations between coloured objects", spatial_scene, spatial_oracle,
                ("left_of", "above", "extreme", "nearest"),
                {"n_objects": "3 / 5 / 7", "min_margin_px": "90 / 45 / 18", "similar_colors": "no / no / light+dark shades",
                 "noise_sigma": "0 / 4 / 8"}))
