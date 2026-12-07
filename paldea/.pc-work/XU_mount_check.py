"""XU r44: mount rule check. A collider layer for SV objects the port does not draw must be mounted together with the
scenery layer that draws them (D:/Games/Paldea/temp/xu/note-anim-colliders.md).

Undrawn objects: D:/Games/Paldea/temp/xu/animated-objects.tsv rows on tile scenes with model_drawn = no (W4's static
filter drops them from the W4V detail parts). Drawers: VY's template expansions: vy67 (route tiles 04_01..05_03) and
vy68 (every tile). A layer carries colliders for undrawn objects when its report.json lists one of them among a
tile's structures (XU_template_col report: [name, kind, has_collision]); for layers not built yet (xu-world-col-rXY,
-all, -first) the rows they will read (VY template list + XU anim rows for tcol2 / --anim-col) are predicted per tile.
A spec's layers = every layer name in its env (VH_EXTRA) and command, and in the JSON files those reference (plans,
layer manifests; two levels). Purpose text is ignored (static jobs name layers there without mounting them).
    XU_mount_check.py SPEC.json ...            -> one line per spec: ok | OFFENDER (layer, tile, object, needs)
    XU_mount_check.py --queue FILE [--above-hold]
Exit 1 when any spec offends.
"""
import csv, json, re, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
ANIM_OBJECTS = Path('D:/Games/Paldea/temp/xu/animated-objects.tsv')
VY_TSV = Path('D:/Games/Paldea/temp/vy/template-collision-for-xu.tsv')
ANIM_COL = Path('D:/Games/Paldea/temp/xu/anim-col.tsv')
ROUTE = {'04_01', '05_01', '04_02', '05_02', '06_02', '04_03', '05_03'}
COLLIDER = re.compile(r'xu-(?:world|template)-col-[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+)*')
DRAWER = re.compile(r'vy6[78][A-Za-z0-9_-]*')


def undrawn():
    out = {}
    for r in csv.DictReader(ANIM_OBJECTS.open(encoding='utf-8'), delimiter='\t'):
        if r['model_drawn'] == 'no' and r['place'].startswith('tile '):
            out[r['root']] = r['place'][5:]
    return out


def drawn_by(drawers, tile):
    return any(d.startswith('vy68') for d in drawers) or (tile in ROUTE and any(d.startswith('vy67') for d in drawers))


def predicted(name, und):
    """{tile: [objects]} a not-yet-built world-col layer will collide with."""
    import XU_terrain_col_slots as S
    m = re.fullmatch(r'xu-world-col-(r\d\d|all|first|titans)', name)
    if not m:
        return None
    key = m.group(1)
    if key == 'first':
        tiles = {'04_01', '05_01'}
    elif key == 'titans':
        import XU_titan_col as TC
        tiles = set(TC.TILES)
    else:
        tiles = {f'{x:02}_{y:02}' for x in range(10) for y in range(10)}
        if key != 'all':
            tiles = {t for t in tiles if f'r{int(t[:2]) // 3}{int(t[3:]) // 3}' == key and t not in S.DONE}
    world = set(Path('D:/Games/Paldea/temp/xu/world-col-tiles.txt').read_text().split())
    rows = defaultdict(list)
    for r in csv.DictReader(VY_TSV.open(encoding='utf-8'), delimiter='\t'):
        t = r['scene'][4:9]
        if r['template'] in und and t in tiles & world:
            rows[t].append(r['template'])
    if key.startswith('r') or key == 'titans':                          # tcol2 twins read the anim rows too
        for r in csv.DictReader(ANIM_COL.open(encoding='utf-8'), delimiter='\t'):
            if r['tile'] in tiles & world and r['name'] in und:
                rows[r['tile']].append(r['name'])
    return dict(rows)


def carried(name, und, cache={}):
    if name not in cache:
        rep = PRIVATE / name / 'report.json'
        if rep.is_file():
            r = json.loads(rep.read_text())
            cache[name] = {t: sorted({s[0] for s in v.get('structures', []) if s[0] in und and s[2]})
                           for t, v in r.items() if not t.startswith('_') and isinstance(v, dict)}
            cache[name] = {t: v for t, v in cache[name].items() if v}
        else:
            cache[name] = predicted(name, und) or {}
    return cache[name]


def strings(path, depth=2, seen=None):
    seen = set() if seen is None else seen
    p = Path(path)
    if depth < 0 or p in seen or not p.is_file() or p.stat().st_size > 20 << 20:
        return ''
    seen.add(p)
    text = p.read_text(encoding='utf-8', errors='replace')
    out = [text]
    for ref in set(re.findall(r'[A-Za-z]:[/\\][^"\'|;\s]+?\.json', text)):
        out.append(strings(ref.replace('\\\\', '/'), depth - 1, seen))
    return '\n'.join(out)


def mounted_text(spec):
    """What a spec mounts: its env (VH_EXTRA etc.) and command arguments, plus the JSON files those reference (plans,
    layer manifests). The purpose/notes text is NOT read: static jobs name layers there without mounting them."""
    try:
        d = json.loads(Path(spec).read_text(encoding='utf-8'))
    except Exception:
        return ''
    own = json.dumps({'env': d.get('env', {}), 'command': d.get('command', [])}).replace('\\\\', '/')
    out = [own]
    for ref in set(re.findall(r'[A-Za-z]:/[^"\'|;\s]+?\.json', own)):
        out.append(strings(ref, 1))
    return '\n'.join(out)


def check(spec, und):
    text = mounted_text(spec)
    layers = sorted(set(COLLIDER.findall(text)))
    drawers = sorted(set(DRAWER.findall(text)))
    bad = []
    for l in layers:
        for t, objs in carried(l, und).items():
            if not drawn_by(drawers, t):
                bad.append({'layer': l, 'tile': t, 'objects': len(objs), 'e.g.': objs[0],
                            'needs': 'vy67 or vy68' if t in ROUTE else 'vy68'})
    return layers, drawers, bad


def main(argv):
    und = undrawn()
    specs = []
    if argv[:1] == ['--queue']:
        lines = Path(argv[1]).read_text(encoding='utf-8').splitlines()
        if '--above-hold' in argv:
            lines = lines[:next((i for i, x in enumerate(lines) if x.strip() == 'HOLD'), len(lines))]
        specs = [x.strip() for x in lines if x.strip().endswith('.json')]
    else:
        specs = argv
    if not specs:
        raise SystemExit(__doc__)
    off = 0
    for s in specs:
        layers, drawers, bad = check(s, und)
        if bad:
            off += 1
            tiles = sorted({b['tile'] for b in bad})
            print(json.dumps({'spec': Path(s).name, 'OFFENDER': True, 'collider_layers': layers, 'drawers': drawers,
                              'tiles': tiles, 'objects': sum(b['objects'] for b in bad),
                              'by_layer': {l: sorted({b['tile'] for b in bad if b['layer'] == l}) for l in
                                           sorted({b['layer'] for b in bad})}}))
        elif layers:
            print(json.dumps({'spec': Path(s).name, 'ok': True, 'collider_layers': layers, 'drawers': drawers}))
    print(json.dumps({'specs': len(specs), 'offenders': off}))
    return 1 if off else 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
