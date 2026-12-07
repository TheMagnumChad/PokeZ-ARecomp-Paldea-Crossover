"""VT4: queueable Area One Janitor (area01_trainer_cleaning) talk+battle specs, plain vs Compass, on the SHARED build.

Same base as XD2/XD9 (za-mh-75 + pc6gc; VX shared build + candidate_layers; per-run test overlay), so it checks what
the player gets, not a W6T full mount:
  plain    candidate_layers ['vx-proven-merge-02']                       (W6T stock teams un-shadowed: Gokurin Lv5)
  compass  candidate_layers ['vt4-w6t-compass-02', 'vx-proven-merge-02']  (Compass + W12: Gokurin Lv8, Umidhiguda Lv10)
           NEEDS the VX ingest of vt4-w6t-compass-02 first (temp/vt/vx-ingest-note.md); `preflight` refuses until then.
Test overlay (this module's overlay(), the VX contract): XD_klawf.arrival moves the Poco travel row to 2 m in front of
the Janitor, plus the sha-pinned pc6gc trinity_config (XD2_klawf.memory_files). Inputs = proven Fix 21 run w6c-yng1-a23h
verbatim (boot, Poco travel 1850-3010, four-facing talk taps 9200-9620, text A 9720-10260, lock-on + move cycles
10400-13765, closing A to 15660), the same travel XD2's a03 used to arrive by 9300.
  python VT4_cleaner.py specs        -> VT4_vt4-cleaner-{plain,compass}-01[-spec].json (refuses overwrite)
  python VT4_cleaner.py dry          overlay into a scratch run dir from the current pin (no launch)
  python VT4_cleaner.py preflight    registry layers + order, pc6gc pins, labels free, served Janitor team
  python VT4_cleaner.py run PLAN     the slot command (run_unified_za_qa with this layer)"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
KEY = 'vt4_cleaner'
STAGE = PRIVATE / 'w6t-ds01-t1-r2-tf22/overlay/overlay-manifest.json'
PROVEN = HERE / 'W6C_w6c-yng1-a23h.json'          # Fix 21: the first real talk-started battle
LAYERS = {'plain': ['vx-proven-merge-02'], 'compass': ['vt4-w6t-compass-02', 'vx-proven-merge-02']}
EXPECT = {'plain': 'Gokurin Lv5 (one)', 'compass': 'Gokurin Lv8 + Umidhiguda Lv10'}
OFFSET = 2.0                                        # m on +z from the Janitor; the four-facing taps cover the facing


def janitor():
    t, = (t for t in json.loads(STAGE.read_text(encoding='utf-8'))['trainers'] if t['sv_id'] == 'area01_trainer_cleaning')
    x, y, z = json.loads(t['za_xyz']) if isinstance(t['za_xyz'], str) else t['za_xyz']
    return t, [x, y, z + OFFSET]


def overlay(value, overlay_romfs):
    """VX contract: only the arrival row and the pc6gc memory files go into the test overlay."""
    import XD_klawf as XD
    import XD2_klawf as XD2                         # import patches XD.overlay/env_of (unused here; we call arrival)
    XD.require(set(value) == {'arrival_xyz', 'memory'}, f'VT4: {value}')
    files = {XD.JUMP: XD.arrival(XD.served(overlay_romfs, XD.JUMP), tuple(value['arrival_xyz']))}
    files.update(XD2.memory_files(value['memory']))
    for logical, body in files.items():
        t = Path(overlay_romfs) / logical
        XD.require(not t.exists(), f'VT4: two overlay writers for {logical}')
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(body)
    return {'vt4_overlay': sorted(files)}


def plans():
    a23h = json.loads(PROVEN.read_text(encoding='utf-8'))
    t, at = janitor()
    out = {}
    for kind, layers in LAYERS.items():
        out[kind] = {'trace_reads': True, 'shared_build': True, 'fail_fast_boot_s': 300, 'candidate_layers': layers,
                     'label': f'vt4-cleaner-{kind}-01', 'supplied_save_seed': a23h['supplied_save_seed'],
                     'stop_frame': a23h['stop_frame'], 'capture_frames': a23h['capture_frames'], 'input': a23h['input'],
                     KEY: {'arrival_xyz': at, 'memory': 'pc6gc'},
                     'vt4': {'trid': t['trid'], 'npc': t['npc'], 'expect': EXPECT[kind], 'inputs_from': 'w6c-yng1-a23h'}}
    return out


def write_specs():
    for kind, p in plans().items():
        cp, sp = HERE / f'VT4_{p["label"]}.json', HERE / f'VT4_{p["label"]}-spec.json'
        for x in (cp, sp, PRIVATE / 'runs' / p['label'], PRIVATE / 'unified-za-qa' / p['label']):
            if x.exists():
                raise SystemExit(f'exists: {x} (new label instead)')
        cp.write_text(json.dumps(p, indent=1), encoding='utf-8')
        spec = {'label': 'paldea-unified-za-' + p['label'],
                'purpose': (f'VT4 Compass check ({kind}): Area One Janitor {p["vt4"]["trid"]} talk + battle on za-mh-75 + '
                            f'pc6gc, VX shared build + candidate_layers {p["candidate_layers"]} + VT4 overlay (Poco '
                            f'arrival 2 m from the Janitor, pc6gc). Inputs = proven Fix 21 run w6c-yng1-a23h. SEE: the '
                            f'opponent sends out {EXPECT[kind]}. Hidden, muted, private save copy.'
                            + (' Needs VX ingest of vt4-w6t-compass-02 first.' if kind == 'compass' else '')),
                'cwd': HERE.as_posix(), 'timeout_seconds': 2400,
                'command': [PY, '-B', (HERE / 'VT4_cleaner.py').as_posix(), 'run', cp.as_posix()],
                'env': {'PYTHONIOENCODING': 'utf-8', 'SR_FAST_STAGE': '1', 'FT_BC': 'on', 'W4T_IDX': 'keep',
                        'VP_TEST_HOST': 'za-mh-75', 'LARECOMP_APP_MEMORY_MB': '6336'}}
        sp.write_text(json.dumps(spec, indent=1), encoding='utf-8')
        print(sp.as_posix())


def dry():
    """Overlay into a scratch D: run dir as a run would (vp-shared.json = current pin, no candidates group)."""
    for kind, p in plans().items():
        d = Path('D:/Games/Paldea/temp/vt/vt4-dry') / p['label']
        shutil.rmtree(d, ignore_errors=True)
        ov = d / 'data' / 'mods' / 'test-overlay' / 'romfs'
        ov.mkdir(parents=True)
        pin = json.loads(Path('D:/Games/Paldea/shared-build/current.json').read_text(encoding='utf-8'))
        (d / 'vp-shared.json').write_text(json.dumps({'pin': pin}))
        try:
            st = overlay(p[KEY], str(ov))
            print(kind, json.dumps(dict(st, files=sum(1 for f in ov.rglob('*') if f.is_file()))))
        finally:
            shutil.rmtree(d, ignore_errors=True)


def preflight():
    import VX_candidates as vx
    import VT3_w6t_compass as V3
    import XD2_klawf as XD2
    reg = json.loads(vx.LIST.read_bytes())
    ok = True
    XD2.memory_files('pc6gc')                                   # raises if the pinned trowc changed
    for kind, p in plans().items():
        miss = [n for n in p['candidate_layers'] if n not in reg['layers']]
        free = not any((PRIVATE / d / p['label']).exists() for d in ('runs', 'unified-za-qa'))
        team = '-'
        if not miss:
            body = (V3.MERGE / V3.REL).read_bytes()
            for n in p['candidate_layers'][:-1]:                # patch layers apply onto proven (vx rule 'before')
                pat = PRIVATE / reg['layers'][n]['patches'] / (V3.REL + '.json')
                body = vx.apply_patch(V3.REL, json.loads(pat.read_text(encoding='utf-8')), body)
            team = V3.team(V3.rows(body)[p['vt4']['trid']])
        good = not miss and free and team != '-'
        ok &= good
        print(f'{kind}: {"OK" if good else "REFUSED"} layers missing {miss}; label free {free}; served team [{team}] '
              f'(expect {p["vt4"]["expect"]})')
    return ok


def run(plan):
    import run_unified_za_qa as qa
    qa.LAYERS[KEY] = 'VT4_cleaner'
    return qa.main(Path(plan))


if __name__ == '__main__':
    cmd = sys.argv[1:2]
    if cmd == ['specs']:
        write_specs()
    elif cmd == ['dry']:
        dry()
    elif cmd == ['preflight']:
        raise SystemExit(0 if preflight() else 1)
    elif cmd == ['run']:
        raise SystemExit(run(sys.argv[2]))
    else:
        raise SystemExit(__doc__)
