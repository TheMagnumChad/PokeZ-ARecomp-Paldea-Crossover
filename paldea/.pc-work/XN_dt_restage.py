"""XN round 26 (lead runs it): re-stage DT town NPCs ONCE on the pieces set, under fresh release names. Needs
XN_patches/DT_town_npcs_v3.patch applied (and W24_pieces.patch, else the pieces keys are installed here directly).
Nothing existing is edited: DT3_settlements.label / DY_city_people.RELEASE / DY_mesagoza.STAGE are rebound in this
process only, so the sealed a01/a02/city-02 releases stay as they are and every write goes to a new name.

    XN_dt_restage.py towns [town ...]   DT3 stage + fixture per town -> chatgpt/DT/dt-<town>-<SFX> (default: all 21)
    XN_dt_restage.py city               Mesagoza residents -> chatgpt/DT/dt-mesagoza-city-<SFX>
    XN_dt_restage.py union              DT3 'combined' over the fresh towns -> chatgpt/DT/dt-combined-<SFX> + fixture
    XN_dt_restage.py dy                 DY_mesagoza stage on the fresh city release -> chatgpt/DY/city-<SFX>
    XN_dt_restage.py table              placement -> SV pick -> key -> template -> pieces vs default (fresh releases)
Env: XN_DT_SFX (default xp1), DT_W24_SET (default chars3g-xnpc-01)."""
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SFX = os.environ.get('XN_DT_SFX', 'xp1')
os.environ.setdefault('DT_W24_SET', 'chars3g-xnpc-01')
os.environ.setdefault('W24_C3_EXTRA', '1')
os.environ['W24_C3_PIECES'] = '1'
os.environ.setdefault('W24_C3_HATS', '1')     # round 27: same keys/ids as pieces (dry diff); rows carry the hair cut
if 'DT_W24_SET' not in (HERE / 'DT_town_npcs.py').read_text(encoding='utf-8'):
    raise SystemExit('apply XN_patches/DT_town_npcs_v3.patch first (python .pc-work/XN_patches/apply.py)')
import DT_town_npcs as dt  # noqa: E402  (patched: imports W24_convert3 from DT_W24_SET)
import XN_pieces  # noqa: E402
if not getattr(dt.cast, '_XN_PIECES', False):
    XN_pieces.install(dt.cast)
import DT3_settlements as D3  # noqa: E402

D3.label = lambda town: f'dt-{town}-{SFX}'
CITY_REL = f'dt-mesagoza-city-{SFX}'


def _timed(name, fn, *a):
    t = time.time()
    r = fn(*a)
    print(name, f'{time.time() - t:.0f}s', r if not isinstance(r, dict) else len(r), flush=True)
    return r


def towns(names):
    for town in names or D3.TOWNS:
        rel = D3.label(town)
        if not dt.release_dir(rel).exists():
            _timed(f'stage {rel}', D3.stage, town, rel)
        _timed(f'fixture {rel}', D3.fixture, town, rel)


def city():
    import DY_city_people as people
    people.RELEASE = CITY_REL
    _timed(f'stage {CITY_REL}', people.stage_people)


def union():
    rel = f'dt-combined-{SFX}'
    if not dt.release_dir(rel).exists():
        _timed(f'stage {rel}', D3.stage, 'combined', rel)
    _timed(f'fixture {rel}', D3.fixture, 'combined', rel)


def dy():
    import DY_city_people as people
    import DY_mesagoza as DY
    people.RELEASE = CITY_REL
    DY.STAGE = DY.BASE / f'city-{SFX}'
    r = _timed(f'stage {DY.STAGE.name}', DY.stage)
    print(json.dumps(dict(files=len(r['files']), window=r['window'], rooms=len(r['rooms']))))


def table():
    import collections
    C3 = dt.cast
    ks = C3.keys()
    tid = {k: r['template_id'] for k, r in ks.items()}
    out = ['release\ttown\tplacement\tSV pick\tkey\ttemplate\tpack\tpieces vs default (+shown -hidden)']
    c = collections.Counter()
    for rel in (f'dt-combined-{SFX}', CITY_REL):
        for r in json.loads((dt.release_dir(rel) / 'placements.json').read_text(encoding='utf-8')):
            mp = C3.ROOT / r['key'] / 'pack-manifest.json'
            man = json.loads(mp.read_text(encoding='utf-8')) if mp.is_file() else {}
            pieces = man.get('xn_pieces', {}).get('pieces', [])
            c[(rel, r['town'] if rel != CITY_REL else 'c01', 'pack' if man else 'NO PACK', 'pieces' if pieces else '-')] += 1
            out.append(f"{rel}\t{r['town']}\t{r['id']}\t{r['appearance']}\t{r['key']}\t{tid.get(r['key'], '-')}\t"
                       f"{bool(man)}\t{' '.join(('+' if on else '-') + m for m, on in pieces) or '-'}")
    p = Path(f'D:/Games/Paldea/temp/xn/dt-restage-{SFX}.tsv')
    p.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(p.as_posix(), len(out) - 1)
    for k in sorted(c, key=str):
        if k[1] in ('t01', 't02', 'c01') or 'NO PACK' in k:
            print(k, c[k])


if __name__ == '__main__':
    mode, *args = sys.argv[1:]
    {'towns': lambda: towns(args), 'city': city, 'union': union, 'dy': dy, 'table': table}[mode]()
