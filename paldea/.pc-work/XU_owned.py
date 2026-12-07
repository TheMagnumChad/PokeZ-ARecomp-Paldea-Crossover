"""XU r43: owned-copy adapters (XW_house_owned pattern) for the first-area XU install steps. The original builders
(XU_terrain_col2, XU_template_col, XU_ball_rollout/XU_ball_attach) are imported and run unchanged; only their fixed
paths are rebound. Outputs go to the install's keyed folder W6C_build.SV_SOURCE.workspace({private}/xu)/<name>.

  terrain-first  tiles 04_01 05_01: refined terrain colliders (= xu-terrain-col-02) then the tiles' world-col part
                 scenes (= xu-world-col-03's p1_cwr0401/0501, VY template rows + world-end walls + signposts).
     rebinds  base blocks   E.STORE/T1.STORE (this PC: shared-build violet-station-assets) -> --base (the install's
                            w4-world romfs, as XA's steps pass it)
              ground scene  T2.winning (this PC: last VH_EXTRA layer of vhn-90h = private/vy-overlay) -> --vy-romfs
                            (the install's VY ground overlay), else --base
              VY data       TC.VY_TSV / TC.WALL_TSV / signposts (this PC: D:/Games/Paldea/temp/vy) -> --vy-data DIR
              wall tops     TC.TOPS (this PC: temp/xu/wall-tops.json) -> --vy-data/wall-tops.json if present
              outputs       private/xu-terrain-col-02, private/<name> -> keyed folder; TC.PRIV -> keyed folder (so
                            the world-col step finds its own terrain-col-02 blocks)
              XU_NO_DUP=1   (no this-PC collider index needed)
  ball-first     ball fix for the opening packs (Nemona tr4003, Mom tr4113, Clavell tr4009) from --packs ROMFS...
     rebinds  pack roots    R.roots (cgroup@9e7492fbac + this PC's current.json pins) -> --packs (the install's
                            ek5-opening romfs first); R.SCAN (this PC's scan) -> none
              stock pose    B.HOST_SKL / B.HOST_THROW (private/w24/za-root) -> the player's Z-A image (ZaMember)
              output        private/NAME -> keyed folder
  ball-rest      the same for every other converted pack under --packs (W24 cast, candidate layers once installable)

  XU_owned.py terrain-first [--base ROMFS ...] [--vy-romfs ROMFS] [--vy-data DIR] [--wall-tops JSON] [--out DIR]
                 (--base default: install_base() = {private}/claude2/w4-staging/p1_wrld W4V layers over the overlay)
  XU_owned.py ball-first|ball-rest --packs ROMFS [ROMFS ...] [--out DIR]
  XU_owned.py compare-terrain       this PC: builds terrain-first with the reference inputs into a scratch folder and
                                    hashes it against private/xu-terrain-col-02 + xu-world-col-03 (HEAVY: slot spec)
  XU_owned.py compare-ball          this PC: ball-first from ek5@c87b927395 vs a fresh reference build (light)
"""
import argparse, hashlib, json, os, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
os.environ.setdefault('XU_NO_DUP', '1')
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
SCRATCH = Path('D:/Games/Paldea/temp/xu/owned-scratch')
FIRST_TILES = ['04_01', '05_01']
OPENING = ('tr4003', 'tr4113', 'tr4009')


def keyed(sub='xu'):
    import W6C_build as w
    return w.SV_SOURCE.workspace(PRIVATE / sub)


# ------------------------------------------------------------------ terrain / world colliders, first area

class StackPath:
    """romfs member resolved over several roots (first root that has it wins), with the Path calls the builders use."""
    def __init__(self, roots, rel=''):
        self.roots, self.rel = roots, rel

    def __truediv__(self, rel):
        return StackPath(self.roots, f'{self.rel}/{rel}'.strip('/'))

    def _hit(self):
        return next((r / self.rel for r in self.roots if (r / self.rel).exists()), self.roots[-1] / self.rel)

    def read_bytes(self):
        return self._hit().read_bytes()

    def stat(self):
        return self._hit().stat()

    def exists(self):
        return self._hit().exists()

    def is_file(self):
        return self._hit().is_file()

    def glob(self, pat):
        seen = {}
        for r in self.roots:
            for f in (r / self.rel).glob(pat):
                seen.setdefault(f.name, f)
        return iter(sorted(seen.values(), key=lambda f: f.name))

    def __str__(self):
        return ';'.join(str(r) for r in self.roots) + f' :: {self.rel}'


def install_base(private=PRIVATE):
    """The install's W4 world romfs stack, top first: W4V layers (W4V_layers.LAYERS order, last wins) over w4-world's
    overlay. On this PC this stack reproduces shared-build violet-station-assets for the first-area members."""
    import W4V_layers as L
    st = Path(private) / 'claude2/w4-staging/p1_wrld'
    sub = 'files/mods/violet-station-assets/romfs'
    return [st / 'w4v' / l / sub for l in reversed(L.LAYERS)] + [st / 'overlay/mods/violet-station-assets/romfs']

def terrain_modules(base, vy_romfs, vy_data, out_root, wall_tops=None):
    import XU_collider_error as E
    import XU_terrain_col as T1
    import XU_terrain_col2 as T2
    import XU_template_col as TC
    base = StackPath([Path(b) for b in base]) if isinstance(base, (list, tuple)) else Path(base)
    E.STORE = T1.STORE = base
    if vy_romfs is not None:
        vy = Path(vy_romfs)
        T2.winning = lambda rel: vy / rel if (vy / rel).is_file() else base / rel
    if vy_data is not None:
        d = Path(vy_data)
        TC.VY_TSV, TC.WALL_TSV = d / 'template-collision-for-xu.tsv', d / 'world-end-walls.tsv'
        os.environ['XU_SIGNPOSTS'] = str(d / 'signposts-route.tsv')
        if (d / 'wall-tops.json').is_file():
            TC.TOPS = json.loads((d / 'wall-tops.json').read_text())
    if wall_tops is not None:                                # XU_wall_tops.py output for this install
        TC.TOPS = json.loads(Path(wall_tops).read_text())
    T2.PRIV = TC.PRIV = Path(out_root)
    return T1, T2, TC


def write_layer(out, name, files, source, rep):
    if out.exists():
        raise SystemExit(f'{out} exists; refusing')
    for k, v in files.items():
        (out / 'romfs' / k).parent.mkdir(parents=True, exist_ok=True)
        (out / 'romfs' / k).write_bytes(v)
    (out / f'{name}.json').write_text(json.dumps({'source': source, 'files': {
        k: {'bytes': len(v), 'sha256': hashlib.sha256(v).hexdigest()} for k, v in files.items()}}, indent=1))
    (out / 'report.json').write_text(json.dumps(rep, indent=1, default=str))


def terrain_first(base, vy_romfs=None, vy_data=None, out_root=None, wall_tops=None):
    out_root = Path(out_root or keyed())
    T1, T2, TC = terrain_modules(base, vy_romfs, vy_data, out_root, wall_tops)
    files, rep = {}, {}
    for t in FIRST_TILES:                                     # = XU_terrain_col2 'build 04_01 05_01' driver loop
        f, st, aft, bef, keep = T2.build_tile(t)
        attributed, used = T1.xa_attrs(f)
        f.update(attributed)
        st['xa_attrs_on_new_blocks'] = used
        files.update(f)
        rep[t] = st
    write_layer(out_root / 'xu-terrain-col-02', 'xu-terrain-col-02', files, 'XU_terrain_col2.py via XU_owned (walkable '
                '2 cm / all 10 cm, replaced chunks dropped from VY ground scene, XA v2 terrain attrs)', rep)
    files, rep = {}, {}
    for t in FIRST_TILES:                                     # = XU_template_col 'build-vy' driver loop
        f, rep[t] = TC.build_tile(t, vy=True)
        files.update(f)
    rep['_duplicates_skipped'] = TC.DUPS
    write_layer(out_root / 'xu-world-col-first', 'xu-world-col-first', files, 'XU_template_col.py via XU_owned (SV '
                'template/reference placements, collision in template frame)', rep)
    return out_root


# ------------------------------------------------------------------ ball fix

class ZaMember:
    def __init__(self, rel):
        self.rel = rel

    def read_bytes(self):
        from W4_streaming_tree import ZA, resolve, _Budget
        body = resolve(ZA, [self.rel], _Budget())[self.rel]
        if not body:
            raise ValueError(f'Z-A member missing: {self.rel}')
        return bytes(body)


def ball(name, packs, only=None, exclude=None, out_root=None, stock_from_za=True):
    import XU_ball_attach as B
    import XU_ball_rollout as R
    roots = []
    for p in map(Path, packs):            # a romfs root, or a parent of per-character folders (W24: <char>/romfs)
        roots += [p] if (p / 'ik_chara').is_dir() else sorted(p.glob('*/romfs'))
    R.roots = lambda: roots
    empty = SCRATCH / 'empty-scan.tsv'
    empty.parent.mkdir(parents=True, exist_ok=True)
    empty.write_text('pack\tright_attach_keyed\tclip\n', encoding='utf-8')
    R.SCAN = empty
    if stock_from_za:
        B.HOST_SKL = ZaMember('ik_chara/model_uq/tr0007_00_friend_f/tr0007_00.trskl')
        B.HOST_THROW = ZaMember('ik_chara/motion_uq/tr0007_00_friend_f/tr0007_00_01020_ballthrow01.tranm')
    B.PRIV = Path(out_root or keyed())
    if only or exclude:
        full = R.packs
        R.packs = lambda: [p for p in full() if (not only or p[0][:6] in only) and not (exclude and p[0][:6] in exclude)]
    return R.run(name)


# ------------------------------------------------------------------ reference comparisons (this PC)

def tree(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file()}


def compare_terrain():
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH)
    out = terrain_first(install_base(), PRIVATE / 'vy-overlay/romfs', Path('D:/Games/Paldea/temp/vy'), SCRATCH)
    res = {'base_used': 'install_base() (W4V layers over w4-world overlay), not the shared-build store'}
    for mine, ref, prefix in (('xu-terrain-col-02', 'xu-terrain-col-02', ''),
                              ('xu-world-col-first', 'xu-world-col-03', None)):
        a = tree(out / mine / 'romfs')
        b = tree(PRIVATE / ref / 'romfs')
        if prefix is None:                                   # world-col-03 covers many tiles: compare ours only
            b = {k: v for k, v in b.items() if k in a}
        diff = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
        res[mine] = {'files': len(a), 'reference': ref, 'identical': not diff, 'differing': diff[:8]}
    print(json.dumps(res, indent=1))
    return 0 if all(v.get('identical', True) for v in res.values() if isinstance(v, dict)) else 1


def compare_ball():
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH)
    ek5 = Path('D:/Games/Paldea/shared-build/store/ek5@c87b927395/romfs')
    ball('ball-owned', [ek5], only=OPENING, out_root=SCRATCH, stock_from_za=True)
    import importlib, XU_ball_attach as B, XU_ball_rollout as R
    importlib.reload(B); importlib.reload(R)                 # reference: this PC's dev extract of tr0007
    R.roots = lambda: [ek5]
    R.SCAN = SCRATCH / 'empty-scan.tsv'
    B.PRIV = SCRATCH
    full = R.packs
    R.packs = lambda: [p for p in full() if p[0][:6] in OPENING]
    R.run('ball-ref')
    a, b = tree(SCRATCH / 'ball-owned' / 'romfs'), tree(SCRATCH / 'ball-ref' / 'romfs')
    res = {'files': len(a), 'identical': a == b, 'differing': sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))[:5]}
    print(json.dumps(res))
    shutil.rmtree(SCRATCH, ignore_errors=True)
    return 0 if res['identical'] else 1


if __name__ == '__main__':
    ap = argparse.ArgumentParser(usage=__doc__)
    ap.add_argument('mode', choices=['terrain-first', 'ball-first', 'ball-rest', 'compare-terrain', 'compare-ball'])
    ap.add_argument('--base', nargs='+'); ap.add_argument('--vy-romfs'); ap.add_argument('--vy-data'); ap.add_argument('--out')
    ap.add_argument('--packs', nargs='+'); ap.add_argument('--wall-tops')
    a = ap.parse_args()
    if a.mode == 'terrain-first':
        print(terrain_first(a.base or install_base(), a.vy_romfs, a.vy_data, a.out, a.wall_tops))
    elif a.mode in ('ball-first', 'ball-rest'):
        if not a.packs:
            raise SystemExit('--packs ROMFS ... is required')
        first = a.mode == 'ball-first'
        raise SystemExit(ball('xu-ball-attach-first' if first else 'xu-ball-attach-rest', a.packs,
                              only=OPENING if first else None, exclude=None if first else OPENING, out_root=a.out))
    elif a.mode == 'compare-terrain':
        raise SystemExit(compare_terrain())
    else:
        raise SystemExit(compare_ball())
