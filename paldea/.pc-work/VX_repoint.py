"""VX R11: re-point a waiting spec to the candidate tier (no conversion, no replay).

  VX_repoint.py <spec.json> <layer> [<layer> ...]     -> D:/Games/Paldea/temp/vx/repoint/<label>-vx{.json,-spec.json}

New plan = the spec's plan with label '<label>-vx' (QA labels <= 32 chars), shared_build true, candidate_layers =
the given layers, and every run_unified_za_qa LAYERS ingredient removed (its content now comes from the candidate
group; a shared plan that keeps one would need that module's overlay()). New spec = same runner and env plus
VP_TEST_HOST=za-mh-69. Then BF_spec_lint --deep on it. Refuses names that are not ingested candidates.
"""
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = Path('D:/Games/Paldea/temp/vx/repoint')
QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
RUNS = Path('D:/Games/Paldea/pc-agent-20261114/private/runs')
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
HOST = 'za-mh-69'


def layer_keys():
    src = (HERE / 'run_unified_za_qa.py').read_text(encoding='utf-8')
    scope = {}
    exec(compile(src[src.index('LAYERS = {'):src.index('}', src.index('LAYERS = {')) + 1], 'LAYERS', 'exec'), scope)
    return set(scope['LAYERS'])


def repoint(spec_path, layers):
    import VX_candidates as C
    missing = [n for n in layers if n not in C.ingested()]
    assert not missing, f'not ingested candidates: {missing}'
    spec = json.loads(Path(spec_path).read_bytes())
    plan_path = Path(spec['command'][-1])
    plan = json.loads(plan_path.read_bytes())
    base = re.sub(r'^paldea-unified-za-', '', plan['label'])[:29]
    label = base + '-vx'
    assert re.fullmatch(r'[a-z0-9-]{1,32}', label) and not (QA / label).exists() and not (RUNS / label).exists(), \
        f'label used or invalid: {label}'
    dropped = sorted(k for k in plan if k in layer_keys())
    new = {k: v for k, v in plan.items() if k not in dropped}
    new.update(label=label, shared_build=True, candidate_layers=sorted(layers))
    OUT.mkdir(parents=True, exist_ok=True)
    pp = OUT / f'{label}.json'
    pp.write_text(json.dumps(new, indent=1), encoding='utf-8')
    s = dict(spec, label=label, command=spec['command'][:-1] + [pp.as_posix()],
             env=dict(spec.get('env', {}), VP_TEST_HOST=HOST),
             purpose=f'VX R11 re-point of {spec["label"]} to the candidate tier: shared build + candidates '
                     f'{sorted(layers)} on {HOST} (dropped layer ingredients {dropped}). ' + spec.get('purpose', '')[:300])
    sp = OUT / f'{label}-spec.json'
    sp.write_text(json.dumps(s, indent=1), encoding='utf-8')
    lint = subprocess.run([PY, '-B', str(HERE / 'BF_spec_lint.py'), str(sp), '--deep'], capture_output=True, text=True,
                          cwd=str(HERE))
    return sp, dropped, lint.returncode, (lint.stdout + lint.stderr).strip().splitlines()[-1:] or ['']


if __name__ == '__main__':
    sp, dropped, code, last = repoint(sys.argv[1], sys.argv[2:])
    print(sp.as_posix(), 'dropped', dropped, 'lint', code, last[0][:160])
