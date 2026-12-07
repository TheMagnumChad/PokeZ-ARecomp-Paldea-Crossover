"""JM: the cv-sidecar schema and defines with the DS boss victory flags added (HB_install_world.md, "JM").

Union of IJ tm-01's schema (FG's CV aliases + the TM pickup flags) and the W21_tables.SIDECAR_FLAGS names of the
stock and Compass DS stages. Output (private, new folder): ds-flags/sidecar.json and ds-flags/cvs_defines.h.
Static only; no compiler.

  JM_ds_sidecar.py [--stage]    prints counts and SHA-256 pins; --stage writes D:/.../private/chatgpt/JM/ds-01
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import IJ_tms  # noqa: E402
import W21_tables  # noqa: E402
from W7_sv_registration import rows  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
TM = PRIVATE / 'chatgpt/IJ/tm-01/tm-flags/sidecar.json'
TM_SHA = '5a7e0cb53217b929dfb8e805ef17416ee9cdff72e322ad6870bd02e201c95356'
OUT = PRIVATE / 'chatgpt/JM/ds-01'


def ds_names():
    out = {}
    for stage in ('w9-ds03', 'w9-dsc03'):
        path = PRIVATE / f'w9/staging/{stage}/overlay/mods/{stage}/romfs' / W21_tables.FLAG_TABLE
        out[stage] = sorted(n for n in rows(path.read_bytes())[1] if n.startswith(W21_tables.SIDECAR_FLAGS))
    return out


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--stage', action='store_true')
    args = parser.parse_args()
    raw = TM.read_bytes()
    if sha256(raw).hexdigest() != TM_SHA:
        raise ValueError('IJ tm-01 schema changed')
    held = json.loads(raw)['aliases']
    stages = ds_names()
    ds = sorted(set().union(*stages.values()))
    tm = [name for name in held if not name.startswith('CROSSOVER_CV_')]
    files, aliases = IJ_tms.flag_schema(sorted(set(tm) | set(ds)))
    files = {name.replace('tm-flags/', 'ds-flags/'): body for name, body in files.items()}
    print(json.dumps(dict(aliases=aliases, packed_bytes=(aliases + 3) // 4, tm=len(tm), ds=len(ds),
                          per_stage={k: len(v) for k, v in stages.items()},
                          sha256={k: sha256(v).hexdigest() for k, v in files.items()})))
    if args.stage:
        OUT.mkdir(parents=True)
        for name, body in files.items():
            path = OUT / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)


if __name__ == '__main__':
    main()
