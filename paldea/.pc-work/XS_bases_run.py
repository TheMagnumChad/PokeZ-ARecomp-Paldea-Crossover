"""XS proof runs for bases 2 (Schedar) and 3 (Navi), modelled on UT_run (private W4 QA field, PG flag table, private
seed) and the proven Fix-21 battle inputs (W6C_w6c-yng1-a23h: talk_close at 9200, A taps, ZL fight from 10400).

One spec per base runs two hidden phases on one private save chain:
  a  arrive at the barrage grunt (gate win seeded), menu "Bring it on!" -> STAND-IN sets RUSH_ACTIVE + RUSH_CLEAR, save.
  b  from a's saved file, arrive at the leader (DAN_<crew> marker seeded ON), Fix-21 leader battle, then the W9
     Starmobile (8 u toward the yard) with the lock-on pattern, save. The clear row = UT/PG first clear + XS marker
     write (XS_starfall_flags recipe for this crew; XS_cass beats need all five boss rows, not in this QA mount).
Pass: a: ACTIVE and CLEAR on. b: CROSSOVER_SV_DAN_<crew>_CLEAR on, FSYS_YMAP_SCENARIO_DAN_<crew> off, TM count +1.

  python -B XS_bases_run.py --specs              write D:/Games/Paldea/temp/xs/xs-<base>-a01{a,b}.json + -spec.json
  python -B XS_bases_run.py --dry-check BASE     static: both phases mounted on temp copies, flags/rows composed
  python -B XS_bases_run.py --run <a-plan>       lead slot only
"""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

os.environ.setdefault('W6T_PROFILE', 'stock')
import XS_bases2 as X2  # noqa: E402

X = X2.X
ut = X.UT
HERE = Path(__file__).resolve().parent
TEMP = Path('D:/Games/Paldea/temp')
OUT = TEMP / 'xs'
QA = ut.PRIVATE / 'unified-za-qa'
SAVE = Path('save/save_0/main')
SEED = 'lumiose-open-01'
QA_AREA = 'p1_wrld'
PG = ut.PRIVATE / 'chatgpt/PG/release/pg-progress-01-tf7-production/stock'
LABELS = {'schedar': 'xs-schedar-a01', 'navi': 'xs-navi-a01'}


def base_of(label):
    base, = [b for b, l in LABELS.items() if label.startswith(l)]
    return base


def record(base):
    X.use(base)
    return json.loads(ut.long(X.ROOT / f'{base}-01' / 'manifest.json').read_bytes())


def control(label):
    from W6C_run import BOOT, fight, talk_close
    taps = [f'{t}:A:10' for t in range(9720, 10261, 60)]
    save = ['15600:X:10', '15800:R:10', '16000:A:10']
    if label.endswith('a'):
        controls = [BOOT, *talk_close(9200), *taps, *(f'{t}:B:10' for t in range(10400, 15400, 90)), *save]
        return dict(label=label, stop_frame=16700, capture_frames=[4220, 8910, 9300, 9620, 9900, 10200, 10500, 12000, 15900],
                    input=','.join(controls), trace_reads=True, supplied_save_seed=SEED,
                    ut_ingredient={'label': label, 'phase': 'a'})
    controls = [BOOT, *talk_close(9200), *taps, *fight(10400, 13800), *(f'{t}:B:10' for t in range(13900, 14500, 90)),
                *fight(14600, 18600), *(f'{t}:B:10' for t in range(18700, 19300, 90)),
                '19500:X:10', '19700:R:10', '19900:A:10']
    frames = [4220, 8910, 9300, 9620, 10200, *range(10600, 19000, 400), 19300, 19800, 20200]
    return dict(label=label, stop_frame=20400, capture_frames=frames, input=','.join(controls), trace_reads=True,
                supplied_save_seed=SEED, ut_ingredient={'label': label, 'phase': 'b'})


def expectations(rec, phase):
    crew = rec['ut']['crew']['crew']
    if phase == 'a':
        return dict(flags=[rec['ut']['gate_flag'], ut.RUSH_ACTIVE, ut.RUSH_CLEAR], works=[], items=[])
    return dict(flags=[ut.CLEAR, f'FSYS_YMAP_SCENARIO_DAN_{crew}', rec['entries'][1]['ids']['flag']], works=[],
                items=[rec['ut']['reward']['item']])


def marker_rows(data):
    """XS_starfall_flags' recipe for this crew on the composed boss result (UT's row from ut.mount)."""
    import W6C_trigger as trigger
    import XS_starfall_flags as XF
    recipe, = [r for r in XF.recipes() if r.get('key') == ut.BOSS_KEY]
    recipe = dict(recipe, fifth=None)       # the other four clears are not in play here
    path, = list((Path(data) / 'mods').glob('*/romfs/' + ut.RESULT))
    rows = trigger.rows(path.read_bytes())
    new = XF.patch(rows, recipe)
    out = ut.replace_rows(path.read_bytes(), {i: r for i, r in enumerate(new) if r != rows[i]})
    tmp = path.with_suffix('.xs')
    tmp.write_bytes(out)
    tmp.replace(path)
    return sum(a != b for a, b in zip(rows, new))


def mount(value, data):
    import W6C_build as b
    import za_w4_area_layer as w4
    from PG_progression import saved_state
    from SL_run import fixture, save_codec

    label, phase = value['label'], value['phase']
    data = Path(data).resolve()
    if data != QA / label / 'data' and not data.is_relative_to(TEMP.resolve()):
        raise ValueError('XS requires a private QA copy')
    base = base_of(label)
    rec = record(base)
    crew = rec['ut']['crew']['crew']
    who = [e for e in rec['entries'] if e.get('trader')][0] if phase == 'a' else rec['entries'][1]
    x, y, z = who['za_xyz']
    data.mkdir(exist_ok=True)
    w4.mount({'area': QA_AREA, 'travel_position': [x + 1.0, y + 1.1, z]}, data, link_readonly_assets=True)
    home = data / 'mods/ut'
    home.mkdir()
    (home / 'mod.json').write_text(f'{{"name":"XS private QA {base} base","version":"0.1"}}\n', encoding='utf-8')
    flags = b.L['flags']
    for other in (data / 'mods').glob('*/romfs/' + flags):
        other.unlink()
    target = ut.long(home / 'romfs' / flags)
    target.parent.mkdir(parents=True, exist_ok=True)
    os.link(ut.long(PG / 'romfs' / flags), target)
    report = ut.mount(data, X.ROOT / f'{base}-01', qa_area=QA_AREA)
    report['marker_rows'] = marker_rows(data) if report['starmobile'] else 0
    layout, authenticate = save_codec()
    save = data.parent / SAVE
    if phase == 'b' and (QA / (label[:-1] + 'a') / SAVE).is_file():
        save.write_bytes((QA / (label[:-1] + 'a') / SAVE).read_bytes())       # phase a's saved result
    gates = [f'FSYS_YMAP_SCENARIO_DAN_{crew}'] if phase == 'b' else []
    events = [rec['ut']['gate_flag']] + ([ut.RUSH_ACTIVE, ut.RUSH_CLEAR] if phase == 'b' else [])
    seeded = fixture(save.read_bytes(), gates, None, layout, authenticate, event_gates=events)
    before = saved_state(seeded, layout, expectations(rec, phase))
    save.write_bytes(seeded)
    (data.parent / 'XS-before.json').write_text(json.dumps(before), encoding='utf-8')
    return dict(report, base=base, phase=phase, actor=who['name'])


def verify(label):
    from PG_progression import saved_state
    from SL_run import save_codec
    base, phase = base_of(label), label[-1]
    rec = record(base)
    expect = expectations(rec, phase)
    layout, authenticate = save_codec()
    raw = (QA / label / SAVE).read_bytes()
    if authenticate(raw[:-32]) != raw[-32:]:
        raise ValueError('XS post-run save authentication failed')
    after = saved_state(raw, layout, expect)
    before = json.loads((QA / label / 'XS-before.json').read_bytes())
    f = after['flags']
    if phase == 'a':
        passed = f[ut.RUSH_ACTIVE] and f[ut.RUSH_CLEAR]
    else:
        item = str(rec['ut']['reward']['item'])
        passed = (f[ut.CLEAR] and not f[f'FSYS_YMAP_SCENARIO_DAN_{rec["ut"]["crew"]["crew"]}']
                  and after['items'][item] == before['items'][item] + 1)
    (QA / label / 'XS-outcome.json').write_text(json.dumps(dict(before=before, after=after, passed=passed)), encoding='utf-8')
    return 0 if passed else 1


def specs():
    out = []
    for base, label in LABELS.items():
        rec = record(base)
        lead, car = rec['entries'][1], rec['ut']['starmobile']
        for phase in 'ab':
            (OUT / f'{label}{phase}.json').write_text(json.dumps(control(label + phase), indent=2) + '\n', encoding='utf-8')
        spec = dict(
            label=f'paldea-unified-za-{label}', cwd=HERE.as_posix(), timeout_seconds=3600,
            purpose=(f'{base.title()} base ({rec["ut"]["crew"]["leader_name"]}), hidden muted, private save chain. Phase a: '
                     'barrage grunt menu with the STAND-IN barrage (ACTIVE+CLEAR at once). Phase b from a\'s save: '
                     f'Fix-21 leader battle ({lead["sv_key"]}, Compass), then the Starmobile '
                     f'({car["encounter"]}) and the clear row (clear flag, DAN marker off, TM{rec["ut"]["reward"]["tm"]:03}).'),
            qa_checks=['a: talk prompt on the barrage grunt (W24 tr0600), 3-line menu, "Bring it on!" picked',
                       'a: no yard spawns (stand-in), save written', 'b: leader send-out after the pre-battle call',
                       'b: Starmobile on the field after the win, battle starts on lock-on',
                       'b: authenticated save: clear on, marker off, TM +1',
                       'Unverified: seed party strength vs Compass Lv 41-48; Starmobile direction from the arrival'],
            command=[Path(sys.executable).as_posix(), '-B', Path(__file__).as_posix(), '--run',
                     (OUT / f'{label}a.json').as_posix()],
            env={'BX_SV_FIXTURE': '1', 'W6T_PROFILE': 'stock', 'W6_TALK': 'tf21', 'XS_BARRAGE': 'standin', 'PYTHONIOENCODING': 'utf-8'})
        path = OUT / f'{label}-spec.json'
        path.write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
        out.append(path.as_posix())
    print('\n'.join(out))


def dry(base):
    import W6C_build as b
    from W7_sv_registration import rows as flag_rows
    import W6C_trigger as trigger
    label = LABELS[base]
    for phase in 'ab':
        with tempfile.TemporaryDirectory(dir=TEMP) as folder:
            out = Path(folder)
            save = out / SAVE
            save.parent.mkdir(parents=True)
            save.write_bytes((QA / '_supplied-saves' / SEED / SAVE).read_bytes())
            data = out / 'data'
            report = mount({'label': label + phase, 'phase': phase}, data)
            names = flag_rows(next((data / 'mods').glob('*/romfs/' + b.L['flags'])).read_bytes())[1]
            crew = report and record(base)['ut']['crew']['crew']
            want = [*ut.FLAGS, ut.CLEAR, f'FSYS_YMAP_SCENARIO_DAN_{crew}']
            counts = {f: names.count(f) for f in want}
            rows = [r for p in (data / 'mods').glob('*/romfs/' + ut.RESULT) for r in trigger.rows(p.read_bytes())
                    if r['kind'] == 20 and r['params'] == [ut.BOSS_KEY]]
            marker = any({'code': 8, 'params': [f'FSYS_YMAP_SCENARIO_DAN_{crew}', 'FALSE']} in g
                         for r in rows for br in r['branches'] for g in br['cmds'])
            longest = max(len(str(QA / (label + phase) / 'data' / p.relative_to(data))) for p in data.rglob('*') if p.is_file())
            print(f'{label}{phase}: starmobile={report["starmobile"]} flags={counts} result_rows={len(rows)} '
                  f'marker_write={marker} max_path={longest}')
            if any(n != 1 for n in counts.values()) or longest >= 260 or (phase == 'b' and not (report['starmobile'] and marker)):
                raise ValueError(f'{label}{phase}: composition check failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--specs', action='store_true')
    parser.add_argument('--dry-check', choices=sorted(LABELS))
    parser.add_argument('--run', type=Path)
    args = parser.parse_args()
    if args.specs:
        return specs()
    with patch.object(sys, 'argv', [sys.argv[0], '--stock', '--doubles', 'singles', '--tf7']):
        import W6T_trainers  # noqa: F401
    if args.dry_check:
        return dry(args.dry_check)
    import run_unified_za_qa as qa
    a = json.loads(args.run.read_bytes())
    if a != control(a['label']) or not a['label'].endswith('a'):
        raise ValueError('Unexpected XS QA plan')
    with patch.dict(qa.LAYERS, ut_ingredient='XS_bases_run'):
        if qa.main(args.run) or verify(a['label']):
            return 1
        b_path = args.run.with_name(args.run.name.replace('a.json', 'b.json'))
        if json.loads(b_path.read_bytes()) != control(a['label'][:-1] + 'b'):
            raise ValueError('Unexpected XS phase b plan')
        return qa.main(b_path) or verify(a['label'][:-1] + 'b')


if __name__ == '__main__':
    raise SystemExit(main())
