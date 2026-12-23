#!/usr/bin/env python3
"""Rebuild print-ready Tenuta Don Lucio SVG logos from the original raster mark.

The tree, wordmark, and tagline are traced from tenuta-don-lucio-logo.png so the
evolved files keep the original olive tree, hollow trunk, roots, and lettering.
Strokes are opened up just enough for bottle printing and foil. A second mark,
with filled leaves, is reserved for favicon and other very small uses.

Requires: potrace, Pillow, fontTools, numpy.
"""

from __future__ import annotations

import re
import subprocess
import tempfile
from collections import deque
from pathlib import Path

import numpy as np
from fontTools.misc.transform import Transform
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "brand" / "logo"
SRC_PNG = ROOT / "tenuta-don-lucio-logo.png"
FONT_DIR = ROOT / "assets" / "fonts"

INK = "#1B1814"
CREAM = "#F3EEE4"
GOLD = "#C6A04A"
TONES = {"ink": INK, "cream": CREAM, "gold": GOLD}

_font_cache: dict[tuple[str, int], TTFont] = {}


def load_mask() -> np.ndarray:
    im = Image.open(SRC_PNG).convert("RGB")
    arr = np.array(im)
    return (arr[:, :, 0] > 90).astype(np.uint8) * 255


def tight_crop(mask: np.ndarray, pad: int = 16) -> np.ndarray:
    ys, xs = np.where(mask > 0)
    y0 = max(int(ys.min()) - pad, 0)
    x0 = max(int(xs.min()) - pad, 0)
    y1 = min(int(ys.max()) + pad + 1, mask.shape[0])
    x1 = min(int(xs.max()) + pad + 1, mask.shape[1])
    return mask[y0:y1, x0:x1]


def dilate(mask: np.ndarray, radius: int) -> np.ndarray:
    if radius <= 0:
        return mask
    img = Image.fromarray(mask).filter(ImageFilter.MaxFilter(radius * 2 + 1))
    return np.array(img)


def fill_canopy_holes(mask: np.ndarray, canopy_ratio: float = 0.52) -> np.ndarray:
    """Fill leaf interiors in the canopy. Keep the trunk hollow open."""
    h, w = mask.shape
    bg = mask < 90
    vis = np.zeros_like(bg, dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        if bg[0, x]:
            q.append((0, x))
            vis[0, x] = True
        if bg[h - 1, x]:
            q.append((h - 1, x))
            vis[h - 1, x] = True
    for y in range(h):
        if bg[y, 0]:
            q.append((y, 0))
            vis[y, 0] = True
        if bg[y, w - 1]:
            q.append((y, w - 1))
            vis[y, w - 1] = True
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and bg[ny, nx] and not vis[ny, nx]:
                vis[ny, nx] = True
                q.append((ny, nx))
    holes = bg & ~vis
    seen = np.zeros_like(holes, dtype=bool)
    out = mask.copy()
    ys, xs = np.where(holes)
    for y, x in zip(ys.tolist(), xs.tolist()):
        if seen[y, x]:
            continue
        q = deque([(y, x)])
        seen[y, x] = True
        pts = [(y, x)]
        while q:
            cy, cx = q.popleft()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < h and 0 <= nx < w and holes[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
                    pts.append((ny, nx))
        cy = sum(p[0] for p in pts) / len(pts)
        if cy < canopy_ratio * h and len(pts) > 40:
            for py, px in pts:
                out[py, px] = 255
    return out


def trace_mask(mask: np.ndarray, turdsize: int = 8) -> tuple[str, float, float]:
    img = Image.fromarray(mask).filter(ImageFilter.GaussianBlur(0.55))
    arr = np.array(img)
    bw = np.where(arr > 90, 0, 255).astype(np.uint8)
    with tempfile.TemporaryDirectory() as tmp:
        pbm = Path(tmp) / "in.pbm"
        svg = Path(tmp) / "out.svg"
        Image.fromarray(bw).save(pbm)
        subprocess.check_call(
            [
                "potrace",
                str(pbm),
                "-s",
                "-o",
                str(svg),
                "--turdsize",
                str(turdsize),
                "--alphamax",
                "1.0",
                "--opttolerance",
                "0.2",
            ]
        )
        text = svg.read_text(encoding="utf-8")
    vb = re.search(r'viewBox="0 0 ([0-9.]+) ([0-9.]+)"', text)
    if not vb:
        raise RuntimeError("potrace SVG missing viewBox")
    width, height = float(vb.group(1)), float(vb.group(2))
    paths = re.findall(r'<path d="([^"]+)"', text)
    if not paths:
        raise RuntimeError("potrace SVG missing path")
    transform = re.search(r'<g transform="([^"]+)"', text)
    tf = transform.group(1) if transform else f"translate(0,{height}) scale(0.1,-0.1)"
    inner = "".join(f'<path d="{d}"/>' for d in paths)
    group = f'<g transform="{tf}">{inner}</g>'
    return group, width, height


def place(group: str, src_w: float, src_h: float, x: float, y: float, dest_w: float) -> tuple[str, float]:
    scale = dest_w / src_w
    dest_h = src_h * scale
    wrapped = f'<g transform="translate({x:.2f} {y:.2f}) scale({scale:.5f})">{group}</g>'
    return wrapped, dest_h


def svg_doc(view_box: str, body: str, title: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view_box}" role="img" aria-labelledby="title">\n'
        f'  <title id="title">{title}</title>\n'
        f"  {body}\n"
        "</svg>\n"
    )


def write(name: str, content: str) -> None:
    path = OUT / name
    path.write_text(content, encoding="utf-8")
    print("wrote", path.relative_to(ROOT))


def load_font(name: str, weight: int) -> TTFont:
    key = (name, weight)
    if key not in _font_cache:
        font = TTFont(FONT_DIR / name)
        if "fvar" in font:
            font = instantiateVariableFont(font, {"wght": weight}, inplace=False)
        _font_cache[key] = font
    return _font_cache[key]


def text_paths(
    text: str,
    font_name: str,
    weight: int,
    size: float,
    tracking: float = 0.0,
    x: float = 0.0,
    y: float = 0.0,
    anchor: str = "middle",
) -> tuple[str, float]:
    font = load_font(font_name, weight)
    glyph_set = font.getGlyphSet()
    cmap = font.getBestCmap()
    units = font["head"].unitsPerEm
    scale = size / units
    hmtx = font["hmtx"]
    glyphs, advances = [], []
    for ch in text:
        gname = cmap.get(ord(ch), ".notdef")
        glyphs.append(gname)
        advances.append(hmtx[gname][0] * scale)
    tracking_px = tracking * size
    total = sum(advances) + tracking_px * max(len(text) - 1, 0)
    if anchor == "middle":
        cursor = x - total / 2
    elif anchor == "end":
        cursor = x - total
    else:
        cursor = x
    parts: list[str] = []
    for gname, adv in zip(glyphs, advances):
        pen = SVGPathPen(glyph_set)
        transform = Transform(scale, 0, 0, -scale, cursor, y)
        glyph_set[gname].draw(TransformPen(pen, transform))
        d = pen.getCommands()
        if d:
            parts.append(d)
        cursor += adv + tracking_px
    return " ".join(parts), total


def ring_path(cx: float, cy: float, outer: float, inner: float) -> str:
    return (
        f"M {cx - outer:.2f} {cy:.2f} "
        f"A {outer:.2f} {outer:.2f} 0 1 0 {cx + outer:.2f} {cy:.2f} "
        f"A {outer:.2f} {outer:.2f} 0 1 0 {cx - outer:.2f} {cy:.2f} Z "
        f"M {cx - inner:.2f} {cy:.2f} "
        f"A {inner:.2f} {inner:.2f} 0 1 1 {cx + inner:.2f} {cy:.2f} "
        f"A {inner:.2f} {inner:.2f} 0 1 1 {cx - inner:.2f} {cy:.2f} Z"
    )


class Art:
    def __init__(self) -> None:
        mask = load_mask()
        tree = tight_crop(mask[60:1280, 1000:2100], pad=18)
        word = tight_crop(mask[1480:1760, 60:3120], pad=10)
        tag = tight_crop(mask[1968:2048, 360:2820], pad=10)

        primary = dilate(tree, 2)
        small = fill_canopy_holes(dilate(tree, 3))
        tag = dilate(tag, 2)

        self.tree_g, self.tree_w, self.tree_h = trace_mask(primary)
        self.small_g, self.small_w, self.small_h = trace_mask(small)
        self.word_g, self.word_w, self.word_h = trace_mask(word, turdsize=4)
        self.tag_g, self.tag_w, self.tag_h = trace_mask(tag, turdsize=3)


def colored(group: str, fill: str) -> str:
    return f'<g fill="{fill}" stroke="none">{group}</g>'


def mark_svg(art: Art, fill: str, title: str, small: bool = False) -> str:
    group = art.small_g if small else art.tree_g
    w = art.small_w if small else art.tree_w
    h = art.small_h if small else art.tree_h
    placed, _ = place(group, w, h, 12, 10, 216)
    body = colored(placed, fill)
    return svg_doc(f"0 0 240 {10 + h * (216 / w) + 12:.1f}", body, title)


def wordmark_svg(art: Art, fill: str, title: str) -> str:
    word, wh = place(art.word_g, art.word_w, art.word_h, 24, 18, 672)
    tag_w = 560
    tag, th = place(art.tag_g, art.tag_w, art.tag_h, (720 - tag_w) / 2, 18 + wh + 22, tag_w)
    height = 18 + wh + 22 + th + 18
    body = colored(word, fill) + "\n  " + colored(tag, fill)
    return svg_doc(f"0 0 720 {height:.1f}", body, title)


def stacked_svg(art: Art, fill: str, title: str) -> str:
    tree_w = 250
    tree, th = place(art.tree_g, art.tree_w, art.tree_h, (520 - tree_w) / 2, 16, tree_w)
    word_w = 468
    word, wh = place(art.word_g, art.word_w, art.word_h, (520 - word_w) / 2, 16 + th + 28, word_w)
    tag_w = 468
    tag, tag_h = place(art.tag_g, art.tag_w, art.tag_h, (520 - tag_w) / 2, 16 + th + 28 + wh + 18, tag_w)
    height = 16 + th + 28 + wh + 16 + tag_h + 20
    body = "\n  ".join([colored(tree, fill), colored(word, fill), colored(tag, fill)])
    return svg_doc(f"0 0 520 {height:.1f}", body, title)


def horizontal_svg(art: Art, fill: str, title: str) -> str:
    mark_h = 92
    mark_w = art.small_w * (mark_h / art.small_h)
    mark, _ = place(art.small_g, art.small_w, art.small_h, 8, 10, mark_w)
    word_w = 340
    word, wh = place(art.word_g, art.word_w, art.word_h, 8 + mark_w + 16, 28, word_w)
    tag_w = 300
    tag, _ = place(art.tag_g, art.tag_w, art.tag_h, 8 + mark_w + 16, 28 + wh + 10, tag_w)
    width = 8 + mark_w + 16 + word_w + 16
    body = "\n  ".join([colored(mark, fill), colored(word, fill), colored(tag, fill)])
    return svg_doc(f"0 0 {width:.1f} 112", body, title)


def bottle_svg(art: Art, fill: str, title: str) -> str:
    # Wider secondary type than the original raster, so a Marasca front label
    # can carry the tagline and origin lines without hairline lettering.
    canvas = 640
    tree_w = 268
    tree, th = place(art.tree_g, art.tree_w, art.tree_h, (canvas - tree_w) / 2, 22, tree_w)
    word_w = 560
    y = 22 + th + 30
    word, wh = place(art.word_g, art.word_w, art.word_h, (canvas - word_w) / 2, y, word_w)
    y = y + wh + 18
    tag_w = 596
    tag, tag_h = place(art.tag_g, art.tag_w, art.tag_h, (canvas - tag_w) / 2, y, tag_w)
    y = y + tag_h + 28
    oil_d, oil_w = text_paths(
        "OLIO EXTRAVERGINE DI OLIVA", "Outfit.ttf", 520, 26, tracking=0.16, x=canvas / 2, y=y + 24
    )
    cultivar_d, cultivar_w = text_paths(
        "OGLIAROLA · CELLINA · LECCINO", "Outfit.ttf", 520, 22, tracking=0.12, x=canvas / 2, y=y + 56
    )
    place_d, place_w = text_paths(
        "CISTERNINO  ·  VALLE D'ITRIA", "Outfit.ttf", 500, 22, tracking=0.14, x=canvas / 2, y=y + 86
    )
    if max(oil_w, cultivar_w, place_w) > canvas - 48:
        raise RuntimeError(f"bottle subtitle overflow: {oil_w:.1f}, {cultivar_w:.1f}, {place_w:.1f}")
    height = y + 112
    body = "\n  ".join(
        [
            colored(tree, fill),
            colored(word, fill),
            colored(tag, fill),
            f'<path fill="{fill}" d="{oil_d}"/>',
            f'<path fill="{fill}" d="{cultivar_d}"/>',
            f'<path fill="{fill}" d="{place_d}"/>',
        ]
    )
    return svg_doc(f"0 0 {canvas} {height:.1f}", body, title)


def seal_svg(art: Art, fill: str, title: str) -> str:
    tree_w = 126
    name_w = 186
    gap = 12
    tree_h = tree_w * art.tree_h / art.tree_w
    name_h = name_w * art.word_h / art.word_w
    total_h = tree_h + gap + name_h
    top = (320 - total_h) / 2 - 2
    tree, th = place(art.tree_g, art.tree_w, art.tree_h, (320 - tree_w) / 2, top, tree_w)
    name, _ = place(art.word_g, art.word_w, art.word_h, (320 - name_w) / 2, top + th + gap, name_w)
    # One substantial ring, no hairline. Name stays inside the ring.
    ring = ring_path(160, 160, 148, 136)
    body = "\n  ".join(
        [
            f'<path fill="{fill}" fill-rule="evenodd" d="{ring}"/>',
            colored(tree, fill),
            colored(name, fill),
        ]
    )
    return svg_doc("0 0 320 320", body, title)


def favicon_svg(art: Art) -> str:
    mark_h = 46
    mark_w = art.small_w * (mark_h / art.small_h)
    mark, _ = place(art.small_g, art.small_w, art.small_h, (64 - mark_w) / 2, 9, mark_w)
    body = (
        f'<rect width="64" height="64" rx="12" fill="{INK}"/>\n'
        f"  {colored(mark, GOLD)}"
    )
    return svg_doc("0 0 64 64", body, "Tenuta Don Lucio")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    art = Art()
    for tone, fill in TONES.items():
        write(f"mark-{tone}.svg", mark_svg(art, fill, f"Tenuta Don Lucio mark, {tone}"))
        write(f"mark-small-{tone}.svg", mark_svg(art, fill, f"Tenuta Don Lucio small mark, {tone}", small=True))
        write(f"wordmark-{tone}.svg", wordmark_svg(art, fill, f"Tenuta Don Lucio wordmark, {tone}"))
        write(f"lockup-stacked-{tone}.svg", stacked_svg(art, fill, f"Tenuta Don Lucio stacked lockup, {tone}"))
        write(f"lockup-horizontal-{tone}.svg", horizontal_svg(art, fill, f"Tenuta Don Lucio horizontal lockup, {tone}"))
        write(f"lockup-bottle-{tone}.svg", bottle_svg(art, fill, f"Tenuta Don Lucio bottle lockup, {tone}"))
        write(f"seal-{tone}.svg", seal_svg(art, fill, f"Tenuta Don Lucio seal, {tone}"))
    write("favicon.svg", favicon_svg(art))


if __name__ == "__main__":
    main()
