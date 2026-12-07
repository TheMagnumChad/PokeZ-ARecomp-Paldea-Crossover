"""VY: all-tiles W4V grass with W4V_GRASS_CELLS=16 into a NEW layer (vy63-grass16-all). W4V is not edited; its existing
layer dir is never written. Slot job, resumable: every tile is one child process (python VY_grass16_all.py --tile T OUT)
and leaves OUT/parts/<tile>.json when done; a batch skips tiles that already have it. Built on the STORE l-scenes
(old 8x8 cell groups dropped, 16x16 groups appended); for stacks that mount vy5 res/split-res on the court, keep vy59
(court tiles built on vy5 res) after this layer.
Usage: VY_grass16_all.py --batch K N OUT   (tiles split into N batches; run K = 1..N)
       VY_grass16_all.py --tile TILE OUT    (child)
       VY_grass16_all.py --finish OUT       (manifest vy63-grass16-all.json from the parts; run after the last batch)
"""
import os
os.environ['W4V_GRASS_CELLS'] = '16'
import hashlib, json, subprocess, sys, time
from pathlib import Path

PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
HERE = Path(__file__).resolve().parent
S = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')


def tiles():
    return sorted(p.name for p in (S / 'world/scene/parts/field/w4v_grass/p1_wrld').iterdir())


def one(tile, out):
    import W4V_grass as V
    import W4V_layers as L
    import W4_scene_write as W
    import VY_stream_variants as SV
    from VY_layer_drop import drop
    assert V.CELLS == 16
    models = json.loads((L.layer_dir('p1_wrld', 'grass') / 'models.json').read_text())
    files, plan = V.tile_build('p1_wrld', tile, {m: v['model'] for m, v in models.items()})
    b = tile.replace('_', '')
    lrel = SV.L.format(b=b, s='_0')
    if files and (S / lrel).exists():
        scene = W.parse(drop((S / lrel).read_bytes(), 'q'))
        scene['objects'] += [L.obj_from_json(g) for g in plan['groups']]
        scene['deps'] = list(scene['deps']) + plan['literals']
        body = W.write(scene); assert W.parse(body) == scene
        files.update({SV.L.format(b=b, s=x): body for x in ('', '_0')})
    rows = {}
    for rel, body in files.items():
        d = out / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True)
        tmp = d.with_name(d.name + '.tmp'); tmp.write_bytes(body); tmp.replace(d)
        rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    (out / 'parts').mkdir(parents=True, exist_ok=True)
    (out / 'parts' / f'{tile}.json').write_text(json.dumps({'stats': plan['stats'], 'files': rows}))


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == '--tile':
        one(sys.argv[2], Path(sys.argv[3])); sys.exit()
    if mode == '--finish':
        out = Path(sys.argv[2]); files = {}
        for p in sorted((out / 'parts').glob('*.json')):
            files.update(json.loads(p.read_text())['files'])
        missing = [t for t in tiles() if not (out / 'parts' / f'{t}.json').exists()]
        (out / f'{out.name}.json').write_text(json.dumps({'src': 'VY_grass16_all.py', 'cells': 16, 'missing_tiles': missing,
                                                         'files': files}, indent=1))
        print(len(files), 'files; missing', missing); sys.exit(1 if missing else 0)
    k, n, out = int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
    todo = [t for i, t in enumerate(tiles()) if i % n == k - 1 and not (out / 'parts' / f'{t}.json').exists()]
    print('batch', k, 'of', n, ':', len(todo), 'tiles to do', flush=True)
    for t in todo:
        t0 = time.time()
        r = subprocess.run([PY, '-B', str(HERE / 'VY_grass16_all.py'), '--tile', t, str(out)], cwd=HERE)
        print(t, 'ok' if r.returncode == 0 else f'FAILED {r.returncode}', round(time.time() - t0), 's', flush=True)
