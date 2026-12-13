"""Handwriting renderer for the PCB order-dossier eval set.

The ink is drawn as vector strokes: every glyph in GLYPHS is a list of
polylines on a unit box (x 0..0.6, y 0 baseline .. 1 cap height).  No font
file is used anywhere in this module.  Per-point jitter, slant, wobble and
variable pen width imitate a ballpoint note; the result is a PNG that
behaves like a phone photo of a note (paper grain, blur, slight rotation).

This is stroke rendering, NOT a scan of a human hand.  See
evidence/handwriting-ledger.md.
"""
import math
import random

from PIL import Image, ImageDraw, ImageFilter


def _line(*pts):
    return [(float(x), float(y)) for x, y in pts]


def _arc(cx, cy, rx, ry, a0, a1, n=18):
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return pts


GLYPHS = {
    "A": [_line((0, 0), (0.3, 1), (0.6, 0)), _line((0.1, 0.32), (0.5, 0.32))],
    "B": [_line((0, 0), (0, 1)), _line((0, 1), (0.36, 1), (0.5, 0.86), (0.52, 0.7), (0.4, 0.55), (0, 0.53)),
          _line((0, 0.53), (0.4, 0.53), (0.55, 0.38), (0.56, 0.16), (0.42, 0.02), (0, 0))],
    "C": [_arc(0.32, 0.5, 0.32, 0.5, 40, 320)],
    "D": [_line((0, 0), (0, 1)), _line((0, 1), (0.2, 1)) + _arc(0.2, 0.5, 0.4, 0.5, 90, -90) + _line((0.2, 0), (0, 0))],
    "E": [_line((0.5, 1), (0, 1), (0, 0), (0.52, 0)), _line((0, 0.52), (0.4, 0.52))],
    "F": [_line((0.5, 1), (0, 1), (0, 0)), _line((0, 0.55), (0.42, 0.55))],
    "G": [_arc(0.32, 0.5, 0.32, 0.5, 40, 320), _line((0.64, 0.5), (0.36, 0.5)), _line((0.64, 0.5), (0.64, 0.12))],
    "H": [_line((0, 0), (0, 1)), _line((0.56, 0), (0.56, 1)), _line((0, 0.5), (0.56, 0.5))],
    "I": [_line((0.25, 0), (0.25, 1)), _line((0.04, 1), (0.46, 1)), _line((0.04, 0), (0.46, 0))],
    "J": [_line((0.46, 1), (0.46, 0.24), (0.38, 0.06), (0.2, 0.0), (0.04, 0.08))],
    "K": [_line((0, 0), (0, 1)), _line((0.54, 1), (0, 0.4)), _line((0.14, 0.52), (0.56, 0))],
    "L": [_line((0, 1), (0, 0), (0.5, 0))],
    "M": [_line((0, 0), (0.05, 1), (0.3, 0.4), (0.55, 1), (0.6, 0))],
    "N": [_line((0, 0), (0, 1), (0.56, 0), (0.56, 1))],
    "O": [_arc(0.3, 0.5, 0.3, 0.5, 0, 360, 24)],
    "P": [_line((0, 0), (0, 1)) + _line((0.44, 1), (0.44, 1)) , _line((0, 1), (0.4, 1), (0.55, 0.85), (0.55, 0.62), (0.4, 0.48), (0, 0.48))],
    "Q": [_arc(0.3, 0.5, 0.3, 0.5, 0, 360, 24), _line((0.36, 0.22), (0.64, -0.04))],
    "R": [_line((0, 0), (0, 1), (0.4, 1), (0.55, 0.85), (0.55, 0.62), (0.4, 0.48), (0, 0.48)), _line((0.26, 0.48), (0.56, 0))],
    "S": [_line((0.54, 0.86), (0.38, 1), (0.14, 1), (0, 0.84), (0.02, 0.64), (0.18, 0.5), (0.38, 0.5),
               (0.54, 0.36), (0.56, 0.14), (0.4, 0), (0.14, 0), (0, 0.14))],
    "T": [_line((0, 1), (0.6, 1)), _line((0.3, 1), (0.3, 0))],
    "U": [_line((0, 1), (0, 0.24), (0.14, 0.04), (0.42, 0.02), (0.56, 0.2), (0.56, 1))],
    "V": [_line((0, 1), (0.3, 0), (0.6, 1))],
    "W": [_line((0, 1), (0.14, 0), (0.3, 0.55), (0.46, 0), (0.6, 1))],
    "X": [_line((0, 1), (0.58, 0)), _line((0, 0), (0.58, 1))],
    "Y": [_line((0, 1), (0.3, 0.46), (0.6, 1)), _line((0.3, 0.46), (0.3, 0))],
    "Z": [_line((0, 1), (0.58, 1), (0, 0), (0.58, 0))],
    "0": [_arc(0.3, 0.5, 0.28, 0.5, 0, 360, 22), _line((0.16, 0.16), (0.44, 0.84))],
    "1": [_line((0.1, 0.78), (0.3, 1), (0.3, 0)), _line((0.1, 0), (0.5, 0))],
    "2": [_line((0, 0.84), (0.14, 1), (0.4, 1), (0.55, 0.86), (0.56, 0.66), (0.06, 0.02), (0.56, 0.02))],
    "3": [_line((0, 0.9), (0.14, 1), (0.4, 1), (0.55, 0.86), (0.55, 0.66), (0.4, 0.52), (0.16, 0.5)),
          _line((0.16, 0.5), (0.44, 0.48), (0.55, 0.3), (0.55, 0.14), (0.4, 0), (0.14, 0), (0, 0.1))],
    "4": [_line((0.44, 0), (0.44, 1), (0, 0.3), (0.58, 0.3))],
    "5": [_line((0.54, 1), (0.06, 1), (0.03, 0.56), (0.3, 0.61), (0.5, 0.46), (0.56, 0.24), (0.5, 0.07), (0.28, 0), (0.08, 0.02), (0, 0.14))],
    "6": [_arc(0.3, 0.34, 0.28, 0.34, 0, 300), _line((0.02, 0.34), (0.03, 0.6), (0.2, 1), (0.5, 1))],
    "7": [_line((0, 1), (0.56, 1), (0.2, 0))],
    "8": [_arc(0.3, 0.74, 0.24, 0.26, 0, 360, 20), _arc(0.3, 0.28, 0.28, 0.28, 0, 360, 22)],
    "9": [_arc(0.3, 0.66, 0.28, 0.34, 180, 480), _line((0.58, 0.66), (0.56, 0.4), (0.4, 0), (0.1, 0))],
    " ": [],
    ".": [_line((0.3, 0), (0.31, 0.02))],
    ",": [_line((0.32, 0.06), (0.26, -0.12))],
    ":": [_line((0.3, 0.28), (0.31, 0.3)), _line((0.3, 0.62), (0.31, 0.64))],
    "/": [_line((0, -0.04), (0.46, 1.02))],
    "-": [_line((0.08, 0.5), (0.46, 0.5))],
    "+": [_line((0.06, 0.5), (0.5, 0.5)), _line((0.28, 0.28), (0.28, 0.72))],
    "%": [_line((0, 1), (0.46, 0)), _arc(0.12, 0.82, 0.08, 0.1, 0, 360, 12), _arc(0.36, 0.14, 0.08, 0.1, 0, 360, 12)],
    '"': [_line((0.26, 1.0), (0.26, 0.8)), _line((0.42, 1.0), (0.42, 0.8))],
    "(": [_arc(0.46, 0.5, 0.36, 0.62, 120, 240)],
    ")": [_arc(0.14, 0.5, 0.36, 0.62, -60, 60)],
    "#": [_line((0.1, 0.3), (0.5, 0.3)), _line((0.1, 0.7), (0.5, 0.7)),
          _line((0.2, 0.1), (0.16, 0.9)), _line((0.4, 0.1), (0.36, 0.9))],
    "*": [_line((0.28, 0.62), (0.28, 0.96)), _line((0.12, 0.72), (0.44, 0.86)), _line((0.44, 0.72), (0.12, 0.86))],
}


def text_width(text, size, advance=0.86, space_adv=0.62):
    w = 0.0
    for ch in text.upper():
        w += (size * space_adv if ch == " " else size * advance)
    return w


def _ink_points(ch, size, ox, oy, rng, slant, jitter):
    pts_all = []
    strokes = GLYPHS.get(ch)
    if strokes is None:
        strokes = _line((0, 0), (0.5, 1))
    for stroke in strokes:
        pts = []
        for x, y in stroke:
            px = ox + (x + slant * y) * size + rng.gauss(0, jitter)
            py = oy - y * size + rng.gauss(0, jitter)
            pts.append((px, py))
        if len(pts) == 1:
            pts = [pts[0], (pts[0][0] + 0.6, pts[0][1] + 0.4)]
        pts_all.append(pts)
    return pts_all


def render_note(text, path, size=34, seed=0, width=None, pad=(70, 90, 60, 90),
                ink=(26, 46, 128), line_gap=1.85, scale=3, strike=False,
                rotate=-1.4, paper=(250, 249, 244)):
    """Render one or more lines of stroke handwriting into a PNG.

    text may contain newlines.  Returns a dict with the image size and the
    y-band of each line so keys can point at real pixels.
    """
    rng = random.Random(seed)
    lines = [ln for ln in text.split("\n")]
    line_h = size * line_gap
    inner_w = max(text_width(ln, size) for ln in lines) + 40
    left, top, right, bottom = pad
    w = int(width or inner_w + left + right)
    h = int(len(lines) * line_h + top + bottom)

    img = Image.new("RGB", (w * 1, h * 1), paper)
    draw = ImageDraw.Draw(img)

    bands = []
    for i, ln in enumerate(lines):
        oy = top + size + i * line_h
        ox = left + rng.uniform(0, 12)
        rng2 = random.Random(seed * 131 + i)
        pen = 2.9 + rng2.uniform(-0.3, 0.6)
        for ch in ln.upper():
            csize = size * rng2.uniform(0.95, 1.05)
            cdy = rng2.uniform(-1.6, 1.6)
            strokes = _ink_points(ch, csize, ox, oy + cdy, rng2, slant=0.14, jitter=0.45)
            for pts in strokes:
                if len(pts) >= 2:
                    draw.line(pts, fill=ink, width=max(2, int(round(pen + rng2.uniform(-0.4, 0.4)))), joint="curve")
                else:
                    draw.ellipse([pts[0][0] - 1, pts[0][1] - 1, pts[0][0] + 1, pts[0][1] + 1], fill=ink)
            ox += size * (0.62 if ch == " " else 0.86) * rng2.uniform(0.95, 1.05)
        band = (int(left * 0.5), int(oy - size * 1.05), int(ox + 10), int(oy + size * 0.25))
        bands.append({"line": i + 1, "text": ln, "y0": band[1], "y1": band[3], "x0": band[0], "x1": band[2]})
        if strike and i == 0:
            x0, x1 = left - 8, ox + 6
            for dy in (-2.0, 2.4):
                pts = [(x0 + k * (x1 - x0) / 24.0, oy - size * 0.48 + dy + rng.uniform(-1.6, 1.6)) for k in range(25)]
                draw.line(pts, fill=(30, 30, 34), width=2)

    img = img.resize((int(w * 1.0), int(h * 1.0)), Image.LANCZOS)
    # scanned look: paper grain, soft blur, uneven light
    px = img.load()
    for _ in range(int(w * h * 0.004)):
        x = rng.randrange(w)
        y = rng.randrange(h)
        g = rng.randint(-9, 6)
        r, gg, b = px[x, y]
        px[x, y] = (max(0, min(255, r + g)), max(0, min(255, gg + g)), max(0, min(255, b + g)))
    img = img.filter(ImageFilter.GaussianBlur(0.45))
    img = img.rotate(rotate, resample=Image.BICUBIC, expand=True, fillcolor=paper)
    img.save(path, "PNG", optimize=True)
    return {"path": path, "width": img.size[0], "height": img.size[1], "lines": bands}


def ink_image(text, size=24, seed=0, ink=(26, 46, 128)):
    """Render a short stroke-written string on a transparent RGBA canvas."""
    rng = random.Random(seed)
    w = int(text_width(text.upper(), size) + 24)
    h = int(size * 1.9)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    ox, oy = 8, size * 1.25
    col = ink + (255,)
    for ch in text.upper():
        for pts in _ink_points(ch, size, ox, oy, rng, slant=0.14, jitter=0.4):
            if len(pts) >= 2:
                draw.line(pts, fill=col, width=max(2, int(size * 0.09)), joint="curve")
            else:
                draw.ellipse([pts[0][0] - 1, pts[0][1] - 1, pts[0][0] + 1, pts[0][1] + 1], fill=col)
        ox += size * (0.62 if ch == " " else 0.86)
    return img
