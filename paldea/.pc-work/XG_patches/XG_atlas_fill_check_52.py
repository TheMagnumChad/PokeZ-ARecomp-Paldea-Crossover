"""Check an existing atlas for wrong dimensions, transparent cells, or flat navy fill."""
import argparse
from pathlib import Path
from PIL import Image


def faults(image, size, colors):
    if image.size != (size, size):
        raise ValueError(f"Expected {(size,size)} atlas, got {image.size}")
    for y in range(0, size, 64):
        for x in range(0, size, 64):
            box = (x, y, min(size,x+64), min(size,y+64))
            cell = image.crop(box)
            rgba = cell.getpixel((0,0))
            if cell.getchannel("A").getextrema()[0] != 255:
                yield box, "missing coverage"
            elif rgba[:3] in colors and all(low == high for low, high in cell.getextrema()):
                yield box, "flat navy"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--size", type=int, required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    with Image.open(args.source) as raw:
        issues = list(faults(raw.convert("RGBA"), args.size, {(26,60,100),(26,48,80)}))
    if args.report:
        args.report.write_text("".join(f"{box}\t{reason}\n" for box,reason in issues), encoding="utf-8")
    print(len(issues), "faulty cells")
    raise SystemExit(bool(issues))
