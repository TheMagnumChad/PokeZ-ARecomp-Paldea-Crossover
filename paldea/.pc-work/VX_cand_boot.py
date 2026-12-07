"""VX R7: boot-and-look check of the CANDIDATE build (proven + ingested candidates) through VP_boot_check.run.

usage:  VX_cand_boot.py <boot-plan.json>        (the spec command; the lead runs it in the slot)
        VX_cand_boot.py --make <label> [layers] (writes plan + spec under D:/Games/Paldea/temp/vx; default: all ingested)

Refuses to start unless the VP candidate_layers patch (VX5_VP_shared.patch) is applied: without it the runner would
ignore candidate_layers and the check would pass on the PROVEN build alone (a false positive). After the run it checks
the run's own pin (<QA>/<label>/vp-shared.json) really mounted exactly these candidates as one group, and writes
<QA>/<label>/vx-cand-boot.json = VP verdict AND that check.
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = Path('D:/Games/Paldea/temp/vx')
QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
# the passing vh-nemona-06s-boot inputs (Lumiose seed: continue, then the RF chain's QA hop to Cabo Poco)
INPUT = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10'
# R8 daylight: lumiose-open-01's clock is 03:03, Z-A's dawn reload runs f5700-8800 (VH_nemona.py: "the dawn ate the
# talk"; VH talks at 9300, vhn-23b captures from 8900). So every capture is after 9200; then the camera is tilted
# (right stick up, then down: which way pitches toward the ground is not verified) for the ground-level views.
DAY_STOP = 10800
DAY_CAPTURES = [9250, 9800, 10350, 10700]
DAY_INPUT = INPUT + ',10200:RSTICK_UP:40,10500:RSTICK_DOWN:80'


def wired():
    return ("candidate_layers" in (HERE / 'VP_shared.py').read_text(encoding='utf-8')
            and "control.get('candidate_layers')" in (HERE / 'run_unified_za_qa.py').read_text(encoding='utf-8'))


def make(label, names=None):
    import VP_boot_check as B
    import VX_candidates as C
    assert re.fullmatch(r'[a-z0-9-]{1,32}', label) and not (QA / label).exists(), f'label used or invalid: {label}'
    names = sorted(names or C.ingested())
    cur = json.loads((C.VX.ROOT / 'current.json').read_text(encoding='utf-8'))
    C.mod_limit([*cur['mods'], C.CAND_MOD, 'test-overlay'], f'{label} (proven + candidates + overlay)')
    group = C.group(names)   # built now (static), so the run only junctions it
    plan = {'label': label, 'shared_build': True, 'candidate_layers': names, 'stop_frame': DAY_STOP,
            'capture_frames': DAY_CAPTURES, 'input': DAY_INPUT, 'supplied_save_seed': 'lumiose-open-01',
            'trace_reads': True}
    pp = OUT / f'{label}.json'
    pp.write_text(json.dumps(plan, indent=1), encoding='utf-8')
    spec = {'label': label,
            'purpose': f'VX candidate build boot-and-look: proven shared build + {len(names)} candidates ({group.name}) on '
                       f'lumiose-open-01, RF QA hop to Cabo Poco, after the dawn reload: stop {DAY_STOP}, captures {DAY_CAPTURES} '
                       '(10350/10700 = camera tilted up/down for the ground). '
                       'Pass = VP boot verdict (exit 0, all captures, no abort) AND the run pinned exactly these candidates.',
            'cwd': str(HERE).replace('\\', '/'), 'timeout_seconds': 480,
            'command': [PY, '-B', str(HERE / 'VX_cand_boot.py').replace('\\', '/'), pp.as_posix()],
            'env': {'PYTHONIOENCODING': 'utf-8', 'SR_FAST_STAGE': '1', 'LARECOMP_QA_WALL_S': '440'}}
    sp = OUT / f'{label}-spec.json'
    sp.write_text(json.dumps(spec, indent=1), encoding='utf-8')
    return sp


def run(plan_path):
    import VP_boot_check as B
    import VX_candidates as C
    if not wired():
        raise SystemExit('VX_cand_boot: VP candidate_layers patch not applied (VX5_VP_shared.patch); refusing: the run '
                         'would boot the proven build only and pass falsely')
    plan = json.loads(Path(plan_path).read_bytes())
    want = C.group(plan['candidate_layers']).as_posix()
    B.CAPTURES = plan['capture_frames']   # VP_boot_check.verdict checks ITS module frames; use this plan's
    B.run(plan_path)
    out = QA / plan['label']
    # R8: run VP's served check + detach NOW, not from atexit (at interpreter shutdown its thread pool cannot start:
    # "cannot schedule new futures after interpreter shutdown"); VP_shared.cleanup is a no-op once data/mods is gone,
    # so the atexit call that attach() registered then does nothing.
    import VP_shared
    VP_shared.cleanup(out / 'data', out)
    rec = json.loads((out / 'vp-shared.json').read_text(encoding='utf-8'))
    cand = rec.get('candidates') or {}                  # R8: VP records the group here, NOT in pin['mods']
    served = (rec.get('served_check') or {}).get('problems', ['served check missing'])
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace') if (out / 'game.log').is_file() else ''
    mounted = (sorted(cand.get('layers', [])) == sorted(plan['candidate_layers'])
               and Path(cand.get('entry', '-')).as_posix().lower() == want.lower()
               and f'[fs] mod: {C.CAND_MOD} (' in log)
    boot = json.loads((out / 'vp-boot.json').read_text(encoding='utf-8'))
    v = dict(boot, candidates_mounted=mounted, served_check=served, group=want,
             passed=boot['passed'] and mounted and not served)
    (QA / plan['label'] / 'vx-cand-boot.json').write_text(json.dumps(v, indent=1), encoding='utf-8')
    print(json.dumps(v), flush=True)
    return 0 if v['passed'] else 1


if __name__ == '__main__':
    if sys.argv[1:2] == ['--make']:
        print(make(sys.argv[2], sys.argv[3:] or None))
    else:
        raise SystemExit(run(sys.argv[1]))
