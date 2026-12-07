"""Lead: clone a frozen VH Nemona spec (+ its plan json) under a new label with VH_EXTRA/env edits.
Usage (python): clone(src, dst, purpose, drop=[substr...], add=[extra...], env={k: v or None})"""
import json
from pathlib import Path
VH = Path('D:/Games/Paldea/temp/vh')
P = 'D:/Games/Paldea/pc-agent-20261114/private/'


def clone(src, dst, purpose, drop=(), add=(), env=None):
    s = json.loads((VH / f'vhn-{src}-spec.json').read_text())
    plan_path = Path(s['command'][-1])
    plan = json.loads(plan_path.read_text())
    assert plan['label'] == f'vhn-{src}', plan['label']
    plan['label'] = s['label'] = f'vhn-{dst}'
    if 'purpose' in plan: plan['purpose'] = purpose
    s['purpose'] = purpose
    new_plan = plan_path.with_name(f'vhn-{dst}.json')
    new_plan.write_text(json.dumps(plan))
    s['command'][-1] = new_plan.as_posix()
    ex = [x for x in s['env']['VH_EXTRA'].split(';') if not any(d in x for d in drop)]
    ex += [P + a for a in add]
    s['env']['VH_EXTRA'] = ';'.join(ex)
    for k, v in (env or {}).items():
        if v is None: s['env'].pop(k, None)
        else: s['env'][k] = v
    out = VH / f'vhn-{dst}-spec.json'
    out.write_text(json.dumps(s, indent=1))
    return out.as_posix()


if __name__ == '__main__':
    out = []
    V3 = ['vy22-v3hair', 'xn-face-02', 'xn-face-03']
    for n in ('72a', '72a2', '72a3'):
        out.append(clone('67w', n, 'Lead 72a: overlap-off decision. 67w minus v3 hair and XN overlays = rel-03 pack, stock rigid springs, GPU overlap off, Sprigatito slot 3. 3 repeats; all clean => overlap-off real.', drop=V3))
    for n in ('72b', '72b2'):
        out.append(clone('67u', n, 'Lead 72b: 67u (pg-02, springs off, eye fix, face-03) + GPU overlap off. Candidate stable teaser config.', env={'LARECOMP_GPU_OVERLAP': '0'}))
    out.append(clone('67v', '72c', 'Lead 72c: 67v (67u + xn-vis-01 lashes/brows) + GPU overlap off. 67v itself was BLOCKED from f11200.', env={'LARECOMP_GPU_OVERLAP': '0'}))
    out.append(clone('67u', '72g', 'Lead 72g: terrain. 67u + vy17-opaque cliffs + vy14 rebuilt ground (islands), streamed tiles, overlap off.', add=['vy17-opaque/vy17-opaque.json', 'vy14-overlay/vq-vy14-variants.json|ground'], env={'LARECOMP_GPU_OVERLAP': '0'}))
    out.append(clone('36e', '72h', 'Lead 72h: terrain. 36e (inland res4 + opaque cliffs + vy14 ground + lift) + eye fix/face-03 instead of face-01, overlap off.', drop=['xn-face-01'], add=['xn-face-03/xn-face-03.json', 'xn-eyes-pg02/xn-eyes-pg02.json'], env={'LARECOMP_GPU_OVERLAP': '0'}))
    print('\n'.join(out))
