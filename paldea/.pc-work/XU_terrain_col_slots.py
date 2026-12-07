"""XU: all-tiles terrain-collider refinement as region slot jobs (static, no game; not queued).

Region = 3x3 tiles (XX//3, YY//3), only tiles still on coarse W4 blocks (col-02/03/04 cover 04_01 05_01 04_02 05_02
06_02 04_03 05_03). Each region job = `XU_terrain_col_slots.py run RXY`: skips when private/xu-terrain-col-rXY has its
manifest (resumable per region), else XU_terrain_col2.py build-to xu-terrain-col-rXY <tiles> (accuracy rule: walkable
2 cm / all 10 cm, replaced chunks dropped from the winning ground scene, XA terrain attrs on new blocks).
After a region lands, rebuild xu-world-col for its tiles (that layer's part scenes must reference the new refined
blocks; XU_template_col.COL_OF needs the region layer per tile) and run XU_col_rebase.py --check on the stack.
Estimates per region from `XU_terrain_col2.py count` (D:/Games/Paldea/temp/xu/col2-count-all.txt): blocks after =
sealed + W4C (store) + net new; Physics = blocks x 11 KB (measured 8.5-11 KB/block, 19 stock runs) for the region
fully resident; disk = new blocks x 6.7 KB (fixed-size template block) + ground/part scenes.
    XU_terrain_col_slots.py specs   -> D:/Games/Paldea/temp/xu/slots/xu-tcol-rXY-spec.json + regions.tsv
    XU_terrain_col_slots.py run RXY -> the slot command
"""
import json, os, subprocess, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
COUNTS = Path('D:/Games/Paldea/temp/xu/col2-count-all.txt')
OUT = Path('D:/Games/Paldea/temp/xu/slots')
STORE = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs/field_graphic/paldea_scene')
DONE = {'04_01', '05_01', '04_02', '05_02', '06_02', '04_03', '05_03'}
WORKERS = max(1, (os.cpu_count() or 4) - 2)          # 16 threads here -> 14; RAM per worker: see XU_terrain_col_par check
MIN_PER_TILE = 8                     # measured: ~5-10 min per tile (W4C rebuild + quadtree + encode + XA attrs)


def counts():
    out = {}
    for line in COUNTS.read_text().splitlines():
        if line.startswith('{'):
            d = json.loads(line)
            out[d['tile']] = d
    return out


def regions(c):
    reg = defaultdict(list)
    for t in sorted(c):
        if t in DONE:
            continue
        xx, yy = (int(v) for v in t.split('_'))
        reg[f'r{xx // 3}{yy // 3}'].append(t)
    return reg


def specs():
    c = counts()
    OUT.mkdir(parents=True, exist_ok=True)
    rows, tot = [], defaultdict(float)
    for r, tiles in sorted(regions(c).items()):
        w4c = sum(len(list((STORE / f'p1c{t.replace("_", "")}_terrain').glob('*.trcol'))) for t in tiles)
        sealed = sum(c[t]['sealed'] for t in tiles)
        net = sum(c[t]['net_blocks'] for t in tiles)
        new = sum(c[t]['new_chunks'] for t in tiles)
        blocks = sealed + w4c + net
        phys, disk = blocks * 11 / 1024, new * 6.7 / 1024
        rows.append((r, ' '.join(tiles), len(tiles), sealed + w4c, blocks, net, round(phys), round(disk)))
        for k, v in (('tiles', len(tiles)), ('net', net), ('disk', disk), ('phys', phys)):
            tot[k] += v
        wall = -(-len(tiles) // min(WORKERS, len(tiles))) * MIN_PER_TILE      # parallel: ceil(tiles/workers) rounds
        spec = {'label': f'xu-tcol-{r}', 'purpose': f'XU static slot job (no game): terrain colliders refined to the '
                f'accuracy rule for {len(tiles)} tiles ({", ".join(tiles)}) -> private/xu-terrain-col-{r}; resumable '
                f'(each stage skips when its manifest exists); then rebuilds xu-world-col-{r} for the world-col tiles of the region and '
                f'runs XU_col_rebase --check on vhn-85t3 (job fails unless all pass). {WORKERS} workers, byte-identical for any N. '
                f'~{wall + 15} min, ~{round(disk)} MB. Mount xu-terrain-col-{r} then xu-world-col-{r} after xu-world-col-03.',
                'cwd': str(HERE).replace('\\', '/'), 'timeout_seconds': max(3600, (wall + 15) * 180),
                'env': {'PYTHONIOENCODING': 'utf-8'},
                'command': [PY, '-B', str(HERE / 'XU_terrain_col_slots.py').replace('\\', '/'), 'run', r]}
        (OUT / f'xu-tcol-{r}-spec.json').write_text(json.dumps(spec, indent=1))
    (OUT / 'regions.tsv').write_text('region\ttiles\tn\tblocks_today\tblocks_after\tnet_new\tphysics_MB_resident\tdisk_MB\n' +
                                     '\n'.join('\t'.join(map(str, x)) for x in rows) + '\n')
    for x in rows:
        print(*x, sep='\t')
    print('total tiles', int(tot['tiles']), 'net new blocks', int(tot['net']), 'disk MB', round(tot['disk']),
          'Physics if ALL resident MB', round(tot['phys']), 'hours ~', round(tot['tiles'] * MIN_PER_TILE / 60, 1))


ROUTE_CENTRE = (4.5, 2.0)            # finished route tiles (04_01..05_03); progression proxy = distance from here


def order():
    """Regions by distance of their tile centroid from the route (South Province first, then outward)."""
    import math
    reg = regions(counts())
    def d(r):
        ts = [tuple(int(v) for v in t.split('_')) for t in reg[r]]
        cx, cy = sum(t[0] for t in ts) / len(ts), sum(t[1] for t in ts) / len(ts)
        return math.hypot(cx - ROUTE_CENTRE[0], cy - ROUTE_CENTRE[1])
    return sorted(reg, key=d)


WORLD_TILES = Path('D:/Games/Paldea/temp/xu/world-col-tiles.txt')     # tiles xu-world-col-03 ships part scenes for
CHECK_SPEC = 'D:/Games/Paldea/temp/vh/vhn-85t3-spec.json'                 # integration stack for the rebase check
SIGNPOSTS = 'D:/Games/Paldea/temp/vy/signposts-route.tsv'


def run(r):
    """Region job, three stages, each resumable; the job fails unless all three pass:
    1 terrain refinement -> private/xu-terrain-col-rXY (parallel, byte-identical for any N)
    2 world-col rebuild for the region's world-col tiles -> private/xu-world-col-rXY (templates + signposts + walls,
      part scenes referencing stage 1's refined blocks; mount after xu-world-col-03 and xu-terrain-col-rXY)
    3 XU_col_rebase.py --check of stage 1's ground scenes on CHECK_SPEC's stack (every tile must equal the rebase)"""
    tiles = regions(counts())[r]
    out = PRIV / f'xu-terrain-col-{r}'
    if (out / f'xu-terrain-col-{r}.json').exists():
        print(f'stage 1 done: {out}')
    elif out.exists():
        raise SystemExit(f'{out} exists without its manifest (interrupted): remove it, then rerun this region')
    else:
        import XU_terrain_col_par as PAR                 # N = cores - 2 workers, byte-identical for any N
        PAR.build(f'xu-terrain-col-{r}', tiles, WORKERS)
    built = {t for t in tiles if (out / 'romfs').glob(f'world/ik_scene/field/unity_output/p1_g{t.replace("_", "")}_/*.trscn')
             and any((out / 'romfs').glob(f'world/ik_scene/field/unity_output/p1_g{t.replace("_", "")}_/*.trscn'))}
    wt = sorted(set(WORLD_TILES.read_text().split()) & set(tiles))
    wout = PRIV / f'xu-world-col-{r}'
    if not wt:
        print('stage 2: no world-col tiles in this region')
    elif (wout / f'xu-world-col-{r}.json').exists():
        print(f'stage 2 done: {wout}')
    elif wout.exists():
        raise SystemExit(f'{wout} exists without its manifest (interrupted): remove it, then rerun this region')
    else:
        env = {**os.environ, 'XU_NO_DUP': '1', 'XU_WALLS': '1', 'XU_SIGNPOSTS': SIGNPOSTS,
               'XU_COL_OVERRIDE': json.dumps({t: f'xu-terrain-col-{r}' for t in wt if t in built})}
        rc = subprocess.call([PY, '-B', str(HERE / 'XU_template_col.py'), 'build-vy', f'xu-world-col-{r}', *wt], env=env)
        if rc:
            return rc
    if built:
        res = subprocess.run([PY, '-B', str(HERE / 'XU_col_rebase.py'), '--check', CHECK_SPEC, str(out)],
                             capture_output=True, text=True)
        rep = json.loads(res.stdout) if res.returncode == 0 else None
        bad = [k for k, v in (rep or {}).items() if not v['same_as_col_layer']]
        if rep is None or bad:
            print('stage 3 FAILED: rebase differs for', bad or res.stderr[-300:])
            return 1
        print(f'stage 3 ok: {len(rep)} ground scenes equal the rebase on {Path(CHECK_SPEC).name}')
    return 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['specs']:
        specs()
        o = order()
        (OUT / 'order.txt').write_text(
            '\n'.join((OUT / f'xu-tcol-{r}-spec.json').as_posix() for r in o) + '\n')
        print('order:', ' '.join(o))
    elif len(a) == 2 and a[0] == 'run':
        sys.exit(run(a[1]))
    else:
        raise SystemExit(__doc__)
