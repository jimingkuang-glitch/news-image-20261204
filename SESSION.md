# SESSION.md — news-image-20261204

Bounty: make.fun "Sum up 4 December's world news in one image" ($100, 50 places).
Deadline: 2026-12-06 00:00 UTC (2026-12-06 08:00 CST).
Official page: https://make.fun/bounty/news-image-20261204

## News used (all verified 2026-12-05 against reporting of 4 December 2026)

1. **Blast kills 5 at Russia's Sarov nuclear centre** — Five staff at the Russian
   Federal Nuclear Center in Sarov died when a fire erupted during an unspecified
   serious incident; officials said radiation levels are normal, no threat to the
   public, and the cause was the self-detonation of a powder charge, not a drone
   attack. Sources: Reuters, BBC, via Just Security "Early Edition: December 4,
   2026" (https://www.justsecurity.org/166927/early-edition-december-4-2026/).
2. **Kremlin's fake Burnham–Macron transcript** — The Kremlin read out a bogus
   transcript of a purported call between UK PM Andy Burnham and French President
   Emmanuel Macron; denounced as fake by the French president's office and a UK
   government spokesperson; Russia summoned the UK and French ambassadors.
   Sources: Politico, AP, via the same Just Security Early Edition.
3. **Houthi strike kills Syria's navy commander** — Yemen's Iran-aligned Houthis
   struck a military base in Saudi Arabia, killing Syria's navy commander and
   three other Syrian military officers, officials told AP. Source: AP, via the
   same Just Security Early Edition.
4. **Papua unrest death toll rises to 62** — Police in Indonesia say the death toll
   from unrest in Indonesia's Papua region has risen to 62 after the independence
   anniversary. Source: AP (4 Dec 2026 world news roundup).
5. **Gonzalez returns from exile** — Edmundo González, widely recognized as the
   winner of Venezuela's last presidential election, has returned from exile.
   Source: AP (4 Dec 2026 world news roundup).
6. **Democrats take 260th House seat** — The Democrats gained their 260th seat in
   the House after Jake Johnson flipped southern Minnesota's Republican-leaning
   1st District, giving the party its largest House majority since 1990. Source:
   AP, via Just Security Early Edition.

No story was invented. All six stories were reported on 4 December 2026.

## Build

Pure Python 3 standard library only (`main.py`): a hand-built 5x7 pixel
font on an RGB raster draws a 1024x1024 newspaper front page ("THE DAILY
WIRE": masthead, date bar, 2 columns x 3 story cards with colour-coded
section kickers) and writes `entry.png` via a small zlib/struct PNG
encoder. No network, no randomness, no clock — two runs are
byte-identical (verified by sha256 comparison; see self-test below).

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## Self-test (2026-12-06, rewritten build)

- Ran `main.py` twice into separate output dirs; sha256 hashes identical
  (2bddd63e...), `entry.png` is 1024x1024 and 19,712 bytes (< 1 MiB).
- Opened the image and checked: masthead date "FRIDAY, 4 DECEMBER 2026"
  (4 Dec 2026 was a Friday), all six headlines and summaries legible, no
  overlapping text, footer sources line fits on one line.

## Status

Pushed to GitHub (jimingkuang-glitch/news-image-20261204) and being
submitted on make.fun on 2026-12-06, ahead of the 08:00 CST deadline.
