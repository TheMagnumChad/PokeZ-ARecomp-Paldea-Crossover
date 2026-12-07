"""JX: native QA of JM's three SV cast characters (jm-ch-compass-qa-tf6-w6-01) up close.

The JM stage alone cannot spawn them: its CH base has no W6 spawner scenes. This QA stage is the W24h world (W6C -05
spawners + tables, REV 03 packs) with Nemona, the Youngster and the Student moved beside the arrival point and turned
to face the arrival camera; every cast pack file is checked byte-identical to the JM stage's. It tests those three
characters' packs / templates, not JM's CH service rows or tables. The unused second Youngster is moved far away.

    python -B JX_jm_cast_qa.py --stage          -> private/w24/stage-jx-cast-01 (never overwrites; hard links)
    python -B JX_jm_cast_qa.py --specs          -> plan/spec + D:/Games/Paldea/temp/jx-ready.txt
    python -B JX_jm_cast_qa.py <plan.json>      slot entry: path guard, run, spawn gate (exit 3 = VOID)
Static builders only: no game, lock or compiler.
"""
import json
import math
import os
import sys
from hashlib import sha256
from pathlib import Path

os.environ['W24_C3_REV'] = '03'                 # before W24_stage3 / W24_convert3 are imported
os.environ.pop('W24_C3_OUT', None)
import W24_bisect3 as base  # noqa: E402
import W24f_bisect as F  # noqa: E402

S = base.S
B = S.B
HERE = base.HERE
SEALED = base.SEALED                            # stage-v3-01 romfs (sealed): unchanged tables are linked from it
STAGE = 'paldea-w24-sv-npcs-jx-cast-01'   # lint maps this to stage-jx-cast-01
OUT = S.C3.X.W24 / 'stage-jx-cast-01'
JM = S.C3.X.W24 / 'sv-stages' / 'jm-ch-compass-qa-tf6-w6-01'
LABEL = 'jx-cast-01'
THREE = ('npc_pld_w6_nemona', 'npc_pld_w6_a01_tanpan', 'npc_pld_w6_a01_schgirl')
# offsets from Nemona's W24h spot (x, z). The arrival camera looks toward +z with -x on screen right (w6c-nemo-a09),
# so the arrival point is behind the row and the player stands in the gap between Nemona and the Youngster.
MOVED = {'npc_pld_w6_a01_tanpan': (-3.0, 0.0), 'npc_pld_w6_a01_schgirl': (2.2, 0.2),
         'npc_pld_w6_a01_tanpan1': (-30.0, -30.0)}
ARRIVAL_FROM_NEMONA = (-1.5, -2.6)
FACE = ('spawner_pld_w6_nemona_01', 'spawner_pld_w6_a01_tr_01', 'spawner_pld_w6_a01_tr_03')
YAW = math.pi                                   # spawner forward = (sin yaw, cos yaw): face -z, the arrival camera
T0, STEP = 9200, 240                            # camera orbit: RSTICK_RIGHT 90 frames = 45 degrees (W6C proof)
STOP = 11500
CAPTURES = [4220, 8900, 8945, 9000,             # front, static camera: three idle samples (SV idle motion)
            *(T0 + k * STEP + 160 for k in range(8)),       # 45 .. 360 degrees
            T0 + STEP + 200, T0 + 5 * STEP + 200,           # second sample at the two side views (90 / 270)
            11300, 11380]                       # walked forward: close-up
CAPTURES.sort()


def configure():
    S.STAGE, S.OUT = STAGE, OUT
    S.OVERLAY = S.OUT / 'overlay'
    S.ROMFS = S.OVERLAY / 'mods' / S.MOD / 'romfs'
    S.MOVED, S.MIN_GAP = dict(MOVED), 0.0


def jm_identity(files):
    """The cast keys and every one of their pack files must be exactly the JM stage's."""
    m = json.loads((JM / 'sv-manifest.json').read_bytes())
    keys = {'npc_pld_w6_nemona': S.NEMONA_KEY, **{n: S.CAST[n] for n in THREE[1:]}}
    assert m['w6_cast'] == keys, (m['w6_cast'], keys)
    rels = set()
    for key in keys.values():
        pm = S._pm(key)
        for pk in ([pm['base']] if pm.get('base') else []) + [key]:
            rels |= set(S._pm(pk)['files'])
    for rel in rels:
        assert sha256(files[rel]).hexdigest() == m['files'][rel]['sha256'], f'differs from JM: {rel}'
    return {'stage': JM.name, 'keys': keys, 'identical_pack_files': len(rels)}


def build():
    configure()
    if S.OUT.exists():
        raise FileExistsError(S.OUT)
    clone = B.spawner_clone

    def facing(donor, name, xyz, tag, rotation=None):
        return clone(donor, name, xyz, tag, rotation=[0.0, YAW, 0.0] if name in FACE else rotation)
    B.spawner_clone = facing
    try:
        files, manifest, sources = S.build()    # pack files verified against chars3h manifests
    finally:
        B.spawner_clone = clone
    jm = jm_identity(files)
    sealed = json.loads((SEALED.parents[2] / 'overlay-manifest.json').read_bytes())['files']
    written, linked = [], 0
    for rel, raw in files.items():
        dst = Path('\\\\?\\' + str((S.ROMFS / rel).resolve()))
        dst.parent.mkdir(parents=True, exist_ok=True)
        src = sources.get(rel)
        if src is None and sealed.get(rel, {}).get('sha256') == sha256(raw).hexdigest():
            src = SEALED / rel
        if src is not None:
            os.link(Path('\\\\?\\' + str(src.resolve())), dst)
            linked += 1
        else:
            with open(dst, 'xb') as f:
                f.write(raw)
            written.append(rel)
    os.link(SEALED.parent / 'mod.json', S.ROMFS.parent / 'mod.json')
    manifest.update(stage=STAGE, bisect='jx', hardlinked_pack_files=linked, written=written, jm=jm, face_yaw=YAW)
    base.write_json(S.OVERLAY / 'overlay-manifest.json', manifest)
    print(STAGE, len(files), 'files,', linked, 'linked,', len(written), 'written; JM identical:',
          jm['identical_pack_files'], '\n', {k: manifest['npc_positions'][k] for k in THREE})


def expected_trsot(m):
    """Only the three JM characters (the far second Youngster may stay unloaded)."""
    keys = [S.NEMONA_KEY, *(S.CAST[n] for n in THREE[1:])]
    want = sorted(rel for key in keys for rel in S._pm(key)['files'] if rel.endswith('.trsot'))
    assert len(want) == 3 and all(rel in m['files'] for rel in want)
    return want


F.expected_trsot = expected_trsot               # F.gate uses it


def write_specs():
    configure()
    m = F.manifest()
    assert m['stage'] == STAGE and m['jm']['identical_pack_files']
    length = F.mount_length(LABEL, m)
    assert length <= F.LIMIT - 10, length
    assert F.SPAWNER in m['files'] and not (F.QA / LABEL).exists()
    from W4_streamed_world import ground_point
    nx, ny, nz = m['npc_positions']['npc_pld_w6_nemona']
    start = list(ground_point(nx + ARRIVAL_FROM_NEMONA[0], nz + ARRIVAL_FROM_NEMONA[1], source_y=ny))
    import W6C_run as R
    keys = [R.BOOT, *(f'{T0 + k * STEP}:RSTICK_RIGHT:90' for k in range(8)), '11200:STICK_UP:16']
    assert len(CAPTURES) <= 18 and CAPTURES == sorted(set(CAPTURES)) and max(CAPTURES) < STOP - 1
    ctrl = json.loads((HERE / f'W24_{F.OLD}.json').read_bytes())
    ctrl.update(label=LABEL, stop_frame=STOP, capture_frames=CAPTURES, input=','.join(keys), trace_reads=True)
    ctrl['w24_ingredient'].update(w24=STAGE, travel_position=start)
    plan = HERE / f'JX_{LABEL}.json'
    base.write_json(plan, ctrl)
    spec = json.loads((HERE / f'W24_{F.OLD}-spec.json').read_bytes())
    spec.update(label='paldea-unified-za-' + LABEL, timeout_seconds='2400', purpose=(
        f'JX native check of JM cast {JM.name} (stage {STAGE}, same pack bytes): SV Nemona, Youngster race02 and '
        f'Student race01 stand beside the arrival, facing it. 8900-9000 front idle, {T0 + 160}-{T0 + 7 * STEP + 160} '
        f'camera orbit in 45-degree steps (3/4, side, back), 11300/11380 close-up. Stop {STOP}, {len(CAPTURES)} '
        f'captures, mount {length} characters. Exit 3 (VOID) unless the spawner transform and the 3 trsot are read. '
        f'Pass = all three show their SV model (hair, clothes, skin, eyes, no missing / pink / T-pose parts) and an '
        f'SV idle that changes between samples.'))
    spec['command'][2:] = [Path(__file__).resolve().as_posix(), plan.as_posix()]
    target = HERE / f'{plan.stem}-spec.json'
    base.write_json(target, spec)
    F.TEMP.mkdir(exist_ok=True)
    (F.TEMP / 'jx-ready.txt').write_text(target.as_posix() + '\n', encoding='utf-8')
    print(target.name, 'mount', length, 'start', [round(v, 3) for v in start])


def run(path):
    label = json.loads(path.read_bytes())['label']
    configure()
    m = F.manifest()
    length = F.mount_length(label, m)
    if length > F.LIMIT:
        raise SystemExit(f'JX: mount path {length} > {F.LIMIT} characters')
    import run_unified_za_qa as qa
    qa.LAYERS['w24_ingredient'] = 'W24_layer3'
    code = qa.main(path)
    return code or (0 if F.gate(label, m) else 3)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--stage']:
        build()
    elif a == ['--specs']:
        write_specs()
    elif a[:1] == ['--gate']:
        configure()
        raise SystemExit(0 if F.gate(a[1], F.manifest()) else 3)
    else:
        raise SystemExit(run(Path(a[0])))
