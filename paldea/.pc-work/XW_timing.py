"""XW: measure the first-play steps the estimate only guesses (slot jobs; each fits in 35 min). Writes only:
the timing file D:/Games/Paldea/temp/xw/timing/<job>.json, a scratch folder D:/Games/Paldea/temp/xw/timing/scratch-<job>
(deleted at the end), and for the W12/W24 jobs new private folders with XW names (deleted at the end). Nothing sealed,
no stage, part, layer or receipt of the real install is written. Needs neither XH_root nor XW_region_first.patch: the
world jobs call each generator's own per-tile function in a child (write=False where the generator has it; otherwise
its layer folder is pointed at the scratch folder inside that child), the same children the steps run.
  XW_timing.py <job>     jobs: water-clod detail grass terrain town horizon cast w12-proof w12-subset
Per-tile jobs time 2 tiles alone (uncontended per-tile time), then all 12 with XW_TIMING_JOBS (default 4) at once
(speedup and peak RAM per child, from W4_regions.run_watched).
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
TIMING = Path('D:/Games/Paldea/temp/xw/timing')
FP = json.loads((HERE / 'XW_firstplay_steps.json').read_text(encoding='utf-8'))
TILES = FP['first_play']['world']['tiles']
AREA = 'p1_wrld'


def step_env(sid):
    import W21_install as W
    _, steps = W.load_steps()
    return {**os.environ, **W.step_env(steps[sid]), 'PYTHONIOENCODING': 'utf-8'}


def scratch(job):
    return TIMING / f'scratch-{job}'


def redirect(job):
    import W4V_layers as L
    L.layer_dir = lambda area, layer: scratch(job) / area / layer   # (this child only; write_layer uses it too)
    return L


def one(kind, *args):
    """Child: one unit of work, timed by the parent (run_watched)."""
    if kind == 'w4c':
        os.environ.update(W4_PLACE_COL='za', W4_ANIM_COMPANIONS='1')
        import W4C_ground_models as C
        if C.FADE == 'off':
            os.environ['W4_PLACE_DROP'] = 'fade_outside'
        C.build_tile(AREA, args[0], write=False)
    elif kind == 'w4t':
        import W4T_terrain as T
        T.build_tile(AREA, args[0], write=False)
    elif kind == 'town':
        import W4Town_towns as N
        N.part_child(args[0], args[1], write=False)
    elif kind == 'detail':
        redirect('detail')
        import W4V_detail as D
        D.tile_child(AREA, args[0])
    elif kind == 'grass':
        L = redirect('grass')
        import W4V_grass as G
        G.tile_child(AREA, args[0])
    print(json.dumps({'ok': True}))


def per_unit(job, sid, units, jobs=None):
    from concurrent.futures import ThreadPoolExecutor
    from W4_regions import run_watched
    env = step_env(sid)
    jobs = jobs or int(os.environ.get('XW_TIMING_JOBS', '4'))

    def run(u):
        t0 = time.monotonic()
        try:
            _, peak = run_watched(['XW_timing.py', 'one', *u], env)
            return {'unit': u, 'wall_s': round(time.monotonic() - t0, 1), 'peak_gb': peak}
        except SystemExit as error:
            return {'unit': u, 'wall_s': round(time.monotonic() - t0, 1), 'error': str(error)[-400:]}
    alone = [run(u) for u in units[:2]]
    t0 = time.monotonic()
    with ThreadPoolExecutor(jobs) as pool:
        together = list(pool.map(run, units))
    return {'alone': alone, 'together': {'jobs': jobs, 'units': len(units), 'wall_s': round(time.monotonic() - t0, 1),
                                         'rows': together}}


def mods_equal(a, b):
    import W12_mount
    rows = lambda n: {r['relative_file']: r['sha256'] for r in json.loads(
        (W12_mount.MODS / n / 'overlay-manifest.json').read_text(encoding='utf-8'))['files'] if r['relative_file'] != 'mod.json'}
    ra, rb = rows(a), rows(b)
    diff = sorted(k for k in ra.keys() | rb.keys() if ra.get(k) != rb.get(k))
    return {'files': len(ra), 'identical': not diff, 'differing': diff[:20], 'differing_count': len(diff)}


def w12(job):
    import W12_env
    import W12_mount
    made = []

    def port(out, ids, workers):
        made.extend([out, *[f'w12-xw-part-{k}' for k in range(workers)]])
        t0 = time.monotonic()
        subprocess.run([sys.executable, '-B', 'XW_w12_merge.py', 'port', out, ','.join(map(str, ids))], cwd=HERE,
                       check=True, env=dict(os.environ, XW_W12_WORKERS=str(workers)))
        return round(time.monotonic() - t0, 1)
    try:
        if job == 'w12-proof':  # 4 species, the 907 -> 908 evolution across the two workers
            ids = [906, 907, 908, 909]
            made.append('w12-xw-serial')
            t0 = time.monotonic()
            subprocess.run([str(W12_env.PYTHON), '-B', 'W12_port.py', '--only', ','.join(map(str, ids))], cwd=HERE,
                           check=True, env=dict(os.environ, W12_MOD='w12-xw-serial'))
            W12_mount.seal('w12-xw-serial')
            serial = round(time.monotonic() - t0, 1)
            merged = port('w12-xw-merged', ids, 2)
            return {'species': ids, 'serial_s': serial, 'two_workers_s': merged,
                    'serial_vs_merged': mods_equal('w12-xw-serial', 'w12-xw-merged')}
        ids = sorted(set(FP['first_play']['pokemon']['w12-pokemon']['sv_dev_ids_level_le_8']) | set(range(906, 915)))
        one_s = port('w12-xw-sub1', ids, 1)
        shutil.rmtree(W12_mount.MODS / 'w12-xw-part-0')  # (the next port reuses the part names and reports)
        (W12_mount.MODS.parent / 'port-report-w12-xw-part-0.json').unlink(missing_ok=True)
        four_s = port('w12-xw-sub4', ids, 4)
        return {'species_asked': len(ids), 'one_worker_s': one_s, 'four_workers_s': four_s,
                'one_vs_four': mods_equal('w12-xw-sub1', 'w12-xw-sub4')}
    finally:
        for name in set(made):
            shutil.rmtree(W12_mount.MODS / name, ignore_errors=True)
            (W12_mount.MODS.parent / f'port-report-{name}.json').unlink(missing_ok=True)


def main(job):
    TIMING.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    try:
        if job == 'water-clod':
            os.environ.update({k: v for k, v in step_env('w4v-layers').items() if k.startswith('W4')})
            import W4V_water
            import W4V_clod
            out = {}
            for name, fn in (('water', W4V_water.build), ('clod', W4V_clod.build)):
                t = time.monotonic()
                fn(AREA)
                out[name + '_s'] = round(time.monotonic() - t, 1)
        elif job in ('detail', 'grass'):
            if job == 'grass':  # (tile_child reads the layer's model list: the real one, copied)
                import W4V_layers as L
                (scratch(job) / AREA / 'grass').mkdir(parents=True, exist_ok=True)
                shutil.copyfile(L.layer_dir(AREA, 'grass') / 'models.json', scratch(job) / AREA / 'grass' / 'models.json')
            out = per_unit(job, 'w4v-layers', [[job, t] for t in TILES])
        elif job == 'terrain':
            out = {'w4c': per_unit(job, 'w4t-terrain', [['w4c', t] for t in TILES]),
                   'w4t': per_unit(job, 'w4t-terrain', [['w4t', t] for t in TILES])}
        elif job == 'town':
            import W4Town_towns as N
            inv = json.loads(N.INVENTORY.read_text())
            out = per_unit(job, 'w4town-towns', [['town', c, b] for c, b, *_ in N.streams(inv) if c in ('t01', 't02')])
        elif job == 'horizon':
            os.environ.update({k: v for k, v in step_env('w4v-layers').items() if k.startswith('W4')})
            redirect(job)
            import W4V_detail as D
            out = {'lod_tiles': D.build_lod(AREA)}
        elif job == 'cast':
            import W24_extract as X
            regex = FP['steps']['w24-npcs']['build'][3][3]
            t = time.monotonic()
            try:
                subprocess.run([sys.executable, '-B', 'W24_convert3.py', 'all', '--only', regex], cwd=HERE, check=True,
                               env=dict(step_env('w24-npcs'), W24_C3_OUT='chars3g-xw-timing'))
            finally:
                shutil.rmtree(X.W24 / 'chars3g-xw-timing', ignore_errors=True)
            out = {'regex': regex, 'wall_s': round(time.monotonic() - t, 1)}
        elif job in ('w12-proof', 'w12-subset'):
            out = w12(job)
        else:
            raise SystemExit(__doc__)
    finally:
        shutil.rmtree(scratch(job), ignore_errors=True)
    result = {'job': job, 'tiles': TILES, 'wall_s': round(time.monotonic() - t0, 1), **out}
    (TIMING / f'{job}.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    print(json.dumps({'job': job, 'wall_s': result['wall_s']}))


if __name__ == '__main__':
    if sys.argv[1:2] == ['one']:
        one(*sys.argv[2:])
    else:
        main(sys.argv[1])
