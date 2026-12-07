"""XU r44: owned, parallel terrain + world collider runner for a player install (replaces the 16 region slot jobs).

Same builders, unchanged (XU_terrain_col2.build_tile + XU_terrain_col.xa_attrs, XU_template_col.build_tile vy=True),
with the XU_owned bindings (install W4 stack, VY inputs, wall tops, keyed output folder) and XU_chunks_fast (W4's chunk
layout from its own manifests), in N worker processes over TILES (each tile is independent; output is collected and
written sorted, so it is byte-identical for any N).
  stage 1  refined terrain colliders  -> OUT/xu-terrain-col-LABEL   (resumable: skipped when its manifest exists)
  stage 2  world-col part scenes for the world-col tiles among TILES -> OUT/xu-world-col-LABEL
           (templates + world-end walls + signposts; animated-object rows only with --anim-col, see
           D:/Games/Paldea/temp/xu/note-anim-colliders.md)
  stage 3  XU_col_check.check_tile per tile (self-contained geometry; replaces XU_col_rebase --check on vhn-85t3)
Workers: --workers N, else min(cores - 2, --mem-gb / 0.6) (0.6 GB = the largest tile's worker peak, rounded up);
tiles are dispatched largest first (W4 manifest collider count), results kept in tile order.

  XU_owned_regions.py build LABEL (--tiles T ... | --region rXY | --all) [--mem-gb G | --workers N]
        [--base ROMFS ...] [--vy-romfs R] [--vy-data D] [--wall-tops J] [--anim-col TSV] [--out DIR]
  XU_owned_regions.py compare-first [--workers N]   this PC: 04_01 05_01 through the runner (reference VY inputs) into
        a scratch folder; hashes vs private/xu-terrain-col-02 and xu-world-col-03's two part scenes + blocks
"""
import argparse, hashlib, json, os, shutil, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
WORLD_TILES = Path('D:/Games/Paldea/temp/xu/world-col-tiles.txt')     # tiles that carry world-col part scenes
SCRATCH = Path('D:/Games/Paldea/temp/xu/owned-regions-scratch')
GB_PER_WORKER = 0.6
_CFG = {}


def _init(cfg):
    """Worker (and parent) bindings: identical in every process."""
    _CFG.update(cfg)
    for k, v in cfg['env'].items():
        os.environ[k] = v
    import XU_chunks_fast
    XU_chunks_fast.install()
    import XU_owned as O
    base = [Path(b) for b in cfg['base']]
    O.terrain_modules(base, cfg['vy_romfs'], cfg['vy_data'], cfg['root'], cfg['wall_tops'])
    os.environ.update(cfg['env'])                       # terrain_modules sets XU_SIGNPOSTS: the runner's choice wins
    import XU_template_col as TC
    TC.COL_OF.update({t: cfg['terrain_name'] for t in cfg['tiles']})


def _terrain(tile):
    import XU_terrain_col as T1
    import XU_terrain_col2 as T2
    import XU_terrain_col_par as PAR
    t0 = time.time()
    files, st, *_ = T2.build_tile(tile)
    att, used = T1.xa_attrs(files)
    files.update(att)
    st.update(xa_attrs_on_new_blocks=used, peak_mb=PAR._peak_mb(), seconds=round(time.time() - t0, 1))
    return tile, files, st


def _world(tile):
    import XU_template_col as TC
    TC.DUPS.clear()
    files, rep = TC.build_tile(tile, vy=True)
    return tile, files, rep, list(TC.DUPS)


def _check(tile):
    import XU_col_check as K
    return K.check_tile(tile, Path(_CFG['root']) / _CFG['terrain_name'], [Path(b) for b in _CFG['base']])


def _pool(fn, tiles, workers, cfg):
    big = sorted(tiles, key=_size, reverse=True)                       # largest first, results re-keyed by tile
    if workers <= 1:
        _init(cfg)
        res = [fn(t) for t in big]
    else:
        with ProcessPoolExecutor(max_workers=workers, initializer=_init, initargs=(cfg,)) as ex:
            res = list(ex.map(fn, big))
    key = (lambda r: r[0]) if isinstance(res[0], tuple) else (lambda r: r['tile'])
    return sorted(res, key=key)


def _size(tile):
    import W4_area_import as A
    m = A.STAGING / f'p1_t{tile}' / 'manifest.json'
    return json.loads(m.read_text()).get('colliders', 0) if m.is_file() else 0


def _write(out, name, files, source, rep):
    tmp = out.with_name(out.name + '.partial')
    if tmp.exists():
        shutil.rmtree(tmp)
    for k in sorted(files):
        (tmp / 'romfs' / k).parent.mkdir(parents=True, exist_ok=True)
        (tmp / 'romfs' / k).write_bytes(files[k])
    (tmp / f'{name}.json').write_text(json.dumps({'source': source, 'files': {
        k: {'bytes': len(files[k]), 'sha256': hashlib.sha256(files[k]).hexdigest()} for k in sorted(files)}}, indent=1))
    (tmp / 'report.json').write_text(json.dumps(rep, indent=1, default=str))
    tmp.rename(out)


def workers_for(mem_gb=None, workers=None):
    if workers:
        return max(1, int(workers))
    cores = max(1, (os.cpu_count() or 4) - 2)
    return max(1, min(cores, int(mem_gb / GB_PER_WORKER))) if mem_gb else cores


def build(label, tiles, workers, base, vy_romfs=None, vy_data=None, wall_tops=None, anim_col=None, root=None):
    import XU_owned as O
    root = Path(root or O.keyed())
    tname, wname = f'xu-terrain-col-{label}', f'xu-world-col-{label}'
    env = {'XU_NO_DUP': '1', 'XU_WALLS': '1'}
    if vy_data:
        sign = Path(vy_data) / 'signposts-route.tsv'
        if anim_col:                                    # VY signposts + animated rows (only with vy68 mounted)
            merged = root / f'signposts-plus-anim-{label}.tsv'
            a = sign.read_text(encoding='utf-8').rstrip('\n').split('\n')
            b = Path(anim_col).read_text(encoding='utf-8').rstrip('\n').split('\n')
            assert a[0] == b[0], 'signpost/anim headers differ'
            root.mkdir(parents=True, exist_ok=True)
            merged.write_text('\n'.join(a + b[1:]) + '\n', encoding='utf-8')
            sign = merged
        env['XU_SIGNPOSTS'] = str(sign)
    cfg = {'env': env, 'base': [str(b) for b in base], 'vy_romfs': vy_romfs, 'vy_data': vy_data,
           'wall_tops': wall_tops, 'root': str(root), 'terrain_name': tname, 'tiles': list(tiles)}
    log, t0 = {'label': label, 'tiles': len(tiles), 'workers': workers}, time.time()
    if not (root / tname / f'{tname}.json').exists():
        res = _pool(_terrain, tiles, workers, cfg)
        files, rep = {}, {}
        for tile, f, st in res:
            assert not set(f) & set(files), f'{tile}: files shared with another tile'
            files.update(f)
            rep[tile] = st
        _write(root / tname, tname, files, f'XU_owned_regions.py stage 1 ({len(tiles)} tiles; XU_terrain_col2 rule)', rep)
    log['stage1_s'] = round(time.time() - t0)
    wt = sorted(set(WORLD_TILES.read_text().split()) & set(tiles))
    if wt and not (root / wname / f'{wname}.json').exists():
        res = _pool(_world, wt, workers, cfg)
        files, rep = {}, {}
        for tile, f, r, dups in res:
            files.update(f)
            rep[tile] = dict(r, duplicates_skipped=dups)
        _write(root / wname, wname, files, 'XU_owned_regions.py stage 2 (XU_template_col build-vy rule)', rep)
    log['stage2_s'] = round(time.time() - t0) - log['stage1_s']
    checks = _pool(_check, tiles, workers, cfg)
    log['stage3_s'] = round(time.time() - t0) - log['stage1_s'] - log['stage2_s']
    log['check_failed'] = [c['tile'] for c in checks if not c['pass']]
    (root / f'{tname}-check.json').write_text(json.dumps(checks, indent=1))
    print(json.dumps(log))
    return 0 if not log['check_failed'] else 1


def tiles_of(a):
    if a.tiles:
        return sorted(a.tiles)
    import XU_terrain_col_slots as S
    from XU_owned import FIRST_TILES          # install: every tile but the first area (its own step); this PC built
    every = [f'{x:02}_{y:02}' for x in range(10) for y in range(10)   # the 5 other route tiles as col-03/-04
             if f'{x:02}_{y:02}' not in FIRST_TILES]
    if a.region:                                   # same grouping as the region jobs, without this PC's count file
        return [t for t in every if f'r{int(t[:2]) // 3}{int(t[3:]) // 3}' == a.region]
    return every


def compare_first(workers):
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH)
    import XU_owned as O
    t0 = time.time()
    rc = build('first', ['04_01', '05_01'], workers, O.install_base(), PRIVATE / 'vy-overlay/romfs',
               'D:/Games/Paldea/temp/vy', 'D:/Games/Paldea/temp/xu/wall-tops.json', root=SCRATCH)
    res = {'build_rc': rc, 'seconds': round(time.time() - t0), 'workers': workers}
    for mine, ref in (('xu-terrain-col-first', 'xu-terrain-col-02'), ('xu-world-col-first', 'xu-world-col-03')):
        a = O.tree(SCRATCH / mine / 'romfs')
        b = O.tree(PRIVATE / ref / 'romfs')
        if ref == 'xu-world-col-03':
            b = {k: v for k, v in b.items() if k in a}
        diff = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
        res[mine] = {'files': len(a), 'reference': ref, 'identical': not diff, 'differing': diff[:6]}
    Path('D:/Games/Paldea/temp/xu/owned-regions-proof.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res))
    shutil.rmtree(SCRATCH, ignore_errors=True)
    return 0 if rc == 0 and all(v['identical'] for v in res.values() if isinstance(v, dict)) else 1


if __name__ == '__main__':
    ap = argparse.ArgumentParser(usage=__doc__)
    ap.add_argument('mode', choices=['build', 'compare-first'])
    ap.add_argument('label', nargs='?')
    ap.add_argument('--tiles', nargs='+'); ap.add_argument('--region'); ap.add_argument('--all', action='store_true')
    ap.add_argument('--mem-gb', type=float); ap.add_argument('--workers', type=int)
    ap.add_argument('--base', nargs='+'); ap.add_argument('--vy-romfs'); ap.add_argument('--vy-data')
    ap.add_argument('--wall-tops'); ap.add_argument('--anim-col'); ap.add_argument('--out')
    a = ap.parse_args()
    w = workers_for(a.mem_gb, a.workers)
    if a.mode == 'compare-first':
        raise SystemExit(compare_first(w if a.workers else 2))
    import XU_owned as O
    if not a.label:
        raise SystemExit('LABEL required')
    raise SystemExit(build(a.label, tiles_of(a), w, a.base or O.install_base(), a.vy_romfs, a.vy_data, a.wall_tops,
                           a.anim_col, a.out))
