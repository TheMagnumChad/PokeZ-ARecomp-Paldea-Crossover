"""VP round 5: INDEPENDENT check of a shared-build overlay (shares no comparison code with VP_overlay / VP_convert).

For every RomFS path the spec's OLD-PATH full mount would serve, the bytes the host serves on the shared build + overlay
must equal the bytes it serves on the old mount. "Served" follows the host's own rule (runtime/services/fs.c layer_init /
layer_file): mods ordered by settings mods_order, then by name; names starting '.' or '_' and mods in mods_off are off;
the first layer that has a file wins (paths compared case-insensitively, as the host's stat on Windows does).

  old side:    an old-path scratch mount of the spec (its own mount code; launch-guarded; no junctions), its settings
  shared side: current.json store entries (+ the overlay's base variants), mods_off and test-overlay first, as the
               shared run's settings say
sha256 of every served file on both sides (own hashing with a small (path, size, mtime, ino) memo).

usage: VP_verify.py OVERLAY_NAME [SPEC]     -> JSON: checked, mismatches (sample), only_old, only_shared
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import pickle
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OVERLAYS = Path('D:/Games/Paldea/pc-agent-20261114/private/vp-overlays')
MEMO = Path('D:/Games/Paldea/temp/vp5/verify-sha.pkl')


def _long(p):
    p = os.path.abspath(str(p))
    return p if p.startswith('\\\\?\\') else '\\\\?\\' + p


def _order_key(order):
    pos = {m: i for i, m in enumerate(order)}
    return lambda m: (pos.get(m, 1 << 20), m)


def served(layers):
    """layers: [(name, romfs_dir)] already in host order. -> {path_casefold: file}. First layer with the file wins."""
    out = {}
    for _, romfs in layers:
        if not os.path.isdir(_long(romfs)):
            continue
        for dp, _, fns in os.walk(_long(romfs)):         # os.walk follows junctions (store/variants are plain dirs)
            for fn in fns:
                full = os.path.join(dp, fn)
                rel = os.path.relpath(full, _long(romfs)).replace(os.sep, '/').casefold()
                out.setdefault(rel, full)
    return out


def ordered(mods, order, off):
    names = [m for m in mods if not m.startswith(('.', '_')) and m not in off]
    return sorted(names, key=_order_key(order))


def _sha_all(paths):
    try:
        memo = pickle.loads(MEMO.read_bytes())
    except (OSError, EOFError, pickle.UnpicklingError):
        memo = {}

    def one(p):
        st = os.stat(p)
        k = (p.casefold(), st.st_size, st.st_mtime_ns, st.st_ino)
        if k in memo:
            return k, memo[k]
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            while b := f.read(1 << 22):
                h.update(b)
        return k, h.hexdigest()
    with ThreadPoolExecutor(16) as ex:
        res = list(ex.map(one, paths, chunksize=64))
    memo.update(res)
    MEMO.parent.mkdir(parents=True, exist_ok=True)
    MEMO.write_bytes(pickle.dumps(memo))
    return [s for _, s in res]


def settings_lists(text):
    get = {}
    for line in text.splitlines():
        if '=' in line:
            k, v = line.split('=', 1)
            get[k.strip()] = [x for x in v.strip().split('|') if x]
    return get.get('mods_order', []), get.get('mods_off', [])


def verify(name, spec=None):
    import VP_convert as C          # only for the launch-guarded old-path scratch of the spec's own command
    C.below_normal()
    with C.convert_lock():                              # VP round 10: one heavy scratch at a time, after tests
        return _verify(name, spec)


def _verify(name, spec=None):
    import VP_convert as C
    import VX_shared_build as VX
    t = time.time()
    o = json.loads((OVERLAYS / name / 'overlay.json').read_text(encoding='utf-8'))
    spec_path = Path(spec or o['spec'])
    sj = json.loads(spec_path.read_bytes())
    label = C._qa_label(sj)
    rep = {'name': name, 'spec': spec_path.as_posix(), 'label': label}
    if (C.QA / label).exists():                    # already ran: old-path scratch under a throwaway label (plan copy)
        alt = 'vpv-' + hashlib.sha1(label.encode()).hexdigest()[:6]
        plan = json.loads(Path(sj['command'][-1]).read_bytes())
        plan['label'] = alt
        rdir = C.OUT / 'verify'
        rdir.mkdir(parents=True, exist_ok=True)
        (rdir / f'{alt}.json').write_text(json.dumps(plan, indent=1), encoding='utf-8')
        sj = dict(sj, label=alt, command=sj['command'][:-1] + [(rdir / f'{alt}.json').as_posix()])
        spec_path = rdir / f'{alt}-spec.json'
        spec_path.write_text(json.dumps(sj, indent=1), encoding='utf-8')
        label = alt
        rep['verify_label'] = alt
    work = C.OUT / 'verify-work' / label
    C.wait_for_tests(why='before the verify scratch')
    try:
        res, mode, _ = C._scratch(spec_path, label, work, junction=False)
        if res.get('status') != 'captured':
            return dict(rep, ok=False, why=f'old-path scratch: {res.get("error") or res.get("status")}'[:300])
        mods_dir = C.QA / label / 'data' / 'mods'
        o_order, o_off = settings_lists(res['settings_text'])
        old_layers = [(m, mods_dir / m / 'romfs') for m in ordered(os.listdir(_long(mods_dir)), o_order, o_off)]
        old = served(old_layers)
        pin = json.loads((VX.ROOT / 'current.json').read_text(encoding='utf-8'))
        mods = dict(pin['mods'], **o.get('mod_overrides', {}))
        s_order = ['test-overlay'] + [m for m in pin.get('mods_order', []) if m != 'test-overlay']
        sh_layers = [(m, (OVERLAYS / name / 'romfs') if m == 'test-overlay' else Path(mods[m]) / 'romfs')
                     for m in ordered(['test-overlay', *mods], s_order, o.get('mods_off', []))]
        shared = served(sh_layers)
        keys = sorted(old.keys() & shared.keys())
        a = _sha_all([old[k] for k in keys])
        b = _sha_all([shared[k] for k in keys])
        mism = [k for k, x, y in zip(keys, a, b) if x != y]
        rep.update(ok=True, scratch_mode=mode, old_layers=[m for m, _ in old_layers], shared_layers=[m for m, _ in sh_layers],
                   checked=len(keys), mismatches=len(mism), mismatch_sample=mism[:6],
                   only_old=sorted(old.keys() - shared.keys())[:6], n_only_old=len(old.keys() - shared.keys()),
                   only_shared=sorted(shared.keys() - old.keys())[:6], n_only_shared=len(shared.keys() - old.keys()),
                   equal=not mism and old.keys() == shared.keys(), seconds=round(time.time() - t))
        return rep
    finally:
        C._remove_label(C.QA / label)


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    print(json.dumps(verify(*sys.argv[1:]), indent=1, default=str))
