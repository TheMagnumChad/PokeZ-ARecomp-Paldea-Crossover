"""XN round 40: first-hour variants of the character steps (XW request temp/xw/fixes/XN-first-hour.md). New file; the
builders run unchanged except that their pack loop sees only the tier's packs (XN_first_hour_packs.json, copied from
XW_first_hour_cast.py's scan; default tier first_hour_to_gate = opening, Cabo Poco, Poco Path, Los Platos, Mesagoza gate).
  XN_first_hour.py stage chars [--root DIR] [--tier T]   XN_char_fix_all over the tier -> xn-chars-first-03
  XN_first_hour.py stage metal [--root DIR] [--tier T]   XN_tone_metal metal over xn-chars-first-03 -> xn-metal-first-01
  XN_first_hour.py compare FIRST FULL                    every file of FIRST/romfs equals FULL/romfs (byte-compare)
  XN_first_hour.py w24 [--tier T] [--ws WS] (r41, LEAD SLOT: a conversion) W24_convert3 all --only <tier packs> with the
                                         w24-full-cast env and W24_C3_OUT=chars3g-first-01 -> private/w24/chars3g-first-01
  XN_first_hour.py compare-w24 [SUBSET] [FULL]   every tier pack of SUBSET equals FULL's (default chars3g-first-01 vs -full-02)
W24 set: XN_PLAYER_SET (default chars3g-full-02; XW's w24-first-cast subset chars3g-first-01 works the same).
mom / hair / bake touch only Mom (tr0880) or Nemona (tr0040, own bake set), both in every tier: they run as today
(XN_player_steps.py) with XN_CHARS_LAYER=xn-chars-first-03 and their output equals the full pass's.
"""
import json
import os
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import XN_player_steps as P  # noqa: E402

PRIVATE = P.PRIVATE
SET = os.environ.get('XN_PLAYER_SET', 'chars3g-full-02')
CHARS, METAL = 'xn-chars-first-03', 'xn-metal-first-01'
GLOB_CHARS = "sorted(src.glob('*/pack-manifest.json'))"
GLOB_METAL = "sorted(REL.glob('*/pack-manifest.json'))"


def keep(tier):
    return set(json.loads((HERE / 'XN_first_hour_packs.json').read_bytes())['tiers'][tier]['packs'])


def filtered(expr, names):
    return f"[__p for __p in {expr} if __p.parent.name in {sorted(names)!r}]"


def root_of(root):
    if root is not None:
        from XN_guard import scratch
        return scratch(root)
    import W6C_build as w
    if w.SV_SOURCE.game is None:
        raise SystemExit('fixture without --root would write the reference layers; give a scratch --root')
    return w.SV_SOURCE.workspace(PRIVATE)


def stage(step, root=None, tier='first_hour_to_gate'):
    root, names = root_of(root), keep(tier)
    root.mkdir(parents=True, exist_ok=True)
    packs = PRIVATE / 'w24' / SET
    missing = sorted(n for n in names if not (packs / n).is_dir())
    if missing:
        raise SystemExit(f'{packs} lacks tier packs: {missing[:5]}')
    if step == 'chars':
        src = (HERE / 'XN_char_fix_all.py').read_text(encoding='utf-8')
        if src.count(GLOB_CHARS) != 1:
            raise SystemExit('XN_char_fix_all pack loop changed')
        mod = types.ModuleType('XN_char_fix_all_first')
        mod.__file__ = str(HERE / 'XN_char_fix_all.py')
        exec(compile(src.replace(GLOB_CHARS, filtered(GLOB_CHARS, names)), mod.__file__, 'exec'), mod.__dict__)
        mod.PRIV = root
        mod.build(SET, CHARS)
        out = CHARS
    elif step == 'metal':
        P.run_main('XN_tone_metal.py', ['metal'], root, [
            ("REL, L3 = PRIV / 'w24/chars3g-rel-03', PRIV / 'xn-chars-all-03'",
             f"REL, L3 = Path(r'{packs}'), PRIV / '{CHARS}'"),
            ("PRIV / 'w24/cast.json'", f"Path(r'{PRIVATE}/w24/cast.json')"),
            ("PRIV / 'xn-metal-01'", f"PRIV / '{METAL}'"),
            ("'built_on': 'xn-chars-all-03'", f"'built_on': '{CHARS}'"),
            (GLOB_METAL, filtered(GLOB_METAL, names))])
        out = METAL
    else:
        raise SystemExit(__doc__)
    return {'step': step, 'tier': tier, 'packs': len(names), 'stage': str(root / out)}


def compare(first, full):
    a, b = Path(first) / 'romfs', Path(full) / 'romfs'
    files = [p.relative_to(a).as_posix() for p in a.rglob('*') if p.is_file()]
    missing = [r for r in files if not (b / r).is_file()]
    differ = [r for r in files if (b / r).is_file() and (a / r).read_bytes() != (b / r).read_bytes()]
    return {'first_files': len(files), 'full_files': sum(1 for p in b.rglob('*') if p.is_file()),
            'missing_in_full': missing[:5], 'missing_count': len(missing), 'differ': differ[:5],
            'differ_count': len(differ), 'identical_subset': not (missing or differ)}


W24_ENV = {'W24_C3_EXTRA': '1', 'W24_C3_REV': '04', 'W24_OS_SVFILL': '1', 'PYTHONIOENCODING': 'utf-8'}  # = w24-full-cast


def w24(tier='first_hour_to_gate', out='chars3g-first-01', ws=''):
    import re
    import subprocess
    names = sorted(keep(tier))
    regex = '^(' + '|'.join(re.escape(n) for n in names) + ')$'
    env = dict(os.environ, **W24_ENV, W24_C3_OUT=out)
    subprocess.run([sys.executable, '-B', str(HERE / 'W24_convert3.py'), 'all', '--only', regex] + (['--ws', ws] if ws else []),
                   cwd=HERE, env=env, check=True)   # r42: --ws needs XN_patches_r42/XN_w24_ws.patch applied
    return compare_w24(PRIVATE / 'w24' / ws / out, PRIVATE / 'w24' / ws / 'chars3g-full-02', tier)


def compare_w24(subset, full, tier='first_hour_to_gate'):
    subset, full = Path(subset), Path(full)
    res = {'packs': 0, 'files': 0, 'differ': [], 'missing': []}
    for name in sorted(keep(tier)):
        a, b = subset / name, full / name
        if not a.is_dir():
            res['missing'].append(name)
            continue
        res['packs'] += 1
        for p in a.rglob('*'):
            if p.is_file():
                res['files'] += 1
                q = b / p.relative_to(a)
                if not q.is_file() or q.read_bytes() != p.read_bytes():
                    res['differ'].append(p.relative_to(subset).as_posix())
    res['identical'] = not (res['differ'] or res['missing'])
    res['differ'] = res['differ'][:8]
    return res


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d  # noqa: E731
    if a[:1] == ['stage'] and a[1:2] and a[1] in ('chars', 'metal'):
        print(json.dumps(stage(a[1], opt('--root'), opt('--tier', 'first_hour_to_gate')), default=str))
    elif a[:1] == ['w24']:
        print(json.dumps(w24(opt('--tier', 'first_hour_to_gate'), ws=opt('--ws', ''))))
    elif a[:1] == ['compare-w24']:
        w = PRIVATE / 'w24'
        print(json.dumps(compare_w24(a[1] if len(a) > 1 else w / 'chars3g-first-01', a[2] if len(a) > 2 else w / 'chars3g-full-02')))
    elif a[:1] == ['compare'] and len(a) == 3:
        print(json.dumps(compare(a[1], a[2])))
    else:
        raise SystemExit(__doc__)
