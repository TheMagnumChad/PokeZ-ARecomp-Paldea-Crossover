"""WJ r16: two stock-control QA layers for the gift/trade traces (TR-GP-1, TR-TRADE-1), W6C_ctl's a16c method.

The seed lumiose-open-01 has every quest finished (SYS_WORK_QUEST_1/4/18/32/61/72 = 255), so no stock save reaches a
gift or the Heracross trade by play. Both layers reuse the one proven route to a stock talk on that seed (W6C a16c:
stock npc_sub004_001, travel landing 1 u +x, talk at ~9464; the battle there really ran) and add ONE kind-1 row
[QUEST_4 == 255] ahead of the stock 255 row of trigger_sub_0004, stock bytes otherwise untouched:
  gp     -> command 10 [test_encount_init_poke_0, NONE, NONE, NONE, MAPNAME_LUMIOSE]   (stock starter award, Chikorita Lv5:
            the exact command trigger_main_01's kind-10 Ev_m01_0060 row runs)
  trade  -> command 22 Ev_sub_001_010   (the stock Pikachu -> Heracross trade event; its kind-10 award row in
            trigger_sub_0001 needs QUEST_1 == 10, so no Heracross is given and no quest state changes)
Mount (run_unified LAYERS key wj_trace_ingredient): the trigger member + W6C's signed travel tables retargeted to the
landing (W6C_t1_layer.route). Usage: WJ_trace_ctl.py build | check
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W6C_ctl as C  # noqa: E402  (stock rows, seed read, landing)
import W6C_build as B  # noqa: E402
import W6C_trigger as T  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
VARIANTS = {
    'gp': [{'code': 10, 'params': ['test_encount_init_poke_0', 'NONE', 'NONE', 'NONE', 'MAPNAME_LUMIOSE']}],
    'trade': [{'code': 22, 'params': ['Ev_sub_001_010']}],
}
MOD = 'wj-trace-ctl'


def out(v):
    return PRIVATE / f'wj-ctl-{v}-01'


def build_files(v):
    data = B._za(C.MEMBER)
    rows = C.stock_rows(data)
    row = {'kind': 1, 'params': [C.NPC], 'branches': [{'conds': C._cond(C.SEED_WORK), 'cmds': [VARIANTS[v]]}]}
    body = T.append(data, [row], before=3)
    got = T.rows(body)
    if got[:3] != rows[:3] or got[3] != row or got[4] != rows[3]:
        raise ValueError('control row did not read back ahead of the stock 255 row')
    work = C.seed_work()
    if work['value'] != C.SEED_WORK:
        raise ValueError(f'seed {C.WORK} is {work["value"]}')
    return {C.MEMBER: body}, {'stage': out(v).name, 'variant': v, 'added_row': row, 'seed_work': work,
                              'travel_position': list(C.LANDING), 'npc': C.NPC}


def build(v):
    files, info = build_files(v)
    root = out(v) / 'romfs'
    for rel, body in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(body)
    (out(v) / 'manifest.json').write_text(json.dumps({**info, 'files': {r: sha256(b).hexdigest() for r, b in files.items()}},
                                                     indent=1))
    return info


def check(v):
    m = json.loads((out(v) / 'manifest.json').read_text())
    files, _ = build_files(v)
    for rel, h in m['files'].items():
        if not (sha256((out(v) / 'romfs' / rel).read_bytes()).hexdigest() == h == sha256(files[rel]).hexdigest()):
            raise ValueError(f'{out(v).name}: {rel} differs from a rebuild')
    return m


def _variant(value):
    v = value.get('variant')
    if v not in VARIANTS or [round(x, 3) for x in value['travel_position']] != [round(x, 3) for x in C.LANDING]:
        raise ValueError(f'unexpected wj_trace_ingredient {value!r}')
    return v


def dry_check(value):
    import W6C_t1_layer as L1
    v = _variant(value)
    m = check(v)
    return {'stage': m['stage'], 'files': sorted(m['files']), 'travel_tables': sorted(L1.route(value['travel_position']))}


def mount(value, data):
    import W6C_t1_layer as L1
    v = _variant(value)
    m = check(v)
    dst = Path(data) / 'mods' / MOD
    if dst.exists():
        raise ValueError('wj-trace-ctl already mounted')
    tables = L1.route(value['travel_position'])
    for rel in list(m['files']) + list(tables):
        for mod in (Path(data) / 'mods').iterdir() if (Path(data) / 'mods').exists() else ():
            if mod.name != MOD and (mod / 'romfs' / rel).exists():
                raise ValueError(f'another mounted mod also replaces {rel}')
    for rel in m['files']:
        os.makedirs(os.path.dirname(L1.L6._long(dst / 'romfs' / rel)), exist_ok=True)
        shutil.copyfile(out(v) / 'romfs' / rel, L1.L6._long(dst / 'romfs' / rel))
    for logical, payload in tables.items():
        target = dst / 'romfs' / logical
        os.makedirs(os.path.dirname(L1.L6._long(target)), exist_ok=True)
        with open(L1.L6._long(target), 'xb') as f:
            f.write(payload)
    (dst / 'mod.json').write_text(json.dumps({'name': MOD, 'author': 'WJ (private)', 'version': '0.1',
                                              'description': 'WJ trace stock control (private QA only)'}) + '\n')
    return {'mode': 'wj-trace-ctl', 'variant': v, 'files': sorted(m['files']), 'travel_tables': sorted(tables)}


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'check'
    for v in VARIANTS:
        print(json.dumps(build(v) if cmd == 'build' else {'ok': True, 'stage': check(v)['stage']}, default=str)[:300])
