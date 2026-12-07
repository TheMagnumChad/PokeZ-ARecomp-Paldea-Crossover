"""XN round 39: owned-copy install step for the UK d060 demo stage (UK/stage/uk-demo-01) that UK_open (xn-open-uk) reads.
New file; UK_demo.py unchanged, only its private folder (and W24 pack folder) rebound, as XW_opening_owned does.
  XN_uk_demo_owned.py stage [--root DIR] [--w24 DIR] [--su-temp DIR [--refs JSON]]   (r40: --su-temp = no temp caches)   build <root>/UK/stage/uk-demo-01 (default root SV_SOURCE.workspace(private))
  XN_uk_demo_owned.py compare DIR                      byte-compare DIR/UK/stage/uk-demo-01 against the staged copy
Inputs besides the two games: private/w24/chars3g-full-02 (w24-full-cast) and two TEMP caches the generator reads:
D:/Games/Paldea/temp/su/za-vocab.json (SU_demo.za_vocab) and D:/Games/Paldea/temp/sa/za_main_slash.txt (SU_demo.gather_za).
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
STAGED = PRIVATE / 'UK/stage/uk-demo-01'


def stage(root=None, w24=None, su_temp=None, refs=None):
    if root is not None:                                 # r40: test builds only under temp/xn
        from XN_guard import scratch
        root = scratch(root)
    import UK_demo as D
    import W6C_build as w
    if root is None and w.SV_SOURCE.game is None:
        raise SystemExit('fixture without --root would write the staged copy; give a scratch --root')
    base = Path(root) if root else w.SV_SOURCE.workspace(PRIVATE)
    D.PRIVATE = base / 'UK'
    if w24:
        D.W24 = Path(w24)
    if su_temp:
        use_refs(D, Path(su_temp), Path(refs) if refs else HERE / 'XN_za_demo_refs.json')
    out, rep = D.build(D.LABEL)
    return {'stage': str(out), 'frames': rep['timeline']['frames'], 'files': len(D.load(D.LABEL)), 'check': D.check(D.LABEL)}


def use_refs(D, su_temp, refs):
    """r40: no temp caches. SU.TEMP -> su_temp (za-vocab.json rebuilt there from the player's Z-A over the authored
    trtml list; the archive cache lands there too); registered command names and d040/d050 event names from refs."""
    import json as _j
    SU = D.SU
    r = _j.loads(Path(refs).read_bytes())
    su_temp.mkdir(parents=True, exist_ok=True)
    SU.TEMP = su_temp
    lst = su_temp / 'za-trtml.txt'
    if not lst.exists():
        lst.write_text(chr(10).join(r['trtml']))
    stock = SU.gather_za

    def gather():
        import W4_scene_write as W
        out = {}
        with SU._game('za') as g:
            out['tl'] = {p: SU.parse_tl(g.read(p)) for p in SU.ZA_TL_DONORS}
            scn = W.parse(g.read(SU.ZA_SCRIPT_DONOR[0]))
            obj = next(o for o in scn['objects'] if SU.ZA_SCRIPT_DONOR[1].encode() in o['payload'])
            out['script'] = next(c['payload'] for c in obj['children'] if c['type'] == 'trinity_ScriptComponent')
            out['bank'] = None
        out['vocab'] = SU.za_vocab()['vocab']
        out['registered'] = set(r['registered'])
        return out
    assert stock.__code__.co_names.count('ZA_TL_DONORS') == 1, 'SU_demo.gather_za changed'
    SU.gather_za = gather
    D.su_events = lambda: list(r['su_events'])


def compare(root):
    new = Path(root) / 'UK/stage/uk-demo-01'
    res = {}
    for name in ('manifest.json', 'report.json'):
        res[name] = (new / name).read_bytes() == (STAGED / name).read_bytes()
    a = {p.relative_to(new / 'romfs').as_posix() for p in (new / 'romfs').rglob('*') if p.is_file()}
    b = {p.relative_to(STAGED / 'romfs').as_posix() for p in (STAGED / 'romfs').rglob('*') if p.is_file()}
    diff = sorted(r for r in a & b if (new / 'romfs' / r).read_bytes() != (STAGED / 'romfs' / r).read_bytes())
    res.update(files=[len(a), len(b)], only_new=sorted(a - b)[:5], only_staged=sorted(b - a)[:5], differ=diff[:8],
               differ_count=len(diff), staged_manifest_sha256=hashlib.sha256((STAGED / 'manifest.json').read_bytes()).hexdigest())
    res['identical'] = not (diff or a ^ b) and res['manifest.json']
    return res


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k: a[a.index(k) + 1] if k in a else None  # noqa: E731
    if a[:1] == ['stage']:
        print(json.dumps(stage(opt('--root'), opt('--w24'), opt('--su-temp'), opt('--refs')), default=str))
    elif a[:1] == ['compare'] and len(a) == 2:
        print(json.dumps(compare(a[1])))
    else:
        raise SystemExit(__doc__)
