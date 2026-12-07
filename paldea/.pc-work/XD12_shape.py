"""XD12 item 2: stock-shaped Titan trigger rows, applied at overlay time (static builder + t01 twin; nothing queued).

UN (kind-20 Titan result rows) and UW (kind-1 Arven talk, kind-10 picnic-menu results) put SEVERAL conditions in ONE
condition group: conds = [[a, b, c]]. Stock Z-A almost never does that (trigger_map_t2: 545 of 545 groups hold one
condition; boss table: 5237 of 5238). Stock chains conditions as one group EACH, groups AND-ed:
  trigger_map_t2 row 32  npc_main_pa_boss  : [[work_condition SYS_WORK_QUEST_88 op5 255], [flag_condition op2 ...]]
  trigger_map_t2 row 36  npc_A01_r04_0146 : [[phase_condition op5 20000], [flag_condition op2 flag_ReceiveNPC_02]]
This module rewrites every Titan row (any branch that mentions FSYS_YMAP_SCENARIO_NUSI*, FEVT_NUSHI*, WEVT_NUSHI*,
CROSSOVER_UW_*, CROSSOVER_UN_* or FSYS_RIDE_*) to that shape: conds [[a],[b],[c]], same order, same commands. Rows are
re-encoded in place (XD11_talk.rebuild: readback equal, field census equal); no row is added or moved.

Overlay key `stock_shape: true` (after the XD8 chain) reshapes the served trigger_map_t2 and
trigger_boss_battle_global (the overlay's copy when one exists, else the served one).
usage: XD12_shape.py census | spec | dry | run <plan.json> | check <plan.json>"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import XD8_klawf as XD8  # noqa: E402  (XD chain: arrival/event + pc6gc + titan-scale-03 last)

XD = XD8.XD
LABEL = 'xd-klawf-t04'
FILES = ('ik_event/bin/trigger/map/trigger_map_t2.bin',
         'ik_event/bin/trigger/boss_battle/trigger_boss_battle_global.bin')
TITAN = re.compile(r'^(FSYS_YMAP_SCENARIO_NUSI|FEVT_NUSHI_|WEVT_NUSHI_|CROSSOVER_UW_|CROSSOVER_UN_|FSYS_RIDE_)')
_overlay8 = XD.overlay


def titan_row(r):
    return any(TITAN.match(p or '') for b in r['branches'] for g in b['conds'] for c in g for p in (c['params'] or ()))


def reshape(raw):
    import W6C_trigger as T
    import XD11_talk as X
    rows = T.rows(raw)
    new, n = {}, 0
    for r in rows:
        if titan_row(r) and any(len(g) > 1 for b in r['branches'] for g in b['conds']):
            row = json.loads(json.dumps(r))
            for b in row['branches']:
                b['conds'] = X.stock_shape(b['conds'])
            key = (r['kind'], tuple(r['params'] or ()))
            if key in new:
                raise ValueError(f'two Titan rows share {key}')
            new[key] = row
            n += 1
    return (X.rebuild(raw, new) if new else raw), n


def overlay(value, overlay_romfs):
    value = dict(value)
    shape = value.pop('stock_shape', False)
    state = _overlay8(value, overlay_romfs)
    out, counts = Path(overlay_romfs), {}
    if shape:
        for rel in FILES:
            t = out / rel
            body, n = reshape(t.read_bytes() if t.exists() else XD.served(overlay_romfs, rel))
            counts[rel.split('/')[-1]] = n
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_bytes(body)
    return dict(state, stock_shape=counts)


XD.overlay = overlay


def plan():
    p = json.loads((HERE / 'XD8_xd-klawf-t01.json').read_text(encoding='utf-8'))
    p['label'] = LABEL
    p[XD.KEY] = dict(p[XD.KEY], stock_shape=True)
    return p


SEE = ('xd-klawf-t04 = xd-klawf-t01 with every Titan trigger row in stock condition shape (one condition per group, '
       'groups AND-ed, as stock trigger_map_t2 rows 32/36). Use it ONLY if t01 shows a Titan condition misfiring '
       '(phase 2 never appears, Arven never appears or appears early, or a result row fires twice). Expect exactly '
       "t01's frames and flags; the log line stock_shape gives the reshaped row counts.")


def main():
    cmd = sys.argv[1]
    if cmd == 'census':
        import W6C_trigger as T
        g = XD8.T3.xd_group() if hasattr(XD8, 'T3') else None
        import XD8_titan_scale3 as T3
        g = T3.xd_group()
        for rel in FILES:
            raw = (g / 'romfs' / rel).read_bytes()
            body, n = reshape(raw)
            multi = sum(1 for r in T.rows(body) if titan_row(r) and any(len(x) > 1 for b in r['branches']
                                                                        for x in b['conds']))
            print(rel.split('/')[-1], 'titan rows reshaped', n, 'left multi', multi)
    elif cmd == 'spec':
        import XD9_titans as X9
        spec = X9.write_spec(plan(), SEE, stem='XD12')
        d = json.loads(spec.read_text(encoding='utf-8'))
        d['command'][2] = Path(__file__).as_posix()
        d['purpose'] = d['purpose'].replace('Titan spawner on ground, ', '')
        spec.write_text(json.dumps(d, indent=1), encoding='utf-8')
        print(spec)
    elif cmd == 'dry':
        import shutil
        import XD8_titan_scale3 as T3
        p = plan()
        d = Path('D:/Games/Paldea/temp/xd/xd12-dry') / p['label']
        shutil.rmtree(d, ignore_errors=True)
        ov = d / 'data' / 'mods' / 'test-overlay' / 'romfs'
        ov.mkdir(parents=True)
        pin = json.loads(Path('D:/Games/Paldea/shared-build/current.json').read_text(encoding='utf-8'))
        (d / 'vp-shared.json').write_text(json.dumps({'pin': pin, 'candidates': {'entry': str(T3.xd_group())}}))
        try:
            st = XD.overlay(p[XD.KEY], str(ov))
            print(LABEL, json.dumps({'files': sum(1 for f in ov.rglob('*') if f.is_file()),
                                     'stock_shape': st['stock_shape'], 'titan_files': st.get('titan_files')}))
        finally:
            shutil.rmtree(d, ignore_errors=True)
    elif cmd == 'check':
        print(json.dumps(XD.static(json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig')))))
    elif cmd == 'run':
        raise SystemExit(XD.run(sys.argv[2]))


if __name__ == '__main__':
    main()
