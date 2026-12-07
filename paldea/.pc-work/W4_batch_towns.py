"""W4 (Claude-2): stage one Z-A area per Violet town/city: its streaming scenes' buildings plus
the terrain tiles under them (1-tile margin limited to tiles touched by objects).
Area ids: p1_ + 4 chars (town_t01 -> p1_tt01, town_c02 -> p1_tc02). Read-only on game inputs;
outputs to D: staging. Usage: python -B W4_batch_towns.py [--za-col | --swap-col] [town_t01 town_c02 ...]
--za-col / --swap-col: collider fix (W4_PLACE_COL=za or swap, W4_ANIM_COMPANIONS=1) under fresh ids
p1_z + code or p1_s + code (town_t08 -> p1_zt08 / p1_st08), so the original p1_t* stagings stay unchanged."""
import json, os, subprocess, sys
from pathlib import Path
FIX = next((m for m in ('za', 'swap') if f'--{m}-col' in sys.argv), None)
ZA_COL = FIX is not None
if FIX:
    sys.argv.remove(f'--{FIX}-col')
    os.environ.update(W4_PLACE_COL=FIX, W4_ANIM_COMPANIONS='1')
PREFIX = {'za': 'p1_z', 'swap': 'p1_s', None: 'p1_t'}[FIX]
from struct import unpack_from
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4_area_import as w
import W4_city as c
from W4_area_import import STAGING

PY = sys.executable
HERE = Path(__file__).resolve().parent


def object_tiles(place):
    from probe_world_resources import _Budget, _Reader
    from violet_scene_compose import object_graph
    from violet_scene_bedroom_mother_actor import nested_reader
    known = json.loads(c.CENSUS2.read_text())
    pts = []
    for n in c.place_scene_names(place, known):
        data = w.resolve([c.scene_path(n)])[c.scene_path(n)][1]
        r = _Reader(memoryview(data), _Budget())
        for root in r.root.vector(4, 8192, required=True):
            g = object_graph(r, [root])
            v = nested_reader(r, g[root])
            try:
                pose = v.root.child(1, required=True)
                pts.append(unpack_from('<3f', v.data, pose.field(2, 12, required=True)))
            except Exception:
                continue
    tiles = sorted({f'{int(x // 500):02}_{int(-z // 500):02}' for x, _, z in pts
                    if 0 <= x < 5000 and -5000 < z <= 0 and abs(x) + abs(z) > 50})   # skip origin-placed helpers
    return pts, tiles


def run(*args):
    out = subprocess.run([PY, '-B', *map(str, args)], cwd=HERE, capture_output=True, text=True, timeout=3600)
    if out.returncode:
        raise RuntimeError(out.stderr[-800:])
    return out.stdout


def stage(place):
    area = (PREFIX + place.split('_')[1])[:7]
    pts, tiles = object_tiles(place)
    if not tiles:
        return {'place': place, 'status': 'no positioned objects'}
    for tile in tiles:
        if not (STAGING / f'p1_t{tile}' / 'manifest.json').exists():
            run('W4_area_import.py', '--tile', tile, '--stride', '8', '--threshold', '1.0', '--stage')
    out = run('W4_area_scene.py', '--tiles', ','.join(tiles), '--area', area, '--visible', '--plants', '--places', place)
    report = json.loads(out)
    xs, ys, zs = zip(*pts)
    return {'place': place, 'area': area, 'tiles': tiles, 'objects': len(pts),
            'center': [round(sum(xs) / len(xs), 1), round(max(ys) + 2, 1), round(sum(zs) / len(zs), 1)],
            'scene_bytes': report['scene_bytes'], 'colliders': report['colliders'],
            'place_roots': report['place_roots'], 'render_files': report['render_files'],
            'place_collision': report.get('place_collision'), 'start_position': report.get('start_position')}


if __name__ == '__main__':
    places = sys.argv[1:] or sorted({'_'.join(n.split('_')[:2]) for n in json.loads(c.CENSUS2.read_text())})
    results = []
    for place in places:
        try:
            results.append(stage(place))
        except Exception as error:
            results.append({'place': place, 'status': f'error: {error}'[:400]})
        print(json.dumps(results[-1]), flush=True)
    (STAGING / (f'towns-summary-{FIX}.json' if FIX else 'towns-summary.json')).write_text(json.dumps(results, indent=1))
    if ZA_COL:   # lead run specs for every restaged town, same orbit control as w4-zt08-a01
        from W4_lead_specs import write
        runs = [(f"w4-{r['area'][3:]}-a01", f"W4 collider fix: {r['place']} as {r['area']}", r['area'], 'orbit', 600)
                for r in results if r.get('area')
                and not (HERE / f"unified-za-w4-{r['area'][3:]}-a01-spec.json").exists()]   # keep existing specs
        print(json.dumps({'lead_specs': write(None, runs)}), flush=True)
