"""Replay the GB full-length wardrobe orbit with the verified W10I uniform layer."""
import json
import sys
from pathlib import Path

import W10I_uniforms as uniforms
import run_unified_za_qa as qa


def main(control_path):
    path = Path(control_path).resolve()
    for edition in uniforms.EDITIONS:
        label = f"gb-{edition}-01"
        if path == uniforms.WORK / f"GB_{edition}_control.json":
            if json.loads(path.read_text())["label"] != label:
                raise ValueError("Unexpected GB capture label")
            uniforms.EDITIONS[edition]["label"] = label
            uniforms._EDITION = edition
            uniforms.prepared(edition)
            qa.LAYERS[uniforms.KEY] = uniforms.__name__
            return qa.main(path) or (0 if uniforms.native_readback(edition) else 1)
    raise ValueError("Unknown GB control")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
