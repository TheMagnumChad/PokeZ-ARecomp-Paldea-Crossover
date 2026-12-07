"""XU: parallel terrain-collider refinement (XU_terrain_col2's accuracy rule, N worker processes; same bytes for any N).

Tiles are independent (each tile's blocks, part scene, ground scenes and XA attributes depend only on that tile's
inputs), so each worker builds whole tiles; the parent collects {path: bytes} and writes them sorted, so the output
is byte-identical for any N and any completion order. Usable by the install runner:
    from XU_terrain_col_par import build
    build('xu-terrain-col-r10', ['03_00', '03_01', ...], workers=None)   # None = os.cpu_count() - 2
CLI:
    XU_terrain_col_par.py build NAME [--workers N] TILE ...  -> private/NAME (+ manifest, report.json); refuses overwrite
    XU_terrain_col_par.py check TILE [--workers N]           -> builds TILE in-process and in a 2-worker pool (a second
                                                               small tile alongside), compares sha256 of every file; no
                                                               write, no slot
Memory: one worker peaks at the tile's W4C model triangles + quadtree + encode (measured by `check`, printed).
"""
import hashlib, json, os, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')


def _peak_mb():
    """Peak working set of this process (Windows GetProcessMemoryInfo; None elsewhere)."""
    try:
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
                (n, ctypes.c_size_t) for n in ('PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage',
                                               'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
                                               'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]
        c = PMC(); c.cb = ctypes.sizeof(c)
        k = ctypes.WinDLL('psapi')
        k.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
        ok = k.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(c), c.cb)
        return round(c.PeakWorkingSetSize / 2 ** 20) if ok else None
    except Exception:
        return None


def tile_job(tile):
    """One tile -> (tile, {path: bytes}, report). Runs in a worker (fresh process: W4C env set by the import)."""
    import XU_terrain_col2 as T2
    import XU_terrain_col as T1
    import numpy as np
    files, st, aft, bef, keep = T2.build_tile(tile)
    attributed, used = T1.xa_attrs(files)
    files.update(attributed)
    st['xa_attrs_on_new_blocks'] = used
    st['peak_mb'] = _peak_mb()
    maps = {}
    for tag, grid in (('today', bef), ('after', aft)):
        import io
        from PIL import Image
        d = np.nan_to_num(np.where(keep, grid, np.nan) * 100, nan=0.0)
        s = np.clip(d / 30.0, -1, 1)
        img = np.zeros(d.shape + (3,), np.uint8)
        img[..., 0] = (255 * np.clip(s, 0, 1)).astype(np.uint8)
        img[..., 2] = (255 * np.clip(-s, 0, 1)).astype(np.uint8)
        img[..., 1] = (40 * (1 - np.abs(s))).astype(np.uint8)
        buf = io.BytesIO()
        Image.fromarray(img[::-1]).resize((1026, 1026), Image.NEAREST).save(buf, format='PNG')
        maps[f'colerr-{tag}-{tile}.png'] = buf.getvalue()
    return tile, files, st, maps


def run_tiles(tiles, workers):
    if workers <= 1:
        return [tile_job(t) for t in tiles]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(tile_job, tiles))            # map keeps input order: deterministic collection


def build(name, tiles, workers=None):
    workers = workers or max(1, (os.cpu_count() or 4) - 2)
    out = PRIV / name
    if out.exists():
        raise SystemExit(f'{out} exists; refusing')
    results = run_tiles(sorted(tiles), workers)
    allf, rep = {}, {}
    for tile, files, st, maps in results:
        dup = set(files) & set(allf)
        assert not dup, f'{tile}: files shared with another tile {sorted(dup)[:2]}'
        allf.update(files)
        rep[tile] = st
        (out / 'maps').mkdir(parents=True, exist_ok=True)
        for fn, b in maps.items():
            (out / 'maps' / fn).write_bytes(b)
    for k in sorted(allf):
        (out / 'romfs' / k).parent.mkdir(parents=True, exist_ok=True)
        (out / 'romfs' / k).write_bytes(allf[k])
    (out / f'{name}.json').write_text(json.dumps({'source': f'XU_terrain_col_par.py ({len(tiles)} tiles; accuracy rule)',
        'files': {k: {'bytes': len(allf[k]), 'sha256': hashlib.sha256(allf[k]).hexdigest()} for k in sorted(allf)}}, indent=1))
    (out / 'report.json').write_text(json.dumps(rep, indent=1))
    return out, len(allf), rep


def check(tile, workers=2, other='03_00'):
    """Same bytes in-process and in a pool (with a second tile competing for the workers)."""
    a = tile_job(tile)
    b = {r[0]: r for r in run_tiles([tile, other], workers)}[tile]
    ha = {k: hashlib.sha256(v).hexdigest() for k, v in a[1].items()}
    hb = {k: hashlib.sha256(v).hexdigest() for k, v in b[1].items()}
    same = ha == hb
    print(json.dumps({'tile': tile, 'files': len(ha), 'identical': same, 'peak_mb_in_process': a[2]['peak_mb'],
                      'peak_mb_worker': b[2]['peak_mb']}))
    return 0 if same else 1


if __name__ == '__main__':
    a = sys.argv[1:]
    w = None
    if '--workers' in a:
        i = a.index('--workers'); w = int(a[i + 1]); del a[i:i + 2]
    if len(a) >= 3 and a[0] == 'build':
        out, n, _ = build(a[1], a[2:], w)
        print(out.as_posix(), n)
    elif len(a) == 2 and a[0] == 'check':
        sys.exit(check(a[1], w or 2))
    else:
        raise SystemExit(__doc__)
