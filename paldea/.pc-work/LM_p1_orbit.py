"""Replay the four LM wardrobe rows on a privately supplied p1 save."""
import json
import sys
from pathlib import Path

import W10I_uniforms as uniforms
import run_unified_za_qa as qa


def main(control_path):
    path = Path(control_path).resolve()
    for edition in uniforms.EDITIONS:
        label = f"lm-p1-{edition}-01"
        if path == uniforms.WORK / f"LM_p1_{edition}_control.json":
            control = json.loads(path.read_text())
            if control["label"] != label or control["supplied_save_seed"] != "lm-lumiose-p1-01":
                raise ValueError("Unexpected LM capture label or seed")
            uniforms.EDITIONS[edition]["label"] = label
            uniforms._EDITION = edition
            uniforms.prepared(edition)
            qa.LAYERS[uniforms.KEY] = uniforms.__name__
            return qa.main(path) or (0 if uniforms.native_readback(edition) else 1)
    raise ValueError("Unknown LM control")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
