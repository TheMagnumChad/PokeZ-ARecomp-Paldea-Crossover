"""VP boot check: boot the VX shared build (+ the plan's overlay, when its layer module has overlay()) for ~3 minutes of
game and stop. Catches boot aborts (e.g. vh-nemona-02's W12P resource-open svcBreak at 146 s, 0 captures) without a
full run. Static here; the lead runs the spec.

usage:
  VP_boot_check.py <plan.json> --make [label]   boot plan + slot spec under D:/Games/Paldea/temp/vp-boot (prints spec)
  VP_boot_check.py <boot-plan.json> --run       (spec command) za-mh-17 host, shared build, then the verdict
  VP_boot_check.py --self-test                  derive from the VH 04d plan into a temp dir + lint the spec (no game)
Verdict (<QA>/<label>/vp-boot.json): passed = runner exit 0, every capture frame written, no abort line in game.log.
"""
from importlib import import_module
import json
import os
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = Path('D:/Games/Paldea/temp/vp-boot')
QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
STOP = 5400                                   # frames: ~3 min of game at 30 fps
CAPTURES = [1800, 3600, 5300]
ABORT = re.compile(r'svcbreak|\babort|fatal|unhandled exception|access violation', re.I)


def _layer_modules():
    src = (HERE / 'run_unified_za_qa.py').read_text(encoding='utf-8')
    scope = {}
    exec(compile(src[src.index('LAYERS = {'):src.index('}', src.index('LAYERS = {')) + 1], 'LAYERS', 'exec'), scope)
    import MH_module_run
    return {**scope['LAYERS'], **MH_module_run.EXTRA_LAYERS}


def derive(plan, label):
    layers = _layer_modules()
    boot = {'label': label, 'shared_build': True, 'stop_frame': STOP, 'capture_frames': CAPTURES,
            'input': ','.join(k for k in plan.get('input', '').split(',') if k and int(k.split(':', 1)[0]) < STOP - 60)}
    for k in ('supplied_save_seed', 'qa_save_seed'):
        if k in plan:
            boot[k] = plan[k]
    kept, dropped = [], []
    for key in sorted(k for k in plan if k.endswith('_ingredient')):   # runtime-registered layers (w6c) included
        if key in layers and hasattr(import_module(layers[key]), 'overlay'):
            boot[key] = plan[key]
            kept.append(key)
        else:
            dropped.append(key)                 # no overlay() yet: boot the shared build without this layer
    return boot, {'kept_layers': kept, 'dropped_layers': dropped}


def make(plan_path, label=None, out=OUT):
    plan = json.loads(Path(plan_path).read_bytes())
    label = label or (plan['label'][:27] + '-boot')
    assert re.fullmatch(r'[a-z0-9-]{1,32}', label) and not (QA / label).exists(), f'label used or invalid: {label}'
    boot, info = derive(plan, label)
    out.mkdir(parents=True, exist_ok=True)
    bp = out / f'{label}.json'
    bp.write_text(json.dumps(boot, indent=1), encoding='utf-8')
    spec = {'label': label,
            'purpose': f'VP boot check of the VX shared build for {plan["label"]}: ~3 min of game (stop {STOP}), '
                       f'captures {CAPTURES}, overlay layers {info["kept_layers"] or "none"} '
                       f'(no overlay() yet: {info["dropped_layers"] or "none"}). Pass = exit 0, all captures, no abort.',
            'cwd': str(HERE).replace('\\', '/'), 'timeout_seconds': 900,
            'command': [PY, '-B', str(HERE / 'VP_boot_check.py').replace('\\', '/'), bp.as_posix(), '--run'],
            'env': {'PYTHONIOENCODING': 'utf-8', 'SR_FAST_STAGE': '1', 'LARECOMP_QA_WALL_S': '480'}}
    sp = out / f'{label}-spec.json'
    sp.write_text(json.dumps(spec, indent=1), encoding='utf-8')
    return sp, info


def make_from_spec(spec_path, out=OUT):
    """Boot check of an existing (shared-build) spec through ITS command and env: plan copy with label '<label>-boot',
    boot_check true, stop STOP, captures CAPTURES, boot inputs only, no function profile. The spec's runner script
    (e.g. VH_nemona.run_slot) installs its overlay and returns verdict() instead of its full readout."""
    spec = json.loads(Path(spec_path).read_bytes())
    plan_path = Path(spec['command'][-1])
    plan = json.loads(plan_path.read_bytes())
    label = plan['label'] + '-boot'
    assert plan.get('shared_build') is True, 'boot checks are for shared-build plans'
    assert re.fullmatch(r'[a-z0-9-]{1,32}', label) and not (QA / label).exists(), f'label used or invalid: {label}'
    boot = dict(plan, label=label, boot_check=True, stop_frame=STOP, capture_frames=CAPTURES, function_profile_var=[],
                input=','.join(k for k in plan.get('input', '').split(',') if k and int(k.split(':', 1)[0]) < STOP - 60))
    out.mkdir(parents=True, exist_ok=True)
    bp = plan_path.with_name(f'{label}.json')
    bp.write_text(json.dumps(boot, indent=1), encoding='utf-8')
    b = dict(spec, label=label, timeout_seconds=900, command=spec['command'][:-1] + [bp.as_posix()],
             env=dict(spec['env'], LARECOMP_QA_WALL_S='480'),
             purpose=f'VP boot check of {plan["label"]} (VX shared build + its overlay): ~3 min of game (stop {STOP}), '
                     f'captures {CAPTURES}; pass = runner exit 0, all captures, no abort line. No battle readout.')
    sp = plan_path.with_name(f'{label}-spec.json')
    sp.write_text(json.dumps(b, indent=1), encoding='utf-8')
    return sp


def verdict(label, code, t0):
    out = QA / label
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace') if (out / 'game.log').is_file() else ''
    frames = [f for f in CAPTURES if (out / f'data/build/frames/frame_{f:05}.png').is_file()]
    aborts = [l.strip()[:200] for l in log.splitlines() if ABORT.search(l)][:8]
    v = {'label': label, 'passed': code == 0 and frames == CAPTURES and not aborts, 'runner_exit': code,
         'frames_found': frames, 'abort_lines': aborts, 'seconds': round(time.time() - t0, 1)}
    (out / 'vp-boot.json').write_text(json.dumps(v, indent=1), encoding='utf-8')
    return v


def run(boot_path):
    import JN_house_run
    t0 = time.time()
    boot = json.loads(Path(boot_path).read_bytes())
    M = JN_house_run.mh17()
    if M.run.host_pin() is None:
        raise SystemExit('za-mh-17 is not built')
    scope = M.run.runner({})
    try:
        code = scope['main'](str(boot_path))
    except Exception as e:                      # a failed boot is a verdict, not a crash of the checker
        print(f'[VP boot] runner raised {e!r}', flush=True)
        code = repr(e)[:200]
    v = verdict(boot['label'], code or 0, t0)
    print(json.dumps(v), flush=True)
    return 0 if v['passed'] else 1


def self_test():
    import tempfile
    from BF_spec_lint import lint_spec
    with tempfile.TemporaryDirectory(dir='D:/Games/Paldea/temp') as tmp:
        sp, info = make('D:/Games/Paldea/temp/vh/vh-nemona-04d.json', 'vp-boot-selftest', Path(tmp))
        boot = json.loads((Path(tmp) / 'vp-boot-selftest.json').read_text(encoding='utf-8'))
        assert boot['shared_build'] is True and boot['stop_frame'] == STOP and boot['capture_frames'] == CAPTURES
        assert all(int(k.split(':')[0]) < STOP for k in boot['input'].split(',') if k)
        assert 'w6c_ingredient' in info['dropped_layers'], info      # VH chain has no overlay() yet
        problems, warnings = lint_spec(sp)
        return {'ok': not problems, 'lint_problems': problems[:3], 'lint_warnings': len(warnings), **info,
                'inputs': len(boot['input'].split(','))}


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--self-test']:
        print(json.dumps(self_test()))
    elif len(a) == 2 and a[0] == '--make-from-spec':
        print(make_from_spec(a[1]).as_posix())
    elif len(a) >= 2 and a[1] == '--make':
        sp, info = make(a[0], a[2] if len(a) > 2 else None)
        print(sp.as_posix(), json.dumps(info))
    elif len(a) == 2 and a[1] == '--run':
        raise SystemExit(run(a[0]))
    else:
        raise SystemExit(__doc__)
