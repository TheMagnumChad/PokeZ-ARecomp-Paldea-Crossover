"""XN round 28: the XN_pieces_run.md chain as queue slot jobs (lead queues the XN_slot-*-spec.json files, in order).
Every step: log D:/Games/Paldea/temp/xn/slot/<step>.log (appended, timestamped), exit 1 on its own check, safe to
re-queue after a kill (finished work is skipped or re-verified; a half-written output of a fresh XN name is removed).

    XN_slot.py patches            step 0: apply the 3 XN patches once (backups first), compile
    XN_slot.py convert hats [--final]   step 1: hats converter rebuild, 28-min budget per batch (env from the spec)
    XN_slot.py convert rz [--final]     step 2: RZ face bake of the 18 hat-class bases
    XN_slot.py pack               steps 3-6: rel03 + all-03 layer (+audit) + assemble + pieces/hats stage + verify
    XN_slot.py towns <town...>|city|union|dytable      step 7 (XN_dt_restage, -xp1 names)
    XN_slot.py route              step 8: route-02 stage + check + table
Resume (convert): W24_convert3 counts a key done when its pack-manifest.json exists with the current VERSION;
stage() writes that manifest last and wipes a half-built pack dir before rebuilding, so a killed key is redone."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
W24 = PRIV / 'w24'
SLOT = Path('D:/Games/Paldea/temp/xn/slot')
PY = sys.executable
BUDGET = 28 * 60          # stop starting keys after this; the longest key seen is ~1 min, spec timeout 40 min
HAT_RE = r'^tr06(2|3|4|5|6|7|8|9)\d_'
RZ_BASES = ('tr0620_01_03 tr0630_00_01 tr0630_00_02 tr0640_00_00 tr0640_01_01 tr0640_01_02 tr0641_00_01 '
            'tr0650_00_00 tr0650_01_02 tr0660_01_00 tr0670_01_01 tr0670_10_03 tr0680_00_00 tr0680_00_01 '
            'tr0690_00_01 tr0690_00_02 tr0691_00_00 tr0692_10_03').split()
RZ_RE = r'^tr06\d\d_[a-z]+-(' + '|'.join(RZ_BASES) + r')$'
# r30: the 7 base keys behind SV's 8 half-sit town placements ride the hats rebuild (sit02_loop <- SV halfsit01_loop,
# W24_C3_HALFSIT in XN_pieces.install); their race packs carry no clips, so only the bases are rebuilt. None is in RZ.
HALF_BASES = ('tr0800_middlem-tr0800_01_01 tr0800_middlem-tr0800_01_02 tr0810_middlef-tr0810_00_00 '
              'tr0860_hunkm-tr0860_00_01 tr0860_hunkm-tr0860_01_01 tr0870_hunkf-tr0870_01_01 '
              'tr0870_hunkf-tr0870_01_03').split()
HALF_RE = r'^(' + '|'.join(HALF_BASES) + r')$'
N_SET = 168 + len(HALF_BASES)
CONVERT = {'hats': dict(out='chars3g-xnh-01', only=HAT_RE + '|' + HALF_RE, want=N_SET, extra={}),
           'rz': dict(out='chars3g-xnh-rz-01', only=RZ_RE, want=18,
                      extra={'W24_C3_GRAPH': 'own', 'W24_OS_SVFACE': 'bake'})}
ENV = {'W24_C3_REV': '04', 'W24_C3_EXTRA': '1', 'W24_OS_SVFILL': '1', 'W24_C3_PIECES': '1', 'W24_C3_HATS': '1',
       'W24_C3_HALFSIT': '1'}


def half_check(root):
    """Each rebuilt half-sit base differs from full-02 only in sit02_loop clip files (+ .trmmt/.trmtr if pieces)."""
    bad = []
    for k in HALF_BASES:
        a = json.loads((W24 / 'chars3g-full-02' / k / 'pack-manifest.json').read_text(encoding='utf-8'))['files']
        b = json.loads((root / k / 'pack-manifest.json').read_text(encoding='utf-8'))['files']
        diff = sorted(r for r in set(a) | set(b) if a.get(r, {}).get('sha256') != b.get(r, {}).get('sha256'))
        if not any('sit02_loop' in r for r in diff):
            bad.append(f'{k}: sit02_loop unchanged')
        bad += [f'{k}: {r}' for r in diff if 'sit02_loop' not in r and not r.endswith(('.trmmt',))]
    return bad
_log = None


def log(*a):
    line = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a)
    print(line, flush=True)
    with open(_log, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def fail(msg):
    log('FAIL', msg)
    raise SystemExit(1)


def need(cond, msg):
    if not cond:
        fail(msg)


# ------------------------------------------------------------------ step 0
def patches():
    root = HERE.parent
    back = SLOT / 'backup'
    xu = HERE / 'XU_patches' / 'DT_town_npcs.patch'   # r30 (lead): XU heights in the same town stage; no env switch
    for p in [xu] + sorted((HERE / 'XN_patches').glob('*.patch')):
        git = ['git', '-c', 'protocol.allow=never', 'apply', '--ignore-whitespace']
        env = dict(os.environ, GIT_NO_LAZY_FETCH='1')
        if subprocess.run(git + ['--reverse', '--check', str(p)], cwd=root, env=env, capture_output=True).returncode == 0:
            log(p.name, 'already applied')
            continue
        r = subprocess.run(git + ['--check', str(p)], cwd=root, env=env, capture_output=True, text=True)
        need(r.returncode == 0, f'{p.name} does not apply: {r.stderr.strip()[:300]}')
        for f in sorted(set(re.findall(r'^\+\+\+ b/(\S+)', p.read_text(encoding='utf-8'), re.M))):
            dst = back / p.stem / f
            if not dst.exists():                         # first copy only: never overwrite the pre-patch original
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(root / f, dst)
                log('backup', f, '->', dst.as_posix())
        r = subprocess.run(git + [str(p)], cwd=root, env=env, capture_output=True, text=True)
        need(r.returncode == 0, f'{p.name} apply failed: {r.stderr.strip()[:300]}')
        log(p.name, 'applied')
    files = [str(HERE / f) for f in ('W24_convert3.py', 'W24_race.py', 'DT_town_npcs.py')]
    r = subprocess.run([PY, '-m', 'py_compile'] + files, capture_output=True, text=True)
    need(r.returncode == 0, 'compile: ' + r.stderr[:300])
    need('XN_pieces.install' in (HERE / 'W24_convert3.py').read_text(encoding='utf-8'), 'pieces hook missing')
    dt_src = (HERE / 'DT_town_npcs.py').read_text(encoding='utf-8')
    for mark, what in (('DT_W24_SET', 'DT v3'), ('DT_SV_IDLE', 'DT idles'), ('XU_ground', 'XU heights')):
        need(mark in dt_src, f'{what} patch missing')
    need(Path('D:/Games/Paldea/temp/xu/col-index-v2.json').is_file(), 'XU collider index missing (XU_npc_heights4.py index)')
    log('patches OK')


# ------------------------------------------------------------------ steps 1-2
def convert(kind, final):
    c = CONVERT[kind]
    want_env = dict(ENV, W24_C3_OUT=c['out'], **c['extra'])
    bad_env = {k: os.environ.get(k) for k, v in want_env.items() if os.environ.get(k) != v}
    need(not bad_env, f'spec env differs from the run sheet: {bad_env}')
    need('XN_pieces.install' in (HERE / 'W24_convert3.py').read_text(encoding='utf-8'), 'run XN_slot-00 first')
    import W24_convert3 as C3
    need(getattr(C3, '_XN_PIECES', False), 'pieces/hats hook did not install')
    ks = C3.keys()
    order = [k for k in ks if not ks[k]['base']] + [k for k in ks if ks[k]['base']]     # bases before races
    todo = [k for k in order if re.search(c['only'], k)]
    need(len(todo) == c['want'], f'{len(todo)} keys match, want {c["want"]}')
    built = lambda k: (C3.ROOT / k / 'pack-manifest.json').is_file() and json.loads(  # noqa: E731
        (C3.ROOT / k / 'pack-manifest.json').read_text(encoding='utf-8')).get('version') == C3.VERSION
    t0, errors, n = time.time(), [], 0
    for k in todo:
        if built(k):
            continue
        if time.time() - t0 > BUDGET:
            log('budget reached; re-queue to continue')
            break
        t = time.time()
        try:
            C3.stage(k)
            n += 1
            log(k, f'{time.time() - t:.0f}s')
        except Exception as e:   # noqa: BLE001  (logged, and the step fails below)
            errors.append(k)
            log(k, 'ERROR', repr(e)[:300])
    left = [k for k in todo if not built(k)]
    log(kind, 'built this run', n, '| remaining', len(left), '| errors', errors)
    need(not errors, f'{len(errors)} keys failed: {errors[:5]}')
    if final:
        need(not left, f'{len(left)} keys not built yet: re-queue this spec')
        if kind == 'hats':
            import XN_hats
            need(XN_hats.check(), 'XN_hats.check failed')
            hb = half_check(W24 / c['out'])
            need(not hb, f'half-sit bases changed beyond sit02_loop: {hb[:4]}')
        log(kind, 'complete', c['want'], 'packs in', c['out'])


# ------------------------------------------------------------------ steps 3-6
def pack():
    import XN_hats as H
    need(len(list((W24 / H.FULL).glob('*/pack-manifest.json'))) == N_SET, f'{H.FULL} incomplete: run step 1')
    need(len(list((W24 / H.RZ).glob('*/pack-manifest.json'))) == 18, f'{H.RZ} incomplete: run step 2')
    import TD_rel03 as TD                               # rel-03 rules, sets rebound in this process only
    TD.FULL, TD.RZ, TD.DST, TD.OUT = W24 / H.FULL, W24 / H.RZ, W24 / H.REL, H.REL
    for tmp in (W24 / H.REL).glob('*.tmp'):            # a killed build_one leaves <key>.tmp; it is redone
        shutil.rmtree(tmp)
    TD.build()
    need(TD.verify(), 'TD verify failed')
    log('rel03 OK', H.REL)
    import XN_char_fix_all as FX
    layer = PRIV / H.LAYER
    if not (layer / f'{H.LAYER}.json').is_file() and layer.exists():
        shutil.rmtree(layer)                           # half-written fresh layer from a killed run
    if not layer.exists():
        FX.build(H.REL, H.LAYER)
    need(FX.audit(H.LAYER), 'all-03 audit failed')
    log('all-03 layer OK', H.LAYER)
    fin = W24 / H.FINAL
    if not (fin / 'xn-assembled.ok').is_file():
        if fin.exists():
            shutil.rmtree(fin)
        H.assemble()
        (fin / 'xn-assembled.ok').write_text(time.strftime('%F %T'), encoding='utf-8')
    need(len(list(fin.glob('*/pack-manifest.json'))) == N_SET, f'{H.FINAL}: want {N_SET} packs')
    log('assemble OK', H.FINAL)
    import XN_pieces as XP
    dst = W24 / 'chars3g-xnpc-01'
    if not (dst / 'xn-stage.ok').is_file():
        for d in [m.parent for m in dst.glob('*/pack-manifest.json')] + [d for d in dst.glob('*') if d.is_dir()]:
            if d.exists():
                shutil.rmtree(d)                       # partial stage of this fresh set (keys.json cache kept)
        XP.cmd_stage('chars3g-xna3full-01', 'chars3g-xnpc-01', hats=H.FINAL)
        need(XP.cmd_verify('chars3g-xnpc-01'), 'XN_pieces verify failed')
        (dst / 'xn-stage.ok').write_text(time.strftime('%F %T'), encoding='utf-8')
    else:
        need(XP.cmd_verify('chars3g-xnpc-01'), 'XN_pieces verify failed')
    need(len(list(dst.glob('*/pack-manifest.json'))) == 1013, 'chars3g-xnpc-01: want 1013 packs')
    log('pieces + hats stage OK chars3g-xnpc-01')


# ------------------------------------------------------------------ step 7
def dt(mode, args):
    import XN_dt_restage as R
    if mode == 'towns':
        need(args, 'name the towns')
        for t in args:
            need(t in R.D3.TOWNS, f'unknown town {t}')
        R.towns(args)                                  # stage is atomic (temp dir + rename); fixture asserts
    elif mode == 'city':
        R.city()
    elif mode == 'union':
        missing = [t for t in R.D3.TOWNS if not R.dt.release_dir(R.D3.label(t)).exists()]
        need(not missing, f'towns not staged yet: {missing}')
        R.union()
    elif mode == 'dytable':
        import DY_mesagoza as DY
        st = DY.BASE / f'city-{R.SFX}'
        if st.exists():
            try:
                DY.STAGE = st
                DY.check()
            except Exception as e:  # noqa: BLE001
                aside = st.with_name(st.name + time.strftime('-killed-%H%M%S'))
                log('partial', st.name, repr(e)[:200], '-> moved aside to', aside.name)
                st.rename(aside)
        R.dy()
        R.table()
        tsv = Path(f'D:/Games/Paldea/temp/xn/dt-restage-{R.SFX}.tsv').read_text(encoding='utf-8').splitlines()[1:]
        nopack = [r for r in tsv if r.split('\t')[6] != 'True']
        need(tsv and not nopack, f'{len(nopack)} placements without a pack: {nopack[:3]}')
    log('dt', mode, ' '.join(args), 'OK')


# ------------------------------------------------------------------ step 8
def route():
    import XN_variants_route as V
    need(V.SET.name == 'chars3g-xnpc-01' and V.NAME == 'xn-generic-variants-route-02', 'spec env: XN_SET / XN_ROUTE')
    import W24_sv_overlay as O
    out = O.OUT / V.NAME
    if out.exists() and not (out / 'sv-manifest.json').is_file():
        shutil.rmtree(out)                             # killed mid-write (manifest is written last)
    if not out.exists():
        V.build()
    m = json.loads((out / 'sv-manifest.json').read_text(encoding='utf-8'))
    r = O.check(V.NAME)
    log('check', str(r)[:300])
    need(not r['mismatched'] and r['base_unchanged'], 'sv stage check failed (changed file or base)')
    V.table()
    rows = Path('D:/Games/Paldea/temp/xn/route-variants-02.tsv').read_text(encoding='utf-8').splitlines()[1:]
    nopack = [x for x in rows if x.split('\t')[5] != 'True']
    log('npcs', len(m['npcs']), 'sv-picked', len(m['sv_picked']), 'unconverted', len(m['unconverted']))
    need((len(m['npcs']), len(m['sv_picked'])) == (274, 264), 'want 274 npcs / 264 SV picks (route-01 numbers)')
    need(not nopack, f'{len(nopack)} trainers without a pack')
    log('route OK', V.NAME)


if __name__ == '__main__':
    SLOT.mkdir(parents=True, exist_ok=True)
    step = sys.argv[1]
    _log = SLOT / f"{'-'.join([step] + [a for a in sys.argv[2:3] if not a.startswith('--')])}.log"
    log('start', ' '.join(sys.argv[1:]))
    if step == 'patches':
        patches()
    elif step == 'convert':
        convert(sys.argv[2], '--final' in sys.argv)
    elif step == 'pack':
        pack()
    elif step in ('towns', 'city', 'union', 'dytable'):
        dt(step, sys.argv[2:])
    elif step == 'route':
        route()
    else:
        fail(f'unknown step {step}')
    log('done', step)
