"""Run the chord picker QA on the released SJ host and a private staged bag."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import re
import struct

import HJ_p1_scene as hj
import MH_module_run as mh
from SJ_stage import ROOT, SEED, check, picker, seed

LABEL = 'sj-picker-a01'
MOD = 'sj-picker'


def mount(value, data):
    from W9X_titan import present

    state = hj.mount(value, data)
    manifest = json.loads((ROOT / 'manifest.json').read_bytes())
    for rel in manifest['files']:
        if not rel.startswith('romfs/'):
            continue
        logical = rel.removeprefix('romfs/')
        owners = present(data, logical)
        if owners:
            # Item-data and item-text overlays belong to the RR composition.
            # Unlink only the copied run layer, never write through a hard link.
            takeover = logical.startswith(('ik_message/dat/', 'ui/tex/icon_item/'))
            takeover |= logical == 'world/exl/item_data/item_data/item_data.bin'
            picker.require(takeover and len(owners) == 1, f'Unexpected overlap for {logical}: {owners}')
            (data / 'mods' / owners[0] / rel).unlink()
        target = data / 'mods' / MOD / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(ROOT / rel, target)
    return {**state, 'sj_stage': ROOT.name, 'rr_owned_count': len(manifest['rr_owned_ids'])}


def plan_for(path):
    plan = json.loads(path.read_bytes())
    base = hj.control('host', hj.sealed()[1])
    picker.require(plan['label'] == LABEL and not (mh.QA / LABEL).exists(), 'Choose a fresh SJ run label')
    picker.require(plan.keys() == base.keys() and plan[hj.LAYER] == base[hj.LAYER]
                   and plan['trace_reads'] == base['trace_reads'] and plan['qa_save_seed'] == SEED.name,
                   'SJ must use the sealed HJ picnic and the authenticated RR bag fixture')
    sequence = [(int(frame), button, int(hold))
                for frame, button, hold in (token.split(':') for token in plan['input'].split(','))]
    chords = [frame for frame, button, _ in sequence if button == 'MINUS' and
              any(r <= frame < r + hold for r, key, hold in sequence if key == 'R')]
    picker.require(chords == [10120, 10590, 12150], 'Expected picnic-open, picker-open, and pack R+Minus chords')
    picker.require(all(any(start <= shot <= end for shot in plan['capture_frames']) for start, end in
                       ((10600, 10719), (10811, 10859), (10871, 10959), (10971, 11150), (11650, 11750))),
                   'Missing list, moved cursor, confirm, close, or timer capture')
    return plan


def released_host():
    import MH_build as build

    labels = [label for label, spec in build.LINEAR.items() if spec.builder == 'SJ_picker_build']
    picker.require(len(labels) == 1, 'Lead must assign and merge the SJ picker host revision first')
    return labels[0]


def verify_meal(run):
    log = (run / 'game.log').read_text(encoding='utf-8', errors='replace')
    picker.require(log.count('[if] pick recipe=15 meal=35 result=ok') == 1
                   and len(re.findall(r'\[mp\] activate meal=35 ok=1\b', log)) == 1,
                   'No single Peanut Butter selection and native Meal Power activation')
    _, _, contract, authenticate = seed.save_context()
    before = (SEED / 'save/save_0/main').read_bytes()
    after = (run / 'save/save_0/main').read_bytes()
    picker.require(before != after and authenticate(after[:-32]) == after[-32:], 'Run-local save did not commit')
    old_bag, new_bag = (seed.bag(raw, contract) for raw in (before, after))
    recipe_table = (ROOT / 'host/recipes.bin').read_bytes()
    row = struct.calcsize('<4sII') + 15 * 64
    size = recipe_table[row + 5]
    ingredients = {item: needed for item, needed, _ in
                   struct.iter_unpack('<HBB', recipe_table[row + 8:row + 8 + 4 * size])}
    expected = {int(item): 0 for item in json.loads((ROOT / 'manifest.json').read_bytes())['rr_owned_ids']}
    expected.update(ingredients)
    for item, debit in expected.items():
        old_count, new_count = (struct.unpack_from('<I', blob, item * seed.RECORD + 4)[0]
                                for blob in (old_bag, new_bag))
        picker.require(old_count - new_count == debit, f'Unexpected debit for item {item}')
    print('Peanut Butter activated once. Save readback confirms its exact debit and all 35 RR counts.')


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    cli.add_argument('plan', type=Path)
    args = cli.parse_args()
    plan_for(args.plan)
    check()
    if args.check:
        print('SJ picker plan passed static checks.')
        return 0
    mh.HOST_JOB = released_host()
    mh.HOST_DIR = f'za-{mh.HOST_JOB}'
    picker.require(mh.host_pin(), 'Build and release the SJ picker host before running the fixture')
    hj.LABELS = {**hj.LABELS, 'host': LABEL}
    manifest = json.loads((ROOT / 'manifest.json').read_bytes())
    env = {**hj.HOST_ENV, 'LARECOMP_HJ_PICNIC': '1', 'LARECOMP_IF_PICKER': '1',
           'LARECOMP_MP_MEAL': 'qa', 'LARECOMP_MP_QA_MEAL': '0', 'LARECOMP_MP_QA_SECONDS': '1',
           'LARECOMP_MP_HUD': 'write', 'LARECOMP_IF_PICKER_TABLE': str(ROOT / 'host/recipes.bin'),
           'LARECOMP_IF_PICKER_HASH': manifest['recipe_hash']}
    scope = mh.runner(env)
    scope['LAYERS'][hj.LAYER] = 'SJ_run'
    result = scope['main'](args.plan)
    if result == 0:
        verify_meal(mh.QA / LABEL)
    return result


if __name__ == '__main__':
    raise SystemExit(main())
