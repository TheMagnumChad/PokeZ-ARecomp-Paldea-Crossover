"""XW: w16-locomotion, the part of the W16 behaviour table W12_port reads, built from the player's SV copy alone (breaks
the w12-port-01 <-> w16-behavior cycle). W12_port._load_media reads W16-behavior-table-01.json for two things only:
the receipt's sv_identity and, per 'dev-form' key with form 0, the entry's 'locomotion'. W16_behavior computes that
from the SV wild_pokemon_single_data records (locomotion(features), via action_names) plus, for species with no
record, a same-species SV sibling's value or HAND_LOCOMOTION; none of it needs Z-A records or W12 (the W12/Z-A parts
are temperament and analogs). This runs W16_behavior's own functions on the w16-extract cache and writes only that:
  {ws}w16/behavior/W16-locomotion-01.json  {'sv_identity', 'table': {key: {'dev','form','locomotion'}}}
W12_port reads it through XW_w12py.py (XW_W16_LOCOMOTION=1 rebinds W12_port.W16_TABLE to this file).
  XW_w16_locomotion.py [--check]   --check: compare with the full table's locomotion (every key), write nothing
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True


def table():
    import W16_behavior as B
    out = {}
    for key, s in B.sv_records(B.action_names()).items():
        out[key] = {'dev': s['dev'], 'form': s['form'], 'locomotion': B.locomotion(s['features'])}
    for dev, form in sorted({tuple(int(x) for x in p.stem.split('_')[:2]) for p in B.SV_SPECIES_DIR.glob('*.bin')}):
        key = f'{dev}-{form}'
        if key in out:
            continue
        sib = sorted((e for e in out.values() if e['dev'] == dev and e.get('_rec', True)), key=lambda e: e['form'])
        out[key] = {'dev': dev, 'form': form, '_rec': False,
                    'locomotion': sib[0]['locomotion'] if sib else B.HAND_LOCOMOTION.get(dev)}
    for e in out.values():
        e.pop('_rec', None)
    return B, out


def path(B):
    return B.PRIVATE / 'behavior/W16-locomotion-01.json'


if __name__ == '__main__':
    B, tab = table()
    if '--check' in sys.argv:
        full = json.loads(B.TABLE.read_text(encoding='utf-8'))['table']
        late = {k for k, e in full.items() if str(e.get('source', '')).startswith(('remap', 'custom'))}  # W12/W18 slots
        used = {k for k in full.keys() | tab.keys() if k.endswith('-0') and k not in late}               # what W12_port reads
        diff = sorted(k for k in used if (full.get(k) or {}).get('locomotion') != (tab.get(k) or {}).get('locomotion'))
        print(json.dumps({'keys': len(tab), 'full_keys': len(full), 'form0_keys_compared': len(used),
                          'w12_w18_slot_keys_skipped': len(late), 'same_locomotion': not diff, 'differing': diff[:10]}))
        raise SystemExit(1 if diff else 0)
    doc = {'kind': 'w16-locomotion', 'sv_identity': B.SOURCE.identity() if B.SOURCE.game else None, 'table': tab}
    path(B).parent.mkdir(parents=True, exist_ok=True)
    path(B).write_text(json.dumps(doc, indent=1), encoding='utf-8')
    print(json.dumps({'keys': len(tab), 'out': str(path(B))}))
