"""UE: supplementary p1_wrlv stage with the animation companions/clips the W4V detail layer never staged.

Cause (static, UE in JN_house_hang.md): W4V_detail.py imports W4V_layers (-> W4_area_import) at module top, so
W4_area_import freezes PATH_EXTENSIONS/_CLOSURE_SUFFIX before tile_child() sets W4_ANIM_COMPANIONS=1. Every detail
part was built without .tracs/.tracl/.tracp/.tracr/.tracm/.tranm. 20 of the 187 graphs in the composed p1_wrlv
overlay (objects_un_pl01, objects_un_pokemoncenter01, pokecen machines, base flags, lighthouses, shrines, ...) name
companions that no layer supplies: the AL/CI loading-stall class (graph read, loader waits forever).

This stage only ADDS files (never replaces one): private/ue01/wrlv-anim/romfs/<logical path>, resolved from the
user's own Violet copy through W4_area_import.resolve (same walk as CI_mesagoza_stage.animation_tree).

  UE_wrlv_anim.py --check      read-only: list graphs with unresolved refs and resolve them (no writes)
  UE_wrlv_anim.py --stage      write the stage + manifest.json (refuses if the folder exists)
  UE_wrlv_anim.py --verify     re-hash the written stage and re-walk the graphs against overlay + stage
"""
import json
import os
import re
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

OVERLAY = Path('D:/Games/Paldea/pc-agent-20261114/private/claude2/w4-staging/p1_wrlv/overlay')
STAGE = Path('D:/Games/Paldea/pc-agent-20261114/private/ue01/wrlv-anim')
ANIM = re.compile(r'\.(trac[nslprm]|tranm|trcrv)$')


def long_path(path):
    text = str(Path(path).absolute())
    return text if text.startswith('\\\\?\\') or os.name != 'nt' else '\\\\?\\' + text


def overlay_animation(root=OVERLAY):
    """{logical path: bytes} for every animation file in every mod of the composed overlay."""
    out = {}
    for dp, _, fn in os.walk(long_path(root)):
        for name in fn:
            if not ANIM.search(name):
                continue
            full = os.path.join(dp, name)
            rel = full.replace('\\', '/').split('/romfs/', 1)
            if len(rel) != 2:
                continue
            with open(full, 'rb') as stream:
                out.setdefault(rel[1], stream.read())
    return out


def broken(staged):
    from AL_town_stall import logical_path, references
    from CI_mesagoza_stage import ANIM_SUFFIXES
    bad = {}
    for path, body in staged.items():
        if not path.endswith('.tracn'):
            continue
        miss = sorted({logical_path(path, r) for r in references(body) if Path(r).suffix in ANIM_SUFFIXES}
                      - staged.keys())
        if miss:
            bad[path] = miss
    return bad


def plan():
    from CI_mesagoza_stage import animation_tree
    from W4_area_import import resolve, za_overlap
    staged = overlay_animation()
    bad = broken(staged)
    edges, added = animation_tree(sorted(bad), staged, resolve)
    overlap = za_overlap(added) if added else []
    if overlap:
        raise ValueError(f'resolved paths already in the Z-A catalogue: {sorted(overlap)[:3]}')
    if broken({**staged, **{p: b for p, (_, b) in added.items()}}):
        raise ValueError('graphs still unresolved after the walk')
    return staged, bad, added


def stage():
    if STAGE.exists():
        raise FileExistsError(STAGE)
    staged, bad, added = plan()
    rows = []
    for path, (owner, body) in sorted(added.items()):
        target = STAGE / 'romfs' / path
        os.makedirs(long_path(target.parent), exist_ok=True)
        with open(long_path(target), 'wb') as stream:
            stream.write(body)
        rows.append({'logical_path': path, 'owner': str(owner), 'size': len(body), 'sha256': sha256(body).hexdigest()})
    manifest = {'task': 'UE', 'overlay': str(OVERLAY), 'graphs_fixed': sorted(bad), 'files': rows,
                'rule': 'additive only: the runner refuses to replace an existing mounted file'}
    (STAGE / 'manifest.json').write_text(json.dumps(manifest, indent=1))
    return {'graphs': len(bad), 'files': len(rows), 'bytes': sum(r['size'] for r in rows), 'stage': str(STAGE)}


def verify():
    manifest = json.loads((STAGE / 'manifest.json').read_text())
    files = {}
    for row in manifest['files']:
        with open(long_path(STAGE / 'romfs' / row['logical_path']), 'rb') as stream:
            body = stream.read()
        if sha256(body).hexdigest() != row['sha256']:
            raise ValueError(f'hash changed: {row["logical_path"]}')
        files[row['logical_path']] = body
    staged = overlay_animation()
    clash = sorted(set(files) & staged.keys())
    left = broken({**staged, **files})
    return {'files': len(files), 'clash_with_overlay': clash[:3], 'unresolved_after': len(left),
            'ok': not clash and not left}


if __name__ == '__main__':
    arg = sys.argv[1:2]
    if arg == ['--check']:
        staged, bad, added = plan()
        print(json.dumps({'anim_files': len(staged), 'graphs_unresolved': len(bad), 'resolved_files': len(added),
                          'by_ext': {e: sum(p.endswith(e) for p in added) for e in
                                     ('.tracs', '.tracl', '.tracp', '.tracr', '.tracm', '.tranm', '.tracn', '.trcrv')}}))
    elif arg == ['--stage']:
        print(json.dumps(stage()))
    elif arg == ['--verify']:
        result = verify()
        print(json.dumps(result))
        raise SystemExit(0 if result['ok'] else 1)
    else:
        raise SystemExit(__doc__)
