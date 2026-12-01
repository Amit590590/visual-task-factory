"""Shared rendering helpers (matplotlib -> exact pixel buffer, colour masks, connected components)."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from scipy import ndimage  # noqa: E402

W, H, DPI = 640, 480, 100

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "svg.hashsalt": "vtf",
        "path.simplify": False,
    }
)


def new_figure(w: int = W, h: int = H):
    fig = plt.figure(figsize=(w / DPI, h / DPI), dpi=DPI)
    return fig


def fig_to_image(fig) -> tuple[Image.Image, np.ndarray]:
    """Rasterise with Agg and return (PIL RGB image, HxWx3 uint8 array). Same pixels the oracle inspects."""
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()
    return Image.fromarray(buf, "RGB"), buf


def disp_to_px(fig, xy) -> tuple[float, float]:
    """Display coords (origin bottom-left) -> image (col,row) coords (origin top-left)."""
    x, y = xy
    return float(x), float(fig.bbox.height - y)


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(c) -> str:
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in c[:3])


def color_mask(arr: np.ndarray, rgb, tol: float) -> np.ndarray:
    d = np.sqrt(((arr.astype(np.int32) - np.array(rgb, dtype=np.int32)) ** 2).sum(-1))
    return d <= tol


def min_pairwise_dist(colors) -> float:
    cs = np.array(colors, dtype=float)
    best = 1e9
    for i in range(len(cs)):
        for j in range(i + 1, len(cs)):
            best = min(best, float(np.linalg.norm(cs[i] - cs[j])))
    return best


def components(mask: np.ndarray, min_area: int = 1):
    """Connected components (8-connectivity) -> list of dicts with area, bbox, centroid, slice mask."""
    lab, n = ndimage.label(mask, structure=np.ones((3, 3)))
    out = []
    if n == 0:
        return out
    objs = ndimage.find_objects(lab)
    for i, sl in enumerate(objs, start=1):
        sub = lab[sl] == i
        area = int(sub.sum())
        if area < min_area:
            continue
        ys, xs = np.nonzero(sub)
        out.append(
            {
                "area": area,
                "bbox": (sl[1].start, sl[0].start, sl[1].stop, sl[0].stop),  # x0,y0,x1,y1
                "centroid": (float(xs.mean() + sl[1].start), float(ys.mean() + sl[0].start)),
                "mask": sub,
            }
        )
    return out
