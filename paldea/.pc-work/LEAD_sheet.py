#!/usr/bin/env python3
"""Build a compact contact sheet from private unified-ZA QA frame captures."""
from __future__ import annotations

import argparse
import math
import re
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

ROOT = Path("D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa")
DEFAULT_OUT = Path("D:/Games/Paldea/temp/sheets")
CELL = (640, 360)
PATTERN = re.compile(r"(?:frame[_-]?)?(\d+)", re.I)


def frame_number(path: Path) -> int:
    match = PATTERN.search(path.stem)
    return int(match.group(1)) if match else -1


def choose(paths: list[Path], count: int) -> list[Path]:
    if len(paths) <= count:
        return paths
    # Rounded linspace includes both ends, including the final captured frame.
    indices = [round(i * (len(paths) - 1) / (count - 1)) for i in range(count)] if count > 1 else [len(paths)-1]
    return [paths[i] for i in indices]


def similarity(a: Image.Image, b: Image.Image, box=None) -> float:
    if box:
        a, b = a.crop(box), b.crop(box)
    size = (64, 36)
    a = a.convert("RGB").resize(size, Image.Resampling.BILINEAR)
    b = b.convert("RGB").resize(size, Image.Resampling.BILINEAR)
    return ImageStat.Stat(ImageChops.difference(a, b)).mean[0]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("labels", nargs="+")
    parser.add_argument("--frames", type=int, default=6)
    parser.add_argument("--crop", help="source crop x,y,w,h")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.frames < 1:
        parser.error("--frames must be positive")
    crop = None
    if args.crop:
        try:
            x, y, w, h = map(int, args.crop.split(","))
            if min(x, y) < 0 or min(w, h) < 1:
                raise ValueError
            crop = (x, y, x + w, y + h)
        except ValueError:
            parser.error("--crop must be x,y,w,h with nonnegative origin and positive size")

    rows, summaries = [], []
    for label in args.labels:
        folder = ROOT / label / "data/build/frames"
        paths = sorted(folder.glob("*.png"), key=lambda p: (frame_number(p), p.name))
        if not paths:
            parser.error(f"no PNG frames found for {label}: {folder}")
        selected = choose(paths, args.frames)
        cells = []
        for path in selected:
            with Image.open(path) as source:
                im = source.convert("RGB")
                if crop:
                    im = im.crop(crop)
                im.thumbnail(CELL, Image.Resampling.LANCZOS)
                cell = Image.new("RGB", CELL, "black")
                cell.paste(im, ((CELL[0]-im.width)//2, (CELL[1]-im.height)//2))
                ImageDraw.Draw(cell).text((8, 8), f"{label} {frame_number(path)}", fill="yellow")
                cells.append(cell)
        rows.append(cells)
        with Image.open(paths[-1]) as source:
            last = source.convert("RGB")
            brightness = sum(ImageStat.Stat(last).mean[:3]) / 3
        flags = []
        if len(paths) >= 3:
            with Image.open(paths[-1]) as a, Image.open(paths[-2]) as b, Image.open(paths[-3]) as c:
                a, b, c = a.convert("RGB"), b.convert("RGB"), c.convert("RGB")
                whole_same = max(similarity(a, b), similarity(b, c), similarity(a, c)) < 2.0
                dark = brightness < 45
                banner_same = max(similarity(a, b, (0, 0, a.width, max(1, a.height//3))),
                                  similarity(b, c, (0, 0, b.width, max(1, b.height//3)))) < 3.0
                if (whole_same and dark) or banner_same:
                    flags.append("LOADING?")
        summaries.append(f"{label}: {len(paths)} frames, last {frame_number(paths[-1])}, brightness {brightness:.1f}" + (f" — {flags[0]}" if flags else ""))

    width = max(len(row) for row in rows) * CELL[0]
    sheet = Image.new("RGB", (width, len(rows) * CELL[1]), "black")
    for r, cells in enumerate(rows):
        for c, cell in enumerate(cells):
            sheet.paste(cell, (c * CELL[0], r * CELL[1]))
    out = args.out or (DEFAULT_OUT / f"{args.labels[0]}.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(out)
    for summary in summaries:
        print(summary)


if __name__ == "__main__":
    main()
