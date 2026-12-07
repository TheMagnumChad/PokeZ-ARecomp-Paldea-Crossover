"""W24f: W24 v3 base-pack bisect under MAX_PATH-safe QA labels, with a spawn-evidence gate.

Cause (W24_sv_npcs.md "W24f boot divergence"): the host builds its romfs index without long-path
support. The W24 mod's spawner-transform file is the longest mounted path (169 characters after
data/mods/). With a QA label of 23 characters or more, its full path reaches 260 characters and the
file is silently left out of the index ("204552 new romfs files", 3 directories fewer). Placement
then falls back to stock transforms, no W24 trsot is read and no NPC spawns. The stages are fine.

    python -B W24f_bisect.py --specs        write plans + specs (fresh labels) and D:/Games/Paldea/temp/w24f-ready.txt
    python -B W24f_bisect.py <plan.json>    slot entry: path guard, run, then the spawn gate

Exit code 3 = run VOID (no spawn evidence); judge nothing from its frames.
"""
import json
import re
import sys
from pathlib import Path

import W24_bisect3 as base
import FD_base_bisect  # noqa: F401  (registers the fd-* modes on base)

S = base.S
HERE = base.HERE
QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
TEMP = Path('D:/Games/Paldea/temp')
OLD = 'w24-nemona-v3-a01'
SPAWNER = ('world/ik_data/field/spawner_transform_data/placement_npc_spawner_transform/'
           'placement_npc_spawner_transform/placement_npc_spawner_transform_array.bin')
LIMIT = 259  # MAX_PATH 260 including the terminator
# label -> (bisect mode or None for the unchanged v3-01 stage, what is restored to v2)
RUNS = {
    'w24f-ctl': (None, 'nothing (v3-01 control: must reproduce the a01 Student stall or show the field)'),
    'w24f-mat': ('fd-material', 'materials + textures (.trmtr, .bntx)'),
    'w24f-skel': ('fd-skeleton', 'skeleton + springs/colliders (.trskl, .trssp)'),
    'w24f-mot': ('fd-motion', 'animation + motion (.tranm, .tracm, .traef, .tracl/.tracn/.tracp/.tracr/.tracs)'),
    'w24f-nm': ('fd-nonmesh', 'everything except .trmsh/.trmbf'),
}
STOP = 9800
CAPTURES = [8500, 8850, 8950, 9100, 9300, 9500, 9790]


def configure(label):
    mode = RUNS[label][0]
    if mode:
        base.configure(mode)
    return mode


def manifest():
    return json.loads((S.OVERLAY / 'overlay-manifest.json').read_bytes())


def mount_length(label, m):
    root = QA / label / 'data' / 'mods' / m.get('mod', S.MOD) / 'romfs'
    return len(str(root).replace('/', '\\')) + 1 + max(map(len, m['files']))


def expected_trsot(m):
    """trsot of the placed cast (Nemona + the three W6 NPCs); race bases 4088/4145 are templates only."""
    keys = [S.NEMONA_KEY, *S.CAST.values()]
    want = sorted(rel for key in keys for rel in S._pm(key)['files'] if rel.endswith('.trsot'))
    assert all(rel in m['files'] for rel in want)
    return want


def gate(label, m, write=True):
    out = QA / label
    reads = set()
    log = out / 'romfs-reads.log'
    if log.exists():
        reads = {line.split(' ', 1)[0] for line in log.read_text(errors='replace').splitlines() if line.strip()}
    want = expected_trsot(m)
    index = re.findall(r'romfs index: (\d+) files', (out / 'game.log').read_text(errors='replace')) if (out / 'game.log').exists() else []
    result = {
        'label': label, 'stage': S.STAGE,
        'spawner_transform_read': SPAWNER in reads,
        'trsot_expected': want, 'trsot_missing': [rel for rel in want if rel not in reads],
        'romfs_index': [int(n) for n in index],
    }
    result['spawned'] = result['spawner_transform_read'] and not result['trsot_missing']
    result['verdict'] = 'judge frames' if result['spawned'] else 'VOID: no spawn evidence, do not judge'
    text = json.dumps(result, indent=2) + '\n'
    if out.exists():
        (out / 'w24f-gate.json').write_text(text, encoding='utf-8')
    TEMP.mkdir(exist_ok=True)
    (TEMP / f'{label}-gate.json').write_text(text, encoding='utf-8')
    print(f"W24f gate {label}: spawner={result['spawner_transform_read']} "
          f"trsot={len(want) - len(result['trsot_missing'])}/{len(want)} -> {result['verdict']}")
    return result['spawned']


def write_specs():
    specs = []
    for label, (mode, restored) in RUNS.items():
        configure(label) if mode else None
        if not mode:
            base_stage = 'paldea-w24-sv-npcs-v3-01'
            assert S.STAGE == base_stage, S.STAGE
        m = manifest()
        assert m['stage'] == S.STAGE and m.get('bisect') == mode, (m['stage'], m.get('bisect'))
        length = mount_length(label, m)
        assert length <= LIMIT - 10, (label, length)
        assert len(expected_trsot(m)) == 4 and SPAWNER in m['files']
        assert not (QA / label).exists(), label
        plan = HERE / f'W24f_{label}.json'
        ctrl = json.loads((HERE / f'W24_{OLD}.json').read_bytes())
        ctrl.update(label=label, stop_frame=STOP, capture_frames=CAPTURES)
        ctrl['input'] = ','.join(k for k in ctrl['input'].split(',') if int(k.split(':')[0]) < STOP)
        ctrl['w24_ingredient']['w24'] = S.STAGE
        base.write_json(plan, ctrl)
        spec = json.loads((HERE / f'W24_{OLD}-spec.json').read_bytes())
        spec.update(label='paldea-unified-za-' + label, purpose=(
            f'W24f base-pack bisect, stage {S.STAGE}; v2 restored: {restored}. Short label keeps the W24 mount '
            f'at {length} characters (the 260+ runs never indexed the spawner transform). Stop {STOP}, '
            f'{len(CAPTURES)} captures 8500-9790. The runner exits 3 (VOID) unless romfs-reads shows the '
            f'spawner-transform read and all 4 tr4xxx trsot reads; gate in <qa>/w24f-gate.json.'))
        spec['command'][2:] = [Path(__file__).resolve().as_posix(), plan.as_posix()]
        target = HERE / f'W24f_{label}-spec.json'
        base.write_json(target, spec)
        specs.append(target)
        print(label, S.STAGE, length)
        # reset S to the v3-01 defaults for the next control
        S.STAGE, S.OUT = 'paldea-w24-sv-npcs-v3-01', S.C3.X.W24 / 'stage-v3-01'
        S.OVERLAY = S.OUT / 'overlay'
        S.ROMFS = S.OVERLAY / 'mods' / S.MOD / 'romfs'
    TEMP.mkdir(exist_ok=True)
    (TEMP / 'w24f-ready.txt').write_text(''.join(p.as_posix() + '\n' for p in specs), encoding='utf-8')
    return specs


def run(path):
    control = json.loads(path.read_bytes())
    label = control['label']
    configure(label)
    m = manifest()
    length = mount_length(label, m)
    if length > LIMIT:
        raise SystemExit(f'W24f: mount path {length} > {LIMIT} characters; the spawner transform would not be indexed')
    import run_unified_za_qa as qa
    qa.LAYERS['w24_ingredient'] = 'W24_layer3'
    code = qa.main(path)
    spawned = gate(label, m)
    if code:
        return code
    return 0 if spawned else 3


if __name__ == '__main__':
    if sys.argv[1:] == ['--specs']:
        for p in write_specs():
            print(p.as_posix())
    elif sys.argv[1:2] == ['--gate']:
        # static re-check of an existing QA dir: --gate <label>
        configure(sys.argv[2])
        raise SystemExit(0 if gate(sys.argv[2], manifest()) else 3)
    else:
        raise SystemExit(run(Path(sys.argv[1])))
