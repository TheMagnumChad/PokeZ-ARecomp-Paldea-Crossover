"""WJ: shared-build test overlay for the Pokédex order run (run_unified_za_qa LAYERS key wj_dex_order_ingredient).

overlay(value, romfs): writes the W17 dex text mod (w17-sv-pokedex, which the shared build does not carry) and then
private/<value> (w17-dex-order-01: pokedex bank with pokedex_30_06 + Mega Dex table) into the test overlay romfs.
WJ files win over W17's (same pokedex bank plus one line). Every source file is checked against its manifest.
"""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
LAYER = 'w17-dex-order-01'


TITLE = 'w17-dex-title-01'      # WJ_title_layer.py: region subheadings (ui/data/pokedex/pokedex_top_eng.arc)
TEXT03C = 'w12-03c-dex-01'       # W12_03c_downstream.py dex: W17 text rebuilt with the 36 03-c forms


def files(value):
    """value = 'w17-dex-order-01' or 'w17-dex-order-01+w17-dex-title-01'."""
    from W17_dex import OVERLAY
    base, *extra = value.split('+')
    if base != LAYER or not set(extra) <= {TITLE, TEXT03C} or len(set(extra)) != len(extra):
        raise ValueError(f'unexpected WJ layer {value}')
    out = {}
    for rel, digest in (json.loads((PRIVATE / TITLE / 'manifest.json').read_text(encoding='utf-8'))['files'].items()
                        if TITLE in extra else ()):
        out[rel.removeprefix('romfs/')] = (PRIVATE / TITLE / rel, digest)
    value = base
    text = PRIVATE / TEXT03C if TEXT03C in extra else OVERLAY       # r8: the 03-c dex text layer (same manifest shape)
    w17 = json.loads((text / 'overlay-manifest.json').read_text(encoding='utf-8'))
    for row in w17['files']:
        out[row['logical_path']] = (text / row['relative_file'], row['sha256'])
    wj = json.loads((PRIVATE / value / 'manifest.json').read_text(encoding='utf-8'))
    prefix = f'mods/{wj["mod"]}/romfs/'
    for rel, digest in wj['files'].items():
        if rel.startswith(prefix):
            out[rel[len(prefix):]] = (PRIVATE / value / rel, digest)
    return out


def overlay(value, romfs):
    romfs = Path(romfs)
    plan = files(value)
    for logical, (src, digest) in sorted(plan.items()):
        body = src.read_bytes()
        if sha256(body).hexdigest() != digest:
            raise ValueError(f'changed overlay source: {src}')
        target = romfs / logical
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
    return {'wj_layer': value, 'overlay_files': len(plan)}


if __name__ == '__main__':
    plan = files(LAYER)
    assert 'ik_message/dat/English/common/pokedex.dat' in plan and plan['ik_message/dat/English/common/pokedex.dat'][0].is_relative_to(PRIVATE / LAYER)
    print(json.dumps({'overlay_files': len(plan), 'from_wj': sum(p.is_relative_to(PRIVATE / LAYER) for p, _ in plan.values())}))
