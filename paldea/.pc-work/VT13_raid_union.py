"""VT13: Compass raid sidecar stage with NO cap drop, for a host whose alias table is the stock+Compass union.

VT12_raid_compass.py (queued as vt12-raid-compass-01, not edited) fits the unchanged za-mh-16 by giving the first 62
admitted Compass choices the 62 stock aliases and leaving 3 Terarium raids out. The cap is not a C limit:
MH16_cv_sidecar.c sizes everything from CVS_ALIAS_COUNT (CVS_MAX_ALIASES 1024); the 62 comes from MH16_cv_build.py
generating the defines from the one pinned stock FG stage (ALIASES = 62). With a host built from the union list
(temp/vt/vt13/cv-union-aliases.json: 62 stock + 3 Compass = 65, FNV-checked) this stage keeps all 65:
the first 62 admitted choices take the stock aliases (as VT12), the rest keep CV's own alias digest(choice, day).

  VT13_raid_union.py build     slot job -> private/vt13-raid-compass-union/<CV stage name>
  VT13_raid_union.py aliases   print the union (65) the host needs; writes nothing
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import VT12_raid_compass as V  # noqa: E402

ROOT = V.PRIV / 'vt13-raid-compass-union'
UNION = Path('D:/Games/Paldea/temp/vt/vt13/cv-union-aliases.json')


def build():
    import CV_raids as C
    import CV_raid_native as N
    aliases, fg_cat = V.stock_aliases(), V.js(V.FG / 'catalogue.json')
    union = set(json.loads(UNION.read_text(encoding='utf-8'))['union_sorted'])
    orig_layer, orig_triggers, orig_seal = N.build_layer, N.triggers, C.seal

    def build_layer(data, lineup, *a, sidecar=False, replay=False, **k):
        if sidecar and not replay:
            assert data['active_progress_flags'] == fg_cat['active_progress_flags'] and data['day'] == fg_cat['day']
        return orig_layer(data, lineup, *a, sidecar=sidecar, replay=replay, **k)

    def triggers(active, **k):
        if k.get('sidecar'):
            for row, alias in zip(active, aliases):     # extra rows keep CV's own alias
                row['won'] = alias
        return orig_triggers(active, **k)

    def seal(stage, files, **fields):
        side = json.loads(files['cv-sidecar.json'])
        assert set(side['aliases']) == union, 'alias set is not the planned stock+Compass union'
        fm = V.js(V.FG / 'manifest.json')
        bad = [k for k in V.SAME if fields.get(k) != fm.get(k)]
        assert not bad, f'inputs differ from the stock FG stage: {bad}'
        fields.update(vt13={'alias_rule': 'first 62 admitted -> stock FG aliases; rest keep digest(choice, day)',
                            'aliases': len(side['aliases']), 'host': 'needs CVS_ALIAS_COUNT = union (65)'})
        return orig_seal(stage, files, **fields)

    N.build_layer, N.triggers, C.seal, C.ROOT = build_layer, triggers, seal, ROOT
    sys.argv = ['CV_raids.py', *V.ARGS]
    C.main()


if __name__ == '__main__':
    cmd = sys.argv[1:2]
    if cmd == ['build']:
        build()
    elif cmd == ['aliases']:
        u = json.loads(UNION.read_text(encoding='utf-8'))
        print(len(u['union_sorted']), 'aliases; Compass extra:', u['compass_extra'])
    else:
        raise SystemExit(__doc__)
