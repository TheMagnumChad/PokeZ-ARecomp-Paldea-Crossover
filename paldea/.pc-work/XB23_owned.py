"""Rebind XB's four light builders to explicitly selected install outputs."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("gate", "menu", "dorm", "panels"))
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--config", type=Path)
    mode.add_argument("--fixture", action="store_true")
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.fixture:
        os.environ.pop("AY_CONFIG", None)
        os.environ["BX_SV_FIXTURE"] = "1"
    else:
        os.environ["AY_CONFIG"] = str(args.config.resolve(strict=True))
        os.environ.pop("BX_SV_FIXTURE", None)

    from sv_source import game_paths, selected
    from BI_items import read_members
    from W9_archive import IMAGES
    import za_academy_area_registry as area_registry
    import XB12_bindings as gate
    import XB13_academy as academy
    import XB13_reuse as reuse
    import XB14_rooms as rooms

    if args.fixture:
        za_path = IMAGES["za"].resolve(strict=True)
        sv = selected(fixture=True)
    else:
        za, _ = game_paths(args.config)
        za_path = Path(za.romfs).resolve(strict=True)
        sv = selected(args.config)
    cfg = json.loads(args.inputs.read_bytes())
    if cfg["sv_identity"] != sv.identity():
        raise ValueError("XB input receipt does not match the selected SV copy")
    za_image = za_path if za_path.is_file() else za_path / "romfs.bin"

    def root(key):
        return Path(cfg[key]).resolve(strict=True)

    class ZaMembers:
        def __init__(self, prefix):
            self.prefix = prefix

        def __truediv__(self, member):
            return ZaMembers(str(Path(self.prefix, member).as_posix()))

        def read_bytes(self):
            return read_members(za_path, [self.prefix])[self.prefix]

    with TemporaryDirectory(prefix="xb-owned-", dir=args.output.resolve().parent) as temp:
        scratch = Path(temp)
        with (
            patch.dict(IMAGES, za=za_image),
            patch.object(area_registry, "IMAGE", za_image),
            patch.object(academy.trigger, "BIN", ZaMembers("ik_event/bin")),
            patch.object(academy.npc.za, "ZA", ZaMembers("")),
        ):
            if args.step in ("gate", "panels"):
                gate.uv.area.STAGE = root("uv_doors")
                gate.uv.CRATER = root("uv_crater")
            if args.step in ("menu", "dorm"):
                academy.a.BASE = root("eh_rooms")
            if args.step == "gate":
                gate.old.xb.group = lambda _: root("door_group")
                gate.old.SHARED = scratch
                (scratch / "current.json").write_text(json.dumps({
                    "mods": {str(i): str(Path(path).resolve(strict=True))
                             for i, path in enumerate(cfg["ordered_mod_roots"])}
                }), encoding="utf-8")
                gate.zero_gate(args.output)
            elif args.step == "menu":
                academy.W24, academy.XN = root("w24"), root("xn")
                academy.stage(args.output)
            elif args.step == "dorm":
                rooms.dorm(args.output)
            else:
                reuse.panels(scratch / "xb13-area-zero-panels-01b")
                rooms.ce = SimpleNamespace(**{**vars(rooms.ce), "PRIVATE": scratch})
                rooms.seals = SimpleNamespace(SEALS=rooms.seals.SEALS,
                                               flags=lambda: root("gc_flags").read_bytes())
                rooms.panels(args.output)


if __name__ == "__main__":
    main()
