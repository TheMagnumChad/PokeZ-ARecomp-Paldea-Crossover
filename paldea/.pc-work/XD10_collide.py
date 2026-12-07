"""XD10 item 3: titan-scale-03c = titan-scale-03 with each Titan form's model_param collision RADII scaled by its
draw scale over the species' normal scale (cfg titan max / mean(base min,max)), so a 12 m Klawf pushes the player
back at its shell instead of at 0.92 m. Unmounted; queue only if t01 shows the player inside the shell.
Scaled: stageCollision / interactionCollision / npcCollision .radius; .height too where shapeType is set (Dondozo's
horizontal capsules, height = body length 6.85); minAltThreshold.swimming (depth of the root when swimming) so a 5x
Dondozo floats half-submerged. floating (Bombirdier hover 1.28) is NOT scaled. Plain 0.1 heights untouched.
Every other file is a byte copy of titan-scale-03; its input check (XD8_titan_scale3 check) still applies.
Usage: XD10_collide.py [--src DIR] [--out DIR]"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import W12_env  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SRC = PRIV / 'xd/titan-scale-03'
OUT = PRIV / 'xd/titan-scale-03c'
ZA_ROOT = str(PRIV / 'w12/za-root')
FIELDS = ('stageCollision', 'interactionCollision', 'npcCollision')


class Root:
    def __init__(self, root):
        self.root = root

    def path_for(self, rel):
        return str(self.root / rel)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', type=Path, default=SRC)
    ap.add_argument('--out', type=Path, default=OUT)
    a = ap.parse_args()
    if a.out.exists():
        raise SystemExit(f'{a.out} exists; pick a new --out')
    _, pm = W12_env.toolkit()
    man = json.loads((a.src / 'manifest.json').read_text(encoding='utf-8'))
    factor = {(t['dev'], t['form']): t['cfg']['titan'][1] / (sum(t['cfg']['base']) / 2) for t in man['titans'].values()}
    doc, schema = pm.load(ZA_ROOT, Root(a.src / 'romfs'), pm.MODEL_PARAM)
    done = {}
    for g in doc['values']:
        for r in g['root']:
            f = factor.get((r.get('devId'), r.get('formId')))
            if f is None:
                continue
            before = json.loads(json.dumps({k: r[k] for k in FIELDS + ('minAltThreshold',) if k in r}))
            for k in FIELDS:
                r[k]['radius'] = round(r[k]['radius'] * f, 4)
                if 'shapeType' in r[k]:
                    r[k]['height'] = round(r[k]['height'] * f, 4)
            if 'swimming' in r.get('minAltThreshold', {}):
                r['minAltThreshold']['swimming'] = round(r['minAltThreshold']['swimming'] * f, 4)
            done[f"{r['devId']}/{r['formId']}"] = {
                'factor': round(f, 3), 'before': before,
                'after': json.loads(json.dumps({k: r[k] for k in FIELDS + ('minAltThreshold',) if k in r}))}
    if len(done) != len(factor):
        raise SystemExit(f'Titan model_param rows found {sorted(done)} of {sorted(factor)}')
    shutil.copytree(a.src, a.out)
    pm.save(Root(a.out / 'romfs'), pm.MODEL_PARAM, doc, schema)
    back, _ = pm.load(ZA_ROOT, Root(a.out / 'romfs'), pm.MODEL_PARAM)
    import struct
    f32 = lambda v: struct.unpack('<f', struct.pack('<f', v))[0]  # noqa: E731
    rows = {f"{r['devId']}/{r.get('formId')}": r for g in back['values'] for r in g['root']}
    if len(back['values']) != len(doc['values']) or any(
            abs(rows[k][f][a] - f32(v['after'][f][a])) > 1e-6
            for k, v in done.items() for f in FIELDS + ('minAltThreshold',) if f in v['after']
            for a in v['after'][f] if isinstance(v['after'][f][a], float)):
        raise SystemExit('model_param readback differs')
    body = (a.out / 'romfs' / pm.MODEL_PARAM).read_bytes()
    man.update(variant='collision-radius', base_layer=str(a.src), collision=done)
    man['files'][pm.MODEL_PARAM] = hashlib.sha256(body).hexdigest()
    (a.out / 'manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    for k, v in done.items():
        print(k, v['factor'], v['after'])


if __name__ == '__main__':
    main()
