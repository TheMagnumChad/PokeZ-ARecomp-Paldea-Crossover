"""VY: edit queued specs' layer stacks IN PLACE: drop:<dir> removes a layer, swap:<old>=<new> replaces one at the same
position. One backup per spec per tag: <spec>.pre-<tag>. Atomic (tmp + os.replace). Refuses the first three lines of
lead-q2.txt. Usage: VY_spec_edit.py TAG "op op ..." LABEL...     (dirs under private/, manifest <dir>/<dir>.json)"""
import json, os, shutil, sys
from pathlib import Path

VH = Path('D:/Games/Paldea/temp/vh'); PR = 'D:/Games/Paldea/pc-agent-20261114/private'
tag, ops = sys.argv[1], sys.argv[2].split()
front = {Path(x.strip()).name for x in Path('D:/Games/Paldea/temp/lead-q2.txt').read_text().splitlines()[:3]}
for label in sys.argv[3:]:
    p = VH / f'vhn-{label}-spec.json'
    if p.name in front:
        print(label, 'REFUSED (first three queue lines)'); continue
    s = json.loads(p.read_text()); ex = s['env']['VH_EXTRA'].split(';'); done = []
    for op in ops:
        kind, _, arg = op.partition(':')
        if kind == 'drop':
            n = len(ex); ex = [e for e in ex if f'/{arg}/' not in e.replace(chr(92), '/')]
            if len(ex) < n: done.append(op)
        else:
            old, new = arg.split('=')
            assert Path(f'{PR}/{new}/{new}.json').exists(), new
            for i, e in enumerate(ex):
                if f'/{old}/{old}.json' in e.replace(chr(92), '/'):
                    ex[i] = f'{PR}/{new}/{new}.json'; done.append(op)
    if not done:
        print(label, 'unchanged'); continue
    bak = p.with_name(p.name + '.pre-' + tag)
    if not bak.exists():
        shutil.copy2(p, bak)
    s['env']['VH_EXTRA'] = ';'.join(ex)
    tmp = p.with_name(p.name + '.tmp'); tmp.write_text(json.dumps(s, indent=1)); os.replace(tmp, p)
    print(label, ' '.join(done))
