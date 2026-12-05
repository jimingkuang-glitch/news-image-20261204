#!/usr/bin/env python3
"""THE DAILY WIRE - one-page summary of 4 December 2026 world news.

Pure Python 3 standard library. Draws a 1024x1024 newspaper front page
with a hand-built 5x7 pixel font and writes it as a PNG to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).

No network, no clock, no randomness: two runs are byte-identical.
"""

import binascii
import os
import struct
import zlib

# ---------------------------------------------------------------- font
# 5x7 glyphs, seven rows of five characters each ('#' = ink).

FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "'": (".##..", ".##..", ".#...", ".....", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "%": ("##..#", "##.#.", "....#", "...#.", "..#..", ".#...", "#..##"),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
}

INK = (26, 26, 32)
PAPER = (247, 243, 232)
GREY = (96, 94, 88)
WHITE = (255, 255, 255)

SIZE = 1024


class Page:
    """A tiny RGB raster we paint glyphs and rectangles onto."""

    def __init__(self, width, height, colour):
        self.w = width
        self.h = height
        self.px = bytearray(colour * (width * height))

    def set(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(colour)

    def rect(self, x, y, w, h, colour):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, colour)

    def text(self, x, y, s, scale, colour):
        cx = x
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[" "])
            for row_i, row in enumerate(glyph):
                for col_i, cell in enumerate(row):
                    if cell == "#":
                        self.rect(cx + col_i * scale, y + row_i * scale,
                                  scale, scale, colour)
            cx += 6 * scale
        return cx

    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def centred(self, y, s, scale, colour):
        x = (self.w - self.text_width(s, scale)) // 2
        return self.text(x, y, s, scale, colour)


def wrap(s, scale, max_width):
    """Greedy word wrap against the pixel font's fixed advance."""
    words = s.split()
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if len(trial) * 6 * scale - scale <= max_width:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def png_bytes(page):
    raw = bytearray()
    stride = page.w * 3
    for y in range(page.h):
        raw.append(0)
        raw += page.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", page.w, page.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# ---------------------------------------------------------------- news
# Every story below was reported on 4 December 2026 (see SESSION.md).

STORIES = [
    ("RUSSIA", (142, 47, 50),
     "Blast kills 5 at Sarov nuclear centre",
     "Five staff died when a fire erupted during a serious incident at "
     "Russia's Federal Nuclear Center in Sarov. Officials said radiation "
     "levels stayed normal and blamed the self-detonation of a powder "
     "charge, not a drone attack."),
    ("EUROPE", (39, 76, 119),
     "Kremlin airs fake Burnham-Macron call",
     "Moscow read out a bogus transcript of a purported call between UK "
     "PM Andy Burnham and French President Emmanuel Macron. Paris and "
     "London denounced it as fake, and Russia summoned both ambassadors."),
    ("MIDEAST", (162, 103, 44),
     "Houthi strike kills Syria navy chief",
     "Yemen's Iran-aligned Houthis struck a military base in Saudi "
     "Arabia, killing Syria's navy commander and three other Syrian "
     "military officers, officials told AP."),
    ("ASIA", (47, 110, 84),
     "Papua unrest death toll rises to 62",
     "Police in Indonesia say the death toll from unrest in the Papua "
     "region has risen to 62 after the independence anniversary."),
    ("AMERICAS", (110, 62, 128),
     "Gonzalez returns from exile",
     "Edmundo Gonzalez, widely recognised as the winner of Venezuela's "
     "last presidential election, has returned from exile."),
    ("US POLITICS", (60, 60, 60),
     "Democrats take 260th House seat",
     "Jake Johnson flipped southern Minnesota's Republican-leaning 1st "
     "District, giving Democrats their 260th seat and the party's "
     "largest House majority since 1990."),
]


def draw_story(page, x, y, w, story):
    kicker, colour, headline, body = story
    # coloured spine down the left edge of the card
    page.rect(x, y, 6, 218, colour)
    tx = x + 20
    # kicker tag: filled chip with reversed-out text
    chip_w = page.text_width(kicker, 2) + 16
    page.rect(tx, y, chip_w, 24, colour)
    page.text(tx + 8, y + 5, kicker, 2, WHITE)
    cy = y + 36
    for line in wrap(headline, 3, w - 24):
        page.text(tx, cy, line, 3, INK)
        cy += 27
    # rule in the section colour between headline and body copy
    page.rect(tx, cy + 1, w - 44, 2, colour)
    cy += 9
    for line in wrap(body, 2, w - 24):
        page.text(tx, cy, line, 2, (52, 52, 58))
        cy += 16


def build():
    page = Page(SIZE, SIZE, PAPER)
    margin = 48

    # masthead
    page.centred(30, "GLOBAL EDITION - EST. 2026", 2, GREY)
    page.centred(58, "THE DAILY WIRE", 10, INK)
    page.rect(margin, 148, SIZE - 2 * margin, 4, INK)
    page.rect(margin, 156, SIZE - 2 * margin, 1, INK)
    page.rect(margin, 166, SIZE - 2 * margin, 30, INK)
    page.centred(173, "FRIDAY, 4 DECEMBER 2026", 3, WHITE)
    page.rect(margin, 202, SIZE - 2 * margin, 1, INK)

    # story grid: two columns, three rows
    grid_top = 224
    grid_bottom = 948
    col_gap = 24
    row_gap = 18
    col_w = (SIZE - 2 * margin - col_gap) // 2
    row_h = (grid_bottom - grid_top - 2 * row_gap) // 3
    for i, story in enumerate(STORIES):
        col = i % 2
        row = i // 2
        x = margin + col * (col_w + col_gap)
        y = grid_top + row * (row_h + row_gap)
        draw_story(page, x, y, col_w, story)

    # footer
    page.rect(margin, 962, SIZE - 2 * margin, 1, INK)
    page.centred(972, "SOURCES: REUTERS - AP - BBC - POLITICO", 2, GREY)
    page.centred(992, "ONE PAGE - THE WHOLE DAY", 2, GREY)
    return page


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png_bytes(build()))
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
