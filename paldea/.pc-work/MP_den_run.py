"""MP runner: hidden trace legs for the raid-den module (mh-33, ML_den.c) on the GI2 stock-Noibat-site raid plan shape.

STATIC AUTHORING ONLY (2026-12-01): written without running any game. Depends on the mh-33 host being built
(MH_label_order.md mh-33; ML_den_build.py) and on the data layer `ML/raid-den-trace-01` (see JT_raids.md "MP traces").
It reuses GI2_raid_run.run / MH_module_run.runner with these inputs:
  1. the host block is `{job: mh-33, env: {...}}` taken from the plan (GI2 KINDS pins mh-16/mh-17),
  2. module switch LARECOMP_RAID_DEN (1|observe) and the data input LARECOMP_RAID_DEN_RESPAWN_S are passed to the launch,
  3. an optional `mp_den.rdx_seed` writes `<clone>/save/save_0/main.rdx` (RDX1: u32 magic 0x31584452, u32 count, then
     count x (u64 FNV of JW_RAID_END_cvNNNN, u64 UTC seconds)) into a private copy of the supplied save before launch,
     so a den is "cleared" without playing a raid (the seeded clear time is launch-relative: now - age_s).
  4. MU_gi2_raid_run mounts raid-fidelity-02 and the boss 14 trace overlay over GI2's FG assets.
usage: MP_den_run.py <plan.json> check     static: plan shape, labels unused, host/layer/seed presence. No game, no lock.
       MP_den_run.py <plan.json>           lead slot: launches the hidden game under the shared lock
Unverified until the first lead run: native resolution of the trace templates and persistence through Save/Continue.
"""
import json
import re
import shutil
import struct
import sys
import time
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
QA = PRIVATE / 'unified-za-qa'
SUPPLIED = QA / '_supplied-saves'
LAYER_DIR = PRIVATE / 'chatgpt/ML/raid-den-trace-01'
SWITCH, RESPAWN = 'LARECOMP_RAID_DEN', 'LARECOMP_RAID_DEN_RESPAWN_S'
MODES = {'observe', '1'}
MARKERS = ('[cv-sidecar]', '[raid-den]')
HOST_SMOKE = 'mh-smk-cont-34'  # MH_smoke's Continue for mh-33
RDX_MAGIC = 0x31584452
FNV_OFFSET, FNV_PRIME = 0xcbf29ce484222325, 0x100000001b3


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fnv(text):                      # same 64-bit FNV-1a the host and W25T2_build.fnv use for flag names
    h = FNV_OFFSET
    for b in text.encode():
        h = ((h ^ b) * FNV_PRIME) & 0xffffffffffffffff
    return h


def load(path):
    plan = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    mp = plan.get('mp_den')
    require(isinstance(mp, dict), 'No mp_den block')
    env = plan['host']['env']
    require(plan['host']['job'] == 'mh-33', 'MP legs run on the mh-33 host')
    require(env.get('LARECOMP_CV_SIDECAR') == '1' and env.get(SWITCH) in MODES, 'host env needs CV_SIDECAR=1 and RAID_DEN')
    require(set(env) <= {'LARECOMP_CV_SIDECAR', SWITCH, RESPAWN}, 'unexpected host env key')
    if RESPAWN in env:
        require(env[RESPAWN].isdigit() and 1 <= int(env[RESPAWN]) <= 604800, 'RESPAWN_S must be 1..604800')
    require(re.fullmatch(r'gi2-raid-mp-[a-z0-9-]{1,12}', plan['label']), 'Bad MP label')
    stop, captures = plan['stop_frame'], plan['capture_frames']
    require(30 <= stop <= 15800, 'stop_frame must be in 30..15800')
    require(len(captures) <= 18 and captures == sorted(set(captures)) and
            all(type(f) is int and 0 < f < stop - 1 for f in captures), 'invalid capture frames')
    seed = mp.get('rdx_seed')
    if seed:
        require(env[SWITCH] == '1' and RESPAWN in env, 'a seeded clear needs apply mode and a fixed respawn')
        require(1 <= seed['boss'] <= 62 and 0 <= seed['age_s'] < int(env[RESPAWN]), 'rdx_seed boss/age out of range')
        require(plan.get('supplied_save_seed') == seed['clone'], 'rdx_seed clone must be the supplied_save_seed')
    return plan, mp, env


def write_rdx(plan, mp):
    seed = mp['rdx_seed']
    src, dst = SUPPLIED / 'lumiose-open-01', SUPPLIED / seed['clone']
    require(src.is_dir(), 'lumiose-open-01 supplied save is missing')
    if not dst.exists():
        shutil.copytree(src, dst)                                       # includes receipt.json: same main sha
    row = struct.pack('<II', RDX_MAGIC, 1) + struct.pack('<QQ', fnv('JW_RAID_END_cv%04d' % seed['boss']),
                                                         int(time.time()) - seed['age_s'])
    (dst / 'save/save_0/main.rdx').write_bytes(row)
    return dst


def check(path):
    plan, mp, env = load(path)
    label = plan['label']
    require(not (QA / label).exists() and not (PRIVATE / 'runs' / ('paldea-unified-za-' + label)).exists(),
            f'{label} already used')
    notes = []
    if 'qa_save_seed' in plan:
        notes.append('continues ' + plan['qa_save_seed'] + (' (present)' if (QA / plan['qa_save_seed']).is_dir() else ' (not run yet)'))
    if LAYER_DIR.is_dir():
        import MU_gi2_raid_run as trace

        trace.check(plan)
        notes.append('raid-fidelity-02 and raid-den-trace-01 verified')
    else:
        notes.append('layer MISSING (private/chatgpt/ML/raid-den-trace-01)')
    exe = PRIVATE / 'za-mh-33/lasrecomp.exe'
    notes.append('host ' + ('built' if exe.is_file() else 'za-mh-33 not built yet'))
    print(json.dumps({'label': label, 'switch': env[SWITCH], 'respawn_s': env.get(RESPAWN), 'seed': mp.get('rdx_seed'),
                      'notes': notes}))


def run(path):
    import GI2_raid_run as raid
    import MH_module_run as mh
    import MU_gi2_raid_run as trace
    plan, mp, env = load(path)
    start = int(time.time())
    if mp.get('rdx_seed'):
        write_rdx(plan, mp)
    switches = {k: v for k, v in env.items() if k != RESPAWN}
    data = {k: v for k, v in env.items() if k == RESPAWN}
    kind = {**raid.KINDS['a'], 'job': 'mh-33', 'smoke': HOST_SMOKE, 'env': switches, 'markers': MARKERS}
    mh.VALUES[SWITCH] = MODES
    mh.INSTALL_LINES['raid-den'] = r'\[raid-den\] installed'
    stripped = dict(plan)
    stripped.pop('mp_den')
    stripped['host'] = {'job': 'mh-33', 'env': switches}                # GI2 compares host to kind; data env goes via patch
    out = Path('D:/Games/Paldea/temp/mp') / (plan['label'] + '.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(stripped, indent=1), encoding='utf-8')
    original = mh.runner
    with patch.object(raid, 'kind_of', lambda boss: kind), patch.object(mh, 'runner', lambda e: original({**e, **data})):
        status = trace.run(out)
    log = QA / plan['label'] / 'game.log'
    (QA / plan['label']).mkdir(parents=True, exist_ok=True)
    (QA / plan['label'] / 'mp-den-run.json').write_text(
        json.dumps({'launch_utc_s': start, 'end_utc_s': int(time.time()), 'mp_den': mp, 'log': str(log)}, indent=1),
        encoding='utf-8')
    return status


if __name__ == '__main__':
    if sys.argv[2:] == ['check']:
        check(sys.argv[1])
    else:
        raise SystemExit(run(sys.argv[1]))
