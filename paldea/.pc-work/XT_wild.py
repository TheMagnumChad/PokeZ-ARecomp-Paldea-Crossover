"""XT round 4 (W11/W5): xt-wild-01, the merged Violet+Compass p1_wrlv wild-spawn overlay re-bound to the shared build.

Why: VH runs mount no wild spawns. The region-wide merged overlay private/w5/wrlv-01-violet-compass (LL runner: native
spawner scenes for every p1_wrlv tile incl. t0401/t0501, wild_zone / field_wild_zone / pokemon_spawner_data /
spawner_transform / encount_data tables) patches the world root it was built against (sha 083eac05..). The shared
build's root (violet-station-assets, 085d1046.., 147 objects) is different, so its two root files are re-patched here
with the same edit (W9X_titan.patch_root: one sub-scene link to p1_wrlv_zone). Every other file is hard-linked
unchanged (sha checked against the overlay manifest). Data only; host switch LARECOMP_W5R_ZONE_LOTTERY=1 (w5r-lottery)
as in GL/LL (not yet in the VH allowlist).
Usage: XT_wild.py build | --check
"""
import json
import os
import sys
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W9X_titan as W9X  # noqa: E402

MERGED = Path('D:/Games/Paldea/pc-agent-20261114/private/w5/wrlv-01-violet-compass')
ROOTS = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')
OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/xt-wild-01')


def plan():
    m = json.loads((MERGED / 'overlay-manifest.json').read_bytes())
    files = {}
    for row in m['files']:
        files[row['logical_path']] = ('link', MERGED / row['relative_file'], row['sha256'], row['size'])
    for row in m['w4_area_patch']:
        src = (ROOTS / row['logical_path']).read_bytes()
        body = W9X.patch_root(src)
        files[row['logical_path']] = ('bytes', body, sha256(body).hexdigest(), len(body))
    assert len(files) == len(m['files']) + len(m['w4_area_patch']), 'overlay and root paths overlap'
    return files


def check():
    files = plan()
    bad = [p for p, (kind, src, h, n) in files.items()
           if kind == 'link' and (src.stat().st_size != n or sha256(src.read_bytes()).hexdigest() != h)]
    assert not bad, f'changed overlay files: {bad[:3]}'
    print('XT wild check passed:', len(files), 'files; longest logical path', max(map(len, files)))
    return files


def build():
    assert not OUT.exists(), f'{OUT} exists'
    files = check()
    rows = {}
    for logical, (kind, src, h, n) in files.items():
        t = OUT / 'romfs' / logical
        t.parent.mkdir(parents=True, exist_ok=True)
        if kind == 'link':
            os.link(src, t)
        else:
            t.write_bytes(src)
        rows[logical] = {'sha256': h, 'bytes': n}
    (OUT / 'xt-wild-01.json').write_text(json.dumps({'src': 'XT_wild.py', 'files': rows,
        'merged_manifest_sha256': sha256((MERGED / 'overlay-manifest.json').read_bytes()).hexdigest(),
        'switches_needed': {'LARECOMP_W5R_ZONE_LOTTERY': '1'},
        'note': 'Merged Violet+Compass p1_wrlv wild spawns, roots re-patched on the shared build root.'}, indent=0))
    print(OUT / 'xt-wild-01.json', len(rows))


if __name__ == '__main__':
    {'build': build, '--check': check}.get((sys.argv[1:] or [''])[0], lambda: (_ for _ in ()).throw(SystemExit(__doc__)))()
