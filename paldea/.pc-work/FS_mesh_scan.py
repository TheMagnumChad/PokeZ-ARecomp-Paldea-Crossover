"""Audit physical mesh index slots in private staged outputs without writing to them."""
import struct
from pathlib import Path
from W4T_mtr import _T

PRIVATE = Path("D:/Games/Paldea/pc-agent-20261114/private")

def audit(stage):
    counts = [0, 0, 0, 0]
    for path in stage.rglob("*.trmsh"):
        data = path.read_bytes()
        root = _T(data, struct.unpack_from("<I", data)[0])
        meshes = root.tables(1)
        element = any(not e._o(0) for m in meshes for d in m.tables(3) for e in d.tables(0))
        part = any(not p._o(4) for m in meshes for p in m.tables(4))
        for i, value in enumerate((1, element, part, element or part)):
            counts[i] += value
    return counts

if __name__ == "__main__":
    root = PRIVATE / "claude2/w4-staging"
    stages = [p for p in (p for parent in [root, *(root / "sv-sources").glob("*")] for p in parent.glob("p1_*")) if p.is_dir() and (p / "overlay").is_dir()
              and p.name.startswith(("p1_dlc", "p1_dk1", "p1_db2", "p1_az"))]
    for owner in ("DN", "DR", "EA", "EB", "EH"):
        stages.extend(p for p in (PRIVATE / "chatgpt" / owner).glob("*") if p.is_dir())
    for stage in sorted(stages):
        print(stage.relative_to(PRIVATE), *audit(stage), flush=True)
