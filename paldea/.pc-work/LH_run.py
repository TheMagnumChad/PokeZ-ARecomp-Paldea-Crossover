"""TASK LH: save-seeded stock/W18 Mega route runner (lead slot; static `--check` first).

Seed: a private copy of stock-wild-target-01 (the proven Wild Zone 1 route start, party slot 2 = active partner).
The runner rewrites ONLY party slot 2 in the runner's own copy (re-signed): a Mega-capable partner already holding
its stone. No shop, bag or map routing. Variants (control key `lh_variant`):
  absol    stock Absol Lv100 holding Absolite (677), stock encounters, no mods.        label prefix lh-abs-
  flygon   W18 Mega Flygon: base Flygon Lv100 holding Flygonite (2686) on the W18 stack  label prefix lh-fly-
           (the same mount as AS_run_w18_mega.py: Mega Delibird parts, W12, W18 probe, W16, W17, with the AS pin file).
Layers: Absol uses `lh_mega_ingredient`; Flygon uses `w18_custom_ingredient` or `w18_custom_ingredient_ar`.
Input (Mega = RSTICK, the right-stick click, pad bit 5): see AS_w18_mega.md "LH".
usage: LH_run.py --check CONTROL.json   static: seed, fixture readback, control; no game
       LH_run.py --run CONTROL.json     lead slot
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from struct import pack_into, unpack_from
import sys
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import AS_run_w18_mega as a  # noqa: E402  (flygon record, pins, asset validation, W18 mount)
import BO_check as base  # noqa: E402  (stock-wild-target-01 seed, party contract, signing)
import NF_icons_mount as nf  # noqa: E402
import run_w18_custom_lead_qa as w18  # noqa: E402

SEED = 'stock-wild-target-01'
SLOT = 1                      # party slot 2: the seed's active partner (W20H/KD routes)
LEVEL = 100
VARIANTS = {
    'absol': {'layer': 'lh_mega_ingredient', 'value': 'stock-absol-absolite', 'prefix': 'lh-abs-', 'mods': False},
    'flygon': {'layer': 'w18_custom_ingredient', 'value': 'six-custom-on-fletchling', 'prefix': 'lh-fly-', 'mods': True},
}
ABSOL, ABSOLITE = 359, 677    # megaevo_data row [359, 677, form 1]
ABSOL_BASE = (65, 130, 60, 75, 60, 75)
ABSOL_MOVES = (400, 163, 421, 403)   # Night Slash, Slash, Shadow Claw, Air Slash (stock learnset <= Lv48)
ABSOL_PP = (15, 20, 15, 15)
PRESSURE = 46
FLYGONITE = a.STONE
STATE = {'variant': None}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def build_record(donor, species, held, base_stats, ability, name, moves, pp):
    """AS_run_w18_mega.flygon_record's field layout for any species, plus the held item (+0xa, JC build_kit.py)."""
    open_record, seal_record = a.pokemon_codec()
    require(a.party_identity(donor)[:2] == (670, 5), 'Slot 2 is no longer the expected Eternal Floette donor')
    pk = open_record(donor)
    require(pk is not None, 'Invalid donor checksum')
    pack_into('<HH', pk, 8, species, held)             # species, held item
    pack_into('<I', pk, 0x10, (6 * LEVEL**3 // 5) - 15 * LEVEL**2 + 100 * LEVEL - 140)
    pack_into('<H', pk, 0x14, ability)
    pk[0x16] = 1
    pk[0x20:0x2c] = bytes(12)                          # neutral, base form, male, non-Alpha, zero EVs
    pk[0x4a] = 128
    pk[0x58:0x72] = name.encode('utf-16-le').ljust(26, bytes(1))
    pack_into('<4H', pk, 0x72, *moves)
    pk[0x7a:0x82] = bytes(pp) + bytes(4)
    pack_into('<I', pk, 0x8c, sum(15 << (5 * i) for i in range(6)))
    stats = [(2 * b + 15) * LEVEL // 100 for b in base_stats]
    stats = [stats[0] + LEVEL + 10, *(v + 5 for v in stats[1:])]
    pack_into('<H', pk, 0x8a, stats[0])
    pack_into('<8H', pk, 0x148, LEVEL, *stats, 0)
    sealed = seal_record(pk)
    back = open_record(sealed)
    require(back is not None and a.party_identity(sealed)[:2] == (species, 0)
            and unpack_from('<HH', back, 8) == (species, held) and unpack_from('<H', back, 0x148) == (LEVEL,)
            and unpack_from('<4H', back, 0x72) == tuple(moves), f'{name} round-trip failed')
    return sealed


def absol_record(donor):
    return build_record(donor, ABSOL, ABSOLITE, ABSOL_BASE, PRESSURE, 'Absol', ABSOL_MOVES, ABSOL_PP)


def flygon_record(donor):
    return build_record(donor, a.FLYGON, FLYGONITE, (80, 100, 80, 100, 80, 80), 26, 'Flygon', a.MOVES, (20, 25, 10, 40))


def seed_fixture(variant):
    """Return (candidate bytes, source bytes): slot 2 replaced and the save re-signed; nothing else changes."""
    # NOT base.qa_party(): that returns the W20 QA-companion edit (slots 1-2 rewritten), not the file the runner copies.
    raw = base.SEED.read_bytes()
    require(base.digest(raw) == base.SEED_SHA, 'stock-wild-target-01 seed digest changed')
    layout = base.contract()
    party = bytes(base.party_block(raw, layout, complete_slots=True))
    start = base.headers(raw, layout, include_party=True)[1][layout[2]].offset
    offset = SLOT * base.STRIDE
    old = party[offset:offset + base.PREFIX]
    new = absol_record(old) if variant == 'absol' else flygon_record(old)
    body = bytearray(raw[:-32])
    pos = start + offset
    body[pos:pos + base.PREFIX] = bytes(x ^ y ^ z for x, y, z in zip(body[pos:pos + base.PREFIX], old, new, strict=True))
    with base.staged_main_path().open('rb') as f:
        ro = unpack_from('<I', f.read(256), 0x24)[0]
    with (base.PRIVATE / 'w9/za/main.rodata.bin').open('rb') as f:
        f.seek(base.SAVE_AUTH - ro)
        auth = f.read(128)

    def sign(data):
        return sha256(auth[:64] + data + auth[64:]).digest()
    require(sign(raw[:-32]) == raw[-32:], 'Seed signature')
    result = bytes(body) + sign(body)
    got = base.party_block(result, layout, complete_slots=True)
    require(sign(result[:-32]) == result[-32:] and len(result) == len(raw)
            and got == party[:offset] + new + party[offset + base.PREFIX:], 'Fixture signature or party readback failed')
    changed = [i for i in range(len(raw)) if raw[i] != result[i]]
    require(changed and all(pos <= i < pos + base.PREFIX or i >= len(raw) - 32 for i in changed),
            'Unexpected change outside party slot 2 and the signature')
    return result, raw


def mount(value, data):
    variant = STATE['variant']
    spec = VARIANTS.get(variant)
    require(spec and value == spec['value'] and data.name == 'data' and data.parent.parent == base.QA
            and data.parent.name.startswith(spec['prefix']) and data.resolve(strict=True) == data,
            'Expected a new LH-only directory under the private QA root')
    target = data.parent / 'save/save_0/main'
    candidate, source = seed_fixture(variant)
    require(target.resolve(strict=True) == target and target.stat().st_nlink == 1
            and target.read_bytes() == source, 'Expected the runner copy of stock-wild-target-01')
    mount_w18 = nf.mount if STATE.get('layer') == nf.LAYER else w18.mount
    state = mount_w18(value, data) if spec['mods'] else {}
    with NamedTemporaryFile(dir=target.parent, prefix='LH_', delete=False) as temp:
        temp.write(candidate)
    os.replace(temp.name, target)
    require(target.read_bytes() == candidate, 'Private fixture readback failed')
    return state


def control_layer(variant, control):
    if variant == 'flygon' and nf.LAYER in control:
        return nf.LAYER
    return VARIANTS[variant]['layer']


def checked_control(path):
    control = json.loads(path.read_text(encoding='utf-8'))
    variant = control.get('lh_variant')
    spec = VARIANTS.get(variant)
    require(spec, 'lh_variant must be absol or flygon')
    layer = control_layer(variant, control)
    label, stop, captures = (control[k] for k in ('label', 'stop_frame', 'capture_frames'))
    require(re.fullmatch(r'[a-z0-9-]{1,32}', label) and label.startswith(spec['prefix'])
            and 30 <= stop <= 17200 and 0 < len(captures) <= 18 and captures == sorted(set(captures))
            and all(0 < f < stop - 1 for f in captures), 'Invalid QA label or capture bounds')
    require(control['qa_save_seed'] == SEED and 'supplied_save_seed' not in control
            and control.get(layer) == spec['value'], 'Expected the stock-wild-target-01 seed and the variant layer')
    known_layers = w18.qa.LAYERS.keys() | {v['layer'] for v in VARIANTS.values()} | {nf.LAYER}
    require((known_layers & control.keys()) == {layer}, 'Unexpected second layer in the control')
    edges, last_end = [], {}
    for step in control['input'].split(','):
        m = re.fullmatch(r'(\d+):(A|B|X|Y|L|R|ZL|ZR|PLUS|MINUS|DOWN|RIGHT|UP|RSTICK|RSTICK_LEFT|STICK_UP|STICK_DOWN|STICK_\d{1,3}):(\d+)', step)
        require(m, f'Invalid scripted edge {step}')
        at, button, dur = int(m[1]), m[2], int(m[3])
        require(0 < at < at + dur < stop and (not edges or at >= edges[-1][0]) and at > last_end.get(button, -1),
                f'Input order or fresh edge invalid at {step}')
        edges.append((at, button, dur))
        last_end[button] = at + dur
    clicks = [at for at, b, _ in edges if b == 'RSTICK']
    require(clicks and all(any(s < c < s + d for s, b, d in edges if b == 'ZL') for c in clicks),
            'Every right-stick click must fall inside a ZL lock hold')
    return variant, control, edges


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--run', action='store_true')
    parser.add_argument('control', type=Path)
    args = parser.parse_args()
    variant, control, edges = checked_control(args.control)
    layer = control_layer(variant, control)
    STATE.update(variant=variant, layer=layer)
    spec = VARIANTS[variant]
    if spec['mods']:
        a.apply_pins()
        a.validate_assets()
    if args.check:
        candidate, source = seed_fixture(variant)
        print(json.dumps({'variant': variant, 'seed_sha256': sha256(source).hexdigest(),
                          'fixture_sha256': sha256(candidate).hexdigest(), 'captures': len(control['capture_frames']),
                          'edges': len(edges), 'clicks': sum(b == 'RSTICK' for _, b, _ in edges)}))
        return 0
    w18.qa.LAYERS[layer] = 'LH_run'
    sys.modules['LH_run'] = sys.modules[__name__]
    return w18.qa.main(args.control)


if __name__ == '__main__':
    from unittest.mock import patch
    import za_academy_area_registry as registry
    from AJ_W7_sv_persistence import launcher_contract
    with patch.object(registry, 'launcher_contract', launcher_contract):
        raise SystemExit(main())
