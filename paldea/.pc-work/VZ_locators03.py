"""VZ round 8: w12-locators-03 = w12-locators-02 + locators for XK's added form rows (private/w12-xk-forms-01), and
the subset overlay XK's battle spec mounts (private/w12-xk-locators-01/w12-xk-locators-01.json, VH_EXTRA format).

Per requested file (D:/Games/Paldea/temp/xk-locator-requests.json): SV's own locator of that stem via VZ_locators.build
(bones from XK's model folder). A cosmetic form without its own SV locator reuses the node set of the locator its
species' base form already has in the layer (same mesh), parents checked against the form's skeleton.
--check: VZ_locators02's key check with XK's catalogue first; every audit key except 829-0 must resolve.
Usage (Tera Python): VZ_locators03.py build | check
"""
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/w12-locators-03')
os.environ['VZ_OUT'] = str(OUT)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import VZ_locators as V  # noqa: E402
import VZ_locators02 as L2  # noqa: E402

XK = L2.PRIV / 'w12-xk-forms-01/romfs'
REQUESTS = Path('D:/Games/Paldea/temp/xk-locator-requests.json')
SUBSET = L2.PRIV / 'w12-xk-locators-01'
ALLOWED_MODEL_GAP = {(829, 0)}        # Gossifleur: no model in any build (XK: unresolved)


def manifest():
    return json.loads((OUT / f'{OUT.name}.json').read_text())


def build():
    if not OUT.exists():
        shutil.copytree(L2.OUT, OUT)
        (OUT / 'w12-locators-02.json').rename(OUT / 'w12-locators-03.json')
    want = json.loads(REQUESTS.read_text())
    V.OUT, V.W12 = OUT, XK
    V.build(sorted({p.split('/')[3] for p in want if p not in manifest()['files']}))
    m = manifest()
    for rel in [p for p in want if p not in m['files']]:          # cosmetic form: base form's node set
        stem, num = rel.split('/')[3], re.search(r'_(\d{5})_eff', rel).group(1)
        base = next(k for k in sorted(m['files']) if k.split('/')[2] == stem[:6] and k.endswith(f'_{num}_eff.trskl')
                    and k.split('/')[3] != stem)
        doc = V.decode((OUT / 'romfs' / base).read_bytes())
        have = V.bones(stem)
        for n in doc['TransformNodes']:
            if n['ParentNodeName'] and n['ParentNodeName'] not in have:
                n['ParentNodeName'] = 'origin'
        data = V.encode(doc)
        (OUT / 'romfs' / rel).parent.mkdir(parents=True, exist_ok=True)
        (OUT / 'romfs' / rel).write_bytes(data)
        m['files'][rel] = {'src': base, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
                           'how': 'VZ_locators03.py: cosmetic form, base form node set'}
        m['no_sv_locator'] = [x for x in m.get('no_sv_locator', []) if x != rel]
        print(stem, num, 'from base', base.split('/')[3])
    (OUT / f'{OUT.name}.json').write_text(json.dumps(m, indent=1))
    # XK's spec overlay: just the requested files, VH_EXTRA manifest format
    if SUBSET.exists():
        shutil.rmtree(SUBSET)
    files = {}
    for rel in want:
        (SUBSET / 'romfs' / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(OUT / 'romfs' / rel, SUBSET / 'romfs' / rel)
        files[rel] = {k: m['files'][rel][k] for k in ('sha256', 'bytes', 'how')}
    (SUBSET / 'w12-xk-locators-01.json').write_text(json.dumps({'src': str(OUT), 'files': files}, indent=1))
    print('subset', len(files))


def check():
    L2.OUT = OUT
    rows = L2.rows

    def with_xk(root):                    # XK's added form rows fill keys the WR catalogue lacks; WR rows win
        out = rows(root)
        if root == L2.WR:
            for k, v in rows(XK).items():
                out.setdefault(k, v)
            for r in json.loads((XK.parent / 'form-remaps.json').read_text()):   # XK maps e.g. 658-1 -> 658-0
                if tuple(r['target']) in out:
                    out.setdefault(tuple(r['source']), out[tuple(r['target'])])
        return out
    L2.rows = with_xk
    gap = L2.check()
    assert set(gap) <= ALLOWED_MODEL_GAP, f'unexpected model gap {gap}'
    for rel, row in json.loads((SUBSET / 'w12-xk-locators-01.json').read_text())['files'].items():
        raw = (SUBSET / 'romfs' / rel).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == row['sha256'] and len(raw) == row['bytes'], rel
    print('XK subset OK')


if __name__ == '__main__':
    build() if sys.argv[1] == 'build' else check()
