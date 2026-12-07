"""W4T: read-only census of Z-A's field model materials (shader families, layer counts, UV projection options).

Derives each field model's .trmtr path from the pack-name list (private/claude2/W4V-packnames-za.txt), reads
them through the shared resolver and the pure-Python trmtr reader (no flatc), and writes
private/claude2/w4t/W4T-za-shaders.json: per shader -> rows, models, shader option values, float/vec params.
No game, no lock, no compiler.
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PACKS = Path(r'D:\Games\Paldea\pc-agent-20261114\private\claude2\W4V-packnames-za.txt')
OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\claude2\w4t')


def model_paths():
    out = []
    for line in PACKS.read_text().split():
        m = re.fullmatch(r'arc/fieldmodel(.+)\.trmdl\.trpak', line)
        if not m:
            continue
        s = m.group(1)
        for n in range(len(s) // 2, 1, -1):
            x = s[-n:]
            if s[:-n].endswith(x):
                pre = s[:-2 * n]
                g = re.fullmatch(r'(t\d|env)(.*)', pre)
                if g:
                    out.append((f'field/model/{g.group(1)}/{g.group(2)}/{x}' if g.group(2) else f'field/model/{g.group(1)}/{x}', x))
                break
    return out


def main():
    import W4T_mtr
    from W4_streaming_tree import resolve, ZA
    from probe_world_resources import _Budget
    models = model_paths()
    want = {f'{d}/{x}.trmtr': d for d, x in models}
    got = {}
    keys = list(want)
    for i in range(0, len(keys), 64):
        got.update(resolve(ZA, keys[i:i + 64], _Budget(), limit=256 << 20))
    fam = defaultdict(lambda: {'rows': 0, 'models': set(), 'options': defaultdict(set), 'floats': set(),
                               'vec4': set(), 'textures': set(), 'examples': []})
    found = 0
    for path, body in got.items():
        if body is None:
            continue
        found += 1
        for row in W4T_mtr.read(bytes(body))['Materials']:
            sh = row['Shader'][0]['Name'] if row['Shader'] else '?'
            f = fam[sh]
            f['rows'] += 1
            f['models'].add(path.rsplit('/', 1)[0])
            for s in row['Shader']:
                for v in s['Values']:
                    f['options'][v['Name']].add(v['Value'])
            f['floats'] |= {p['Name'] for p in row['FloatParams']}
            f['vec4'] |= {p['Name'] for p in row['Vec4fParams']}
            f['textures'] |= {t['Name'] for t in row['Textures']}
            if len(f['examples']) < 6:
                f['examples'].append({'model': path, 'row': row['Name'], **W4T_mtr.flat(row)})
    report = {'models_tried': len(want), 'materials_found': found,
              'shaders': {k: {'rows': v['rows'], 'models': sorted(v['models'])[:40], 'model_count': len(v['models']),
                              'options': {o: sorted(s) for o, s in v['options'].items()},
                              'floats': sorted(v['floats']), 'vec4': sorted(v['vec4']), 'textures': sorted(v['textures']),
                              'examples': v['examples']}
                          for k, v in sorted(fam.items(), key=lambda kv: -kv[1]['rows'])}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'W4T-za-shaders.json').write_text(json.dumps(report, indent=1))
    print(json.dumps({'models_tried': len(want), 'found': found,
                      'shaders': {k: [v['rows'], v['model_count']] for k, v in report['shaders'].items()}}, indent=1))


if __name__ == '__main__':
    main()
