#!/usr/bin/env python3
"""Sum up 4 December 2026's world news in one image.

Pure standard-library program: draws a newspaper-style front page with a
stroke font and simple icons into a pixel buffer and writes it as a PNG to
the output directory (MAKEFUN_OUTPUT_DIR, default /output). No network, no
randomness, no clock: two runs write byte-identical files.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- canvas ---

class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, color):
        x, y = round(x), round(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def stamp(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r + r:
                    self.set(cx + dx, cy + dy, color)

    def line(self, x0, y0, x1, y1, color, thick=3):
        x0, y0, x1, y1 = round(x0), round(y0), round(x1), round(y1)
        r = max(0, int(thick) // 2)
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            x = round(x0 + (x1 - x0) * i / steps)
            y = round(y0 + (y1 - y0) * i / steps)
            self.stamp(x, y, r, color)

    def polyline(self, pts, color, thick=3, close=False):
        pts = list(pts)
        if close and len(pts) > 2:
            pts.append(pts[0])
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            self.line(x0, y0, x1, y1, color, thick)

    def rect(self, x, y, w, h, color, fill=False, thick=3):
        x, y, w, h = round(x), round(y), round(w), round(h)
        if fill:
            for yy in range(y, y + h):
                for xx in range(x, x + w):
                    self.set(xx, yy, color)
        else:
            self.polyline([(x, y), (x + w - 1, y), (x + w - 1, y + h - 1),
                           (x, y + h - 1)], color, thick, close=True)

    def circle(self, cx, cy, rad, color, fill=False, thick=3):
        if fill:
            for dy in range(-rad, rad + 1):
                span = int((rad * rad - dy * dy) ** 0.5)
                for dx in range(-span, span + 1):
                    self.set(cx + dx, cy + dy, color)
        else:
            for a in range(0, 360, 2):
                import math
                x = round(cx + rad * math.cos(math.radians(a)))
                y = round(cy + rad * math.sin(math.radians(a)))
                self.stamp(x, y, max(0, thick // 2), color)

    def polygon(self, pts, color):
        pts = [(round(px), round(py)) for px, py in pts]
        ys = [p[1] for p in pts]
        for yy in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for xx in range(round(xs[i]), round(xs[i + 1]) + 1):
                    self.set(xx, yy, color)

    def png_bytes(self):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]

        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))

# ------------------------------------------------------------ stroke font ---
# Glyphs live on a 6 x 8 grid (x right, y down, 0 = top). Each glyph is a
# list of strokes; each stroke is a polyline of (x, y) points.

GLYPHS = {
    "A": [[(0, 8), (3, 0), (6, 8)], [(1.3, 5.2), (4.7, 5.2)]],
    "B": [[(0, 0), (0, 8)], [(0, 0), (3.2, 0), (4.6, 1.2), (4.6, 2.8), (3.2, 4), (0, 4)],
          [(0, 4), (3.6, 4), (5, 5.4), (5, 6.8), (3.6, 8), (0, 8)]],
    "C": [[(5.6, 1.6), (4.2, 0.4), (2.2, 0), (0.6, 1.6), (0, 4), (0.6, 6.4),
           (2.2, 8), (4.2, 7.6), (5.6, 6.4)]],
    "D": [[(0, 0), (0, 8)], [(0, 0), (3, 0), (5, 1.8), (5.8, 4), (5, 6.2), (3, 8), (0, 8)]],
    "E": [[(5.4, 0), (0, 0), (0, 8), (5.4, 8)], [(0, 4), (4.2, 4)]],
    "F": [[(5.4, 0), (0, 0), (0, 8)], [(0, 4), (4.2, 4)]],
    "G": [[(5.6, 1.6), (4.2, 0.4), (2.2, 0), (0.6, 1.6), (0, 4), (0.6, 6.4),
           (2.2, 8), (4.4, 7.8), (6, 6.6), (6, 4.6), (3.8, 4.6)]],
    "H": [[(0, 0), (0, 8)], [(6, 0), (6, 8)], [(0, 4), (6, 4)]],
    "I": [[(3, 0), (3, 8)], [(1.2, 0), (4.8, 0)], [(1.2, 8), (4.8, 8)]],
    "J": [[(6, 0), (6, 6.4), (4.8, 7.8), (2.6, 8), (0.8, 7), (0.4, 5.4)]],
    "K": [[(0, 0), (0, 8)], [(5.8, 0), (0.6, 4.6)], [(1.8, 3.4), (6, 8)]],
    "L": [[(0, 0), (0, 8), (5.4, 8)]],
    "M": [[(0, 8), (0, 0), (3, 3.4), (6, 0), (6, 8)]],
    "N": [[(0, 8), (0, 0), (6, 8), (6, 0)]],
    "O": [[(2, 0), (4, 0), (5.6, 1.6), (6, 4), (5.6, 6.4), (4, 8), (2, 8),
           (0.4, 6.4), (0, 4), (0.4, 1.6), (2, 0)]],
    "P": [[(0, 8), (0, 0), (3.4, 0), (5, 1.4), (5, 3), (3.4, 4.4), (0, 4.4)]],
    "Q": [[(2, 0), (4, 0), (5.6, 1.6), (6, 4), (5.6, 6.4), (4, 8), (2, 8),
           (0.4, 6.4), (0, 4), (0.4, 1.6), (2, 0)], [(3.6, 5.6), (6, 8)]],
    "R": [[(0, 8), (0, 0), (3.4, 0), (5, 1.4), (5, 3), (3.4, 4.4), (0, 4.4)],
          [(2.8, 4.4), (6, 8)]],
    "S": [[(5.6, 1.4), (4, 0.2), (1.8, 0.2), (0.4, 1.4), (0.6, 3), (2, 3.8),
           (4.2, 4.6), (5.6, 5.6), (5.4, 7), (4, 8), (1.6, 7.9), (0.2, 6.8)]],
    "T": [[(0, 0), (6, 0)], [(3, 0), (3, 8)]],
    "U": [[(0, 0), (0, 6.2), (1.2, 7.6), (3, 8), (4.8, 7.6), (6, 6.2), (6, 0)]],
    "V": [[(0, 0), (3, 8), (6, 0)]],
    "W": [[(0, 0), (1.2, 8), (3, 3.6), (4.8, 8), (6, 0)]],
    "X": [[(0, 0), (6, 8)], [(6, 0), (0, 8)]],
    "Y": [[(0, 0), (3, 3.6), (6, 0)], [(3, 3.6), (3, 8)]],
    "Z": [[(0, 0), (6, 0), (0, 8), (6, 8)]],
    "0": [[(1.8, 0), (4.2, 0), (5.6, 1.8), (5.6, 6.2), (4.2, 8), (1.8, 8),
           (0.4, 6.2), (0.4, 1.8), (1.8, 0)]],
    "1": [[(1.4, 1.6), (3.4, 0), (3.4, 8)], [(1.4, 8), (4.6, 8)]],
    "2": [[(0.6, 1.6), (1.8, 0.3), (4, 0.2), (5.4, 1.6), (5.2, 3.2), (0, 8), (5.6, 8)]],
    "3": [[(0.6, 1.2), (2, 0.2), (4, 0.3), (5.2, 1.6), (4.6, 3.2), (3, 4)],
          [(3, 4), (4.4, 4.2), (5.4, 5.6), (5, 7.2), (3.6, 8), (1.4, 7.6), (0.4, 6.6)]],
    "4": [[(3.8, 8), (3.8, 0), (0, 5.6), (6, 5.6)]],
    "5": [[(5.4, 0), (0.6, 0), (0.4, 3.8), (2.6, 3.4), (4.4, 3.8), (5.4, 5.4),
           (4.8, 7.2), (3, 8), (1, 7.6), (0.2, 6.6)]],
    "6": [[(5.2, 1.4), (3.8, 0.3), (1.8, 0.6), (0.6, 2.4), (0.2, 5), (1, 7.2),
           (2.8, 8), (4.6, 7.4), (5.4, 5.8), (4.8, 4.2), (3, 3.8), (1, 4.6)]],
    "7": [[(0, 0), (6, 0), (2.6, 8)]],
    "8": [[(1.8, 0.5), (4.2, 0.5), (5, 2), (4, 3.6), (2, 3.6), (1, 2), (1.8, 0.5)],
          [(2, 3.6), (4, 3.6), (5.2, 5.4), (4.6, 7.4), (3, 8), (1.4, 7.4), (0.8, 5.4), (2, 3.6)]],
    "9": [[(0.8, 6.6), (2.2, 7.7), (4.2, 7.4), (5.4, 5.6), (5.8, 3), (5, 0.8),
           (3.2, 0), (1.4, 0.6), (0.6, 2.2), (1.2, 3.8), (3, 4.2), (5, 3.4)]],
    ".": [[(3, 7.4), (3, 7.9)]],
    ",": [[(3.2, 6.6), (2.6, 8)]],
    ":": [[(3, 2), (3, 2.5)], [(3, 6), (3, 6.5)]],
    "'": [[(3, 0), (2.6, 1.8)]],
    "-": [[(1, 4), (5, 4)]],
    "+": [[(3, 1.8), (3, 6.2)], [(1, 4), (5, 4)]],
    "/": [[(1, 8), (5.4, 0)]],
    "(": [[(4.6, 0.4), (2.4, 2.4), (1.8, 4), (2.4, 5.6), (4.6, 7.6)]],
    ")": [[(1.4, 0.4), (3.6, 2.4), (4.2, 4), (3.6, 5.6), (1.4, 7.6)]],
}

ADV = 7.2  # glyph advance in grid units


def text_width(s, size):
    return len(s) * ADV * (size / 8.0)


def draw_text(cv, x, y, s, size, color, thick=None, align="left"):
    unit = size / 8.0
    if thick is None:
        thick = max(2, round(unit * 1.05))
    w = text_width(s, size)
    if align == "center":
        x = round(x - w / 2)
    elif align == "right":
        x = round(x - w)
    cx = x
    for ch in s.upper():
        if ch != " ":
            for stroke in GLYPHS.get(ch, []):
                pts = [(round(cx + gx * unit), round(y + gy * unit))
                       for gx, gy in stroke]
                cv.polyline(pts, color, thick)
        cx += ADV * unit
    return w


def wrap(s, size, max_w):
    words, lines, cur = s.split(), [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if text_width(trial, size) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines

# ----------------------------------------------------------------- icons ---
# Each icon draws inside the box (x, y, s) with ink colour c.

def icon_blast(cv, x, y, s, c):
    u = s / 24
    cx, cy = x + 12 * u, y + 12 * u
    cv.circle(cx, cy, round(3.4 * u), c, fill=True)
    import math
    for k in range(8):
        a = math.radians(k * 45)
        cv.line(cx + 4.6 * u * math.cos(a), cy + 4.6 * u * math.sin(a),
                cx + 10 * u * math.cos(a), cy + 10 * u * math.sin(a),
                c, round(u * 1.8))
    cv.line(x + 2 * u, y + 21 * u, x + 22 * u, y + 21 * u, c, round(u * 1.2))

def icon_tanker(cv, x, y, s, c):
    u = s / 24
    cv.polygon([(x + 2 * u, y + 13 * u), (x + 22 * u, y + 13 * u),
                (x + 19 * u, y + 18 * u), (x + 5 * u, y + 18 * u)], c)
    cv.rect(x + 15 * u, y + 8 * u, 5 * u, 5 * u, c, fill=True)
    cv.rect(x + 4 * u, y + 10 * u, 9 * u, 3 * u, c, fill=True)
    for i, wx in enumerate((1, 7, 13, 19)):
        pts = [(x + (wx + k) * u, y + (21.4 + (0.9 if k % 2 else -0.9)) * u)
               for k in range(5)]
        cv.polyline(pts, c, round(u * 1.3))

def icon_waves(cv, x, y, s, c):
    u = s / 24
    t = round(u * 1.6)
    # small house above three flood waves
    cv.polyline([(x + 7 * u, y + 9 * u), (x + 12 * u, y + 4 * u),
                 (x + 17 * u, y + 9 * u)], c, t)
    cv.rect(x + 8.6 * u, y + 9 * u, 6.8 * u, 4.6 * u, c, thick=t)
    for wy in (15.5, 18.8, 22):
        pts = []
        for k in range(9):
            pts.append((x + (2 + k * 2.5) * u,
                        y + (wy + (0.9 if k % 2 else -0.9)) * u))
        cv.polyline(pts, c, round(u * 1.3))

def icon_ballot(cv, x, y, s, c):
    u = s / 24
    cv.rect(x + 3 * u, y + 10 * u, 18 * u, 11 * u, c, thick=round(u * 1.6))
    cv.line(x + 7 * u, y + 13 * u, x + 17 * u, y + 13 * u, c, round(u * 2.2))
    cv.rect(x + 8 * u, y + 1 * u, 8 * u, 10 * u, c, thick=round(u * 1.4))
    cv.polyline([(x + 10 * u, y + 7 * u), (x + 11.6 * u, y + 8.6 * u),
                 (x + 14.4 * u, y + 4.4 * u)], c, round(u * 1.6))

def icon_gavel(cv, x, y, s, c):
    u = s / 24
    t = round(u * 1.8)
    # gavel head (tilted bar) + handle + sounding block
    cv.polygon([(x + 5 * u, y + 3 * u), (x + 19 * u, y + 9 * u),
                (x + 17.4 * u, y + 13.4 * u), (x + 3.4 * u, y + 7.4 * u)], c)
    cv.line(x + 11 * u, y + 11 * u, x + 5 * u, y + 20 * u, c, t)
    cv.rect(x + 13 * u, y + 19 * u, 9 * u, 2.6 * u, c, fill=True)

def icon_rocket(cv, x, y, s, c):
    u = s / 24
    cv.polygon([(x + 12 * u, y + 1 * u), (x + 16 * u, y + 6 * u),
                (x + 16 * u, y + 14 * u), (x + 8 * u, y + 14 * u),
                (x + 8 * u, y + 6 * u)], c)
    cv.circle(x + 12 * u, y + 8.4 * u, round(2 * u), (247, 243, 234), fill=True)
    cv.polygon([(x + 8 * u, y + 12 * u), (x + 4.6 * u, y + 17 * u),
                (x + 8 * u, y + 16 * u)], c)
    cv.polygon([(x + 16 * u, y + 12 * u), (x + 19.4 * u, y + 17 * u),
                (x + 16 * u, y + 16 * u)], c)
    cv.polygon([(x + 12 * u, y + 17.6 * u), (x + 10.2 * u, y + 20.4 * u),
                (x + 12 * u, y + 22.6 * u), (x + 13.8 * u, y + 20.4 * u)],
               (192, 57, 43))


def icon_flag(cv, x, y, s, c):
    u = s / 24
    cv.line(x + 5 * u, y + 2 * u, x + 5 * u, y + 22 * u, c, round(u * 1.8))
    cv.polygon([(x + 5 * u, y + 2 * u), (x + 21 * u, y + 6.5 * u),
                (x + 5 * u, y + 11 * u)], c)

def icon_pin(cv, x, y, s, c):
    u = s / 24
    cv.circle(x + 12 * u, y + 9 * u, round(6.4 * u), c, fill=True)
    cv.circle(x + 12 * u, y + 9 * u, round(2.4 * u), (247, 243, 234), fill=True)
    cv.polygon([(x + 6.4 * u, y + 12.6 * u), (x + 17.6 * u, y + 12.6 * u),
                (x + 12 * u, y + 22 * u)], c)

# ----------------------------------------------------------------- page ----

INK = (26, 26, 46)
PAPER = (247, 243, 234)
RED = (178, 34, 52)
BLUE = (30, 74, 140)
GRAY = (90, 90, 100)

STORIES = [
    ("EUROPE / SECURITY", "BLAST KILLS 5 AT RUSSIAN NUCLEAR CENTRE",
     "FIRE AT THE SAROV WEAPONS RESEARCH CENTRE. OFFICIALS SAY NO RADIATION LEAKED.",
     (238, 226, 214), icon_blast),
    ("EUROPE / DIPLOMACY", "KREMLIN'S FAKE CALL TRANSCRIPT",
     "BOGUS BURNHAM-MACRON CALL READ OUT. LONDON AND PARIS CALL IT A FAKE.",
     (232, 234, 240), icon_ballot),
    ("MIDDLE EAST", "HOUTHI STRIKE KILLS SYRIAN NAVY CHIEF",
     "ATTACK ON A SAUDI BASE ALSO KILLED THREE OTHER SYRIAN OFFICERS.",
     (250, 232, 214), icon_rocket),
    ("ASIA / UNREST", "PAPUA UNREST DEATH TOLL RISES TO 62",
     "POLICE SAY 62 KILLED AFTER THE INDEPENDENCE ANNIVERSARY UNREST.",
     (226, 238, 228), icon_flag),
    ("AMERICAS", "GONZALEZ RETURNS FROM EXILE",
     "VENEZUELA'S RECOGNISED ELECTION WINNER IS BACK AFTER EXILE.",
     (234, 228, 244), icon_pin),
    ("UNITED STATES", "DEMOCRATS TAKE 260TH HOUSE SEAT",
     "MINNESOTA FLIP GIVES THE PARTY ITS BIGGEST HOUSE MAJORITY SINCE 1990.",
     (222, 234, 246), icon_gavel),
]



def build():
    cv = Canvas(W, H, PAPER)

    # Masthead
    cv.rect(0, 10, W, 5, RED, fill=True)
    draw_text(cv, W // 2, 30, "THE WORLD IN ONE PICTURE", 25, INK, align="center")
    draw_text(cv, W // 2, 66, "FRIDAY 4 DECEMBER 2026", 47, RED, align="center")
    draw_text(cv, W // 2, 128, "THE DAY'S BIGGEST STORIES, AS REPORTED ON THE DAY",
              17, GRAY, align="center")
    cv.rect(0, 156, W, 3, INK, fill=True)

    # Story grid: 2 columns x 3 rows
    mx, gap, top, foot = 22, 12, 170, 972
    col_w = (W - 2 * mx - gap) // 2
    row_h = (foot - top - 2 * gap) // 3
    for i, (tag, head, body, tint, icon) in enumerate(STORIES):
        r, c = divmod(i, 2)
        x = mx + c * (col_w + gap)
        y = top + r * (row_h + gap)
        cv.rect(x, y, col_w, row_h, (255, 255, 255), fill=True)
        cv.rect(x, y, col_w, row_h, INK, thick=3)
        cv.rect(x + 3, y + 3, 104, row_h - 6, tint, fill=True)
        icon(cv, x + 12, y + row_h // 2 - 42, 84, INK)
        tx = x + 124
        tw = col_w - 124 - 14
        draw_text(cv, tx, y + 14, tag, 14, RED)
        ly = y + 36
        for ln in wrap(head, 25, tw):
            draw_text(cv, tx, ly, ln, 25, INK)
            ly += 31
        ly += 2
        for ln in wrap(body, 16, tw):
            draw_text(cv, tx, ly, ln, 16, (52, 52, 66))
            ly += 20

    # Footer
    cv.rect(0, 984, W, 3, INK, fill=True)
    draw_text(cv, W // 2, 996,
              "ALL STORIES REPORTED ON 4 DECEMBER 2026 - SOURCES: REUTERS, BBC, AP, POLITICO",
              11, GRAY, align="center")
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(build().png_bytes())
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
