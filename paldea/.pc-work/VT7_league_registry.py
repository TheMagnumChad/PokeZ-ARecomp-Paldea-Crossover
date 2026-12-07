"""VT7: register vt7-league-delta-01 (the DK League as a delta on proven) and retire w6t-league-02-tf7. Lead-run.

  python -B VT7_league_registry.py plan | apply | verify | rollback
Then: python -B VT6_ingest_one.py vt7-league-delta-01, then verify (store entry + group with the trainer layers)

Layer: roots vt7-league-delta-01/romfs (74 League scenes, btl and talk whole files built on ek5's) + patches
vt7-league-delta-01/vxpatch (48 League trdata rows incl. the VT6 repairs, League NPC spawner/transform rows, League
flags, League trigger rows). It uses base proven:current.
Rule: over_files ek5 [btl, trdata]. btl has no VX codec, so the layer's file (ek5's + 48 rows) replaces ek5's;
trdata row-merges with vt4 and merge-02, which are also `over`.
w6t-league-02-tf7 is marked retired (kept resolvable, not offered). vt6-league-repair-01 is NOT registered: its 43
non-League rows were stale tf7 route copies.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import VX_candidates as vx  # noqa: E402
from VT6_wild_registry import dump  # noqa: E402

NAME, OLD = 'vt7-league-delta-01', 'w6t-league-02-tf7'
BTL = 'ik_event/bin/event_trainer_battle_data/trainer_btl_data_global.bin'
TRDATA = 'world/ik_data/trainer/trdata/trdata_array.bin'
LAYER = {'roots': [f'{NAME}/romfs'], 'patches': f'{NAME}/vxpatch', 'base': 'proven:current',
         'note': 'VT7: DK League (gyms, E4, Champion, rival) as a delta on proven; replaces w6t-league-02-tf7'}
RULE = {'over_files': {'ek5': [BTL, TRDATA]}}
GEN = Path('D:/Games/Paldea/temp/vt/VX_candidates-vt7-league.json')
BACKUP = Path('D:/Games/Paldea/temp/vt/VX_candidates.before-vt7-league.json')


def plan():
    assert (vx.VX.PRIVATE / NAME / 'manifest.json').is_file(), 'build VT7_league_delta.py --build first'
    raw = vx.LIST.read_bytes()
    reg = json.loads(raw)
    reg['layers'][NAME], reg['rules'][NAME] = LAYER, RULE
    if OLD in reg['layers']:
        reg['layers'][OLD]['retired'] = True
    GEN.write_bytes(dump(reg, raw))
    GEN.with_suffix('.base-sha').write_text(hashlib.sha256(raw).hexdigest())
    print(f'{GEN}: + {NAME}, rule {RULE}; retired {OLD}')


def apply():
    raw = vx.LIST.read_bytes()
    if hashlib.sha256(raw).hexdigest() != GEN.with_suffix('.base-sha').read_text():
        raise SystemExit('REFUSED: VX_candidates.json changed since `plan`; run plan again')
    if not BACKUP.exists():
        BACKUP.write_bytes(raw)
    tmp = vx.LIST.with_suffix('.json.vt7tmp')
    tmp.write_bytes(GEN.read_bytes())
    tmp.replace(vx.LIST)
    print(f'applied; backup {BACKUP}. Next: python -B VT6_ingest_one.py {NAME}')


GROUP = ['vx-proven-merge-02', 'vt4-w6t-compass-02', 'un-titans-06', 'w9-bosses-cr02']   # never ek5-tf21-wc (btl)


def verify():
    ok = NAME in vx.ingested()
    print('store entry:', vx.ingested().get(NAME))
    if ok:
        reg = json.loads(vx.LIST.read_text(encoding='utf-8'))
        cur = json.loads((vx.VX.ROOT / 'current.json').read_text(encoding='utf-8'))
        ok &= reg['layers'].get(OLD, {}).get('retired') is True
        _, problems, entries = vx.plan_group([NAME, *GROUP], reg['rules'], cur)
        print('group', [NAME, *GROUP], '->', entries, 'OK' if not problems else problems[:5])
        ok &= not problems
    print('VERIFY', 'OK' if ok else 'FAIL')
    raise SystemExit(0 if ok else 1)


def rollback():
    raw = vx.LIST.read_bytes()
    reg = json.loads(raw)
    reg['layers'].pop(NAME, None)
    reg['rules'].pop(NAME, None)
    if OLD in reg['layers']:
        reg['layers'][OLD].pop('retired', None)
    tmp = vx.LIST.with_suffix('.json.vt7tmp')
    tmp.write_bytes(dump(reg, raw))
    tmp.replace(vx.LIST)
    print('rolled back')


if __name__ == '__main__':
    {'plan': plan, 'apply': apply, 'verify': verify, 'rollback': rollback}.get((sys.argv[1:2] or [''])[0], lambda: print(__doc__))()
