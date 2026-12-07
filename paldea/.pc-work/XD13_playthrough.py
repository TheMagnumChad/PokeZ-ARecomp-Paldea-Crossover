"""XD13 items 4+5: static Path of Legends playthrough + Titan pin check (read only; nothing mounted or written but a
temp dry overlay that is deleted).

Writers are decoded command-8 TRUE writes in the trigger tables a run serves. A branch can fire once every flag it
requires (op 1) is already set. This is optimistic: op-2, work, phase and battle outcome are ignored, so a reachable
flag means "some branch can write it", not proven timing.

Layers:
  before = the XD candidate group (UN/UW titans-06, w9 bosses, XD event) + titan-talk-01's trigger_map_t2 (XD11)
  after  = before + this round's XD13 overlay (legends-arven-02 composed, production branches only: qa off)
Sequence: D:/Games/Paldea/temp/xg/paldea-marker-sequences.tsv, story "Path of Legends", ACTIVE rows in order, then
the port's completion flag. Seeds: flags the opening sets before Path of Legends starts (RN lighthouse 0185 + XG's
Klawf display), named in SEED.
Pins: xg-map-pins-03 Titan pins (reveal_flag / clear_flag) + xg-travel-unlock-07's Klawf display override.
usage: XD13_playthrough.py"""
import csv
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
TSV = Path('D:/Games/Paldea/temp/xg/paldea-marker-sequences.tsv')
TABLES = ('ik_event/bin/trigger/map/trigger_map_t2.bin',
          'ik_event/bin/trigger/boss_battle/trigger_boss_battle_global.bin',
          'ik_event/bin/trigger/trainer_battle/trigger_trainer_battle_global.bin')
SEED = {'PLD_EK_S1_LH_0185', 'CROSSOVER_XG_PATH_KLAWF_DISCOVERED'}
KEYS = ('IWA', 'HIKOU', 'HAGANE', 'JIMEN', 'DRAGON')


def branches(raws):
    import W6C_trigger as T
    out = []
    for rel, raw in raws.items():
        for r in T.rows(raw):
            for b in r['branches']:
                need = {c['params'][0] for g in b['conds'] for c in g if c['name'] == 'flag_condition' and c['op'] == 1}
                sets = {c['params'][0] for g in b['cmds'] for c in g if c['code'] == 8 and c['params'][1] == 'TRUE'}
                if sets:
                    out.append((need, sets, rel.split('/')[-1], r['kind'], tuple(r['params'] or ())))
    return out


def closure(bs, seed):
    have, how = set(seed), {}
    grew = True
    while grew:
        grew = False
        for need, sets, rel, kind, params in bs:
            if need <= have and not sets <= have:
                for f in sets - have:
                    how[f] = (rel, kind, params, sorted(need))
                have |= sets
                grew = True
    return have, how


def sequence():
    rows = [r for r in csv.DictReader(TSV.open(encoding='utf-8-sig'), delimiter='\t')
            if r['story'] == 'Path of Legends' and r['action'] == 'ACTIVE']
    return [(r['event'], r['marker_flag']) for r in rows]


def layers(after):
    import XD8_titan_scale3 as T3
    g = T3.xd_group() / 'romfs'
    import W6C_build as b
    mods = [Path(m) / 'romfs' for m in json.loads(Path('D:/Games/Paldea/shared-build/current.json').read_text(
        encoding='utf-8'))['mods'].values()]
    raws = {rel: next(((r / rel).read_bytes() for r in [g, *mods] if (r / rel).is_file()), None) or b._za(rel)
            for rel in TABLES}
    raws[TABLES[0]] = (PRIV / 'xd/titan-talk-01/romfs' / TABLES[0]).read_bytes()
    if after:
        import XD13_legends as X
        d = Path('D:/Games/Paldea/temp/xd/xd13-play')
        shutil.rmtree(d, ignore_errors=True)
        ov = d / 'data/mods/test-overlay/romfs'
        for rel in TABLES[:1]:                        # compose over titan-talk-01's map table, as a run would serve it
            (ov / rel).parent.mkdir(parents=True, exist_ok=True)
            (ov / rel).write_bytes(raws[rel])
        pin = json.loads(Path('D:/Games/Paldea/shared-build/current.json').read_text(encoding='utf-8'))
        (d / 'vp-shared.json').write_text(json.dumps({'pin': pin, 'candidates': {'entry': str(T3.xd_group())}}))
        try:
            X.compose(str(ov), False)
            for rel in TABLES:
                if (ov / rel).is_file():
                    raws[rel] = (ov / rel).read_bytes()
        finally:
            shutil.rmtree(d, ignore_errors=True)
    return raws


def main():
    seq = sequence() + [('legend_0120 (port)', 'CROSSOVER_PATH_LEGENDS_DONE')]
    report = {}
    for tag in ('before', 'after'):
        have, how = closure(branches(layers(tag == 'after')), SEED)
        first = next(((e, f) for e, f in seq if f not in have), None)
        report[tag] = {'first_unsettable': first, 'steps': [(e, f, f in have, how.get(f, ('seed',) if f in SEED
                                                                                    else None)) for e, f in seq]}
        if tag == 'after':
            import XG_release_stage  # noqa: F401  (only for the flag name)
            pins = json.loads((PRIV / 'xg-map-pins-03/pins.json').read_text(encoding='utf-8'))['pins']
            pw = json.loads((PRIV / 'xg-travel-unlock-07/phase-writers.json').read_text(encoding='utf-8'))['klawf']
            out = []
            for p in pins:
                if p.get('pin_class') != 'titan':
                    continue
                for role in ('reveal_flag', 'clear_flag'):
                    f = p[role]
                    out.append((p['id'], role, f, f in have, how.get(f)))
            ov = pw['reveal_override']
            for role in ('show_when', 'hide_when'):
                f = ov[role]
                out.append(('NUSI_IWA override', role, f, f in have, how.get(f, ('seed',) if f in SEED else None)))
            report['pins'] = out
    print(json.dumps(report, indent=1, default=list))


if __name__ == '__main__':
    main()
