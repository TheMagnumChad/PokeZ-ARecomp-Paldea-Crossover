"""XS: Star Barrage release mount for all five bases with the COUNTING rows as the only release path.
  * Segin (UT segin-01) gets XA_barrage_rows2 like bases 2-5: UT.mount (its result row = SET ACTIVE only), then
    XA2.apply on the composed map (menu 9740 -> ACTIVE, KO=0, cmd 108 [600, TIMER]; one kind-46 row per Segin yard
    spawner; kind-71 timeup) and XA2.register (TIMER flag, volatile TEMP_WORK_UT_SEGIN_KO).
  * Bases 2-5 through XS_bases_xa.mount_all (unchanged), i.e. XS_BARRAGE=xa.
  * The stand-in ("Bring it on!" sets ACTIVE + CLEAR = barrage won at once) is refused here: importing this module
    with XS_BARRAGE set to anything but 'xa' raises, and verify() refuses a menu row that writes RUSH_CLEAR or lacks 108.
  * Composer (XS_trigger_contract.md): provider(before, after) writes this layer's rows as a trigger provider
    (trigger-provider/trigger_map_t2.bin + base.bin), so the rows reach the composed map instead of a whole-map copy.

    python -B XS_barrage_release.py check        static: five bases' counting rows on stock + composed together
    mount_all(packaged, root=..., provided=False, **kw)   release/QA mount (W21 xs-bases step, after SL's mount)
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
if os.environ.setdefault('XS_BARRAGE', 'xa') != 'xa':
    raise SystemExit(f'XS_barrage_release: XS_BARRAGE={os.environ["XS_BARRAGE"]} refused; the release mounts the '
                     'counting barrage only (the stand-in counts the barrage as won at once)')
import XS_bases_xa as BX  # noqa: E402

UT, X2, XA2 = BX.UT, BX.X2, BX.XA2
SEGIN = {k: v for k, v in vars(UT).items() if k.isupper() and not callable(v)}   # UT's own (Segin) globals
BASES = ('segin',) + tuple(X2.BASES)
OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/xs-barrage-rows-01')


def segin():
    for k, v in SEGIN.items():
        setattr(UT, k, v)


def segin_spawners():
    segin()
    rec = json.loads(UT.long(UT.ROOT / UT.STAGE / 'manifest.json').read_bytes())
    _, objects = UT.yard_tables(rec['ut'], UT.AREA, starmobile=False)
    return [name for name, _ in objects]


def spawners(base):
    return segin_spawners() if base == 'segin' else [n for n, _, _ in X2.spawners(base)[0]]


def menu_id(base):
    if base == 'segin':
        segin()
    else:
        X2.use(base)
    return UT.MENU_BASE


def finish(romfs, base):
    """Counting rows + registrations for one base on a composed romfs (the mod UT.mount wrote)."""
    if base != 'segin':
        return BX.finish(romfs, base)
    import W25C_menu as menu
    import W6C_build as b
    romfs = Path(romfs)
    names = segin_spawners()
    trig = romfs / XA2.TRIGGER
    trig.write_bytes(XA2.apply(trig.read_bytes(), 'segin', names, menu.HOST, menu_id('segin')))
    flag, work = romfs / XA2.SYSTEM_FLAG, romfs / XA2.TEMP_WORK
    work_raw = work.read_bytes() if work.is_file() else b._za(XA2.TEMP_WORK)
    f, w = XA2.register(flag.read_bytes(), work_raw, 'segin')
    flag.write_bytes(f)
    work.write_bytes(w)
    return len(names)


def merge_timeup(raw):
    """ONE kind-71 (ATHLETIC_TIMEUP, no params) row for all bases: each base's XA2.apply appends its own row with the
    same identity, and whether Z-A runs every such row or only the first is unproven (first-match dispatch is what
    stock shows for talk rows). Branches are concatenated in base order; each is gated on its own TIMER/ACTIVE flags,
    so the one live attempt's branch runs."""
    import XS_trigger_compose as C
    import W6C_trigger as trigger
    rows = trigger.rows(raw)
    hits = [i for i, r in enumerate(rows) if r['kind'] == XA2.KIND_TIMEUP and not r['params']]
    if len(hits) < 2:
        return raw
    merged = dict(rows[hits[0]], branches=[b for i in hits for b in rows[i]['branches']])
    order = [('new', merged) if i == hits[0] else ('base', i) for i in range(len(rows)) if i not in hits[1:]]
    out = C.build(raw, order)
    if [r for r in trigger.rows(out) if r['kind'] == XA2.KIND_TIMEUP] != [merged]:
        raise ValueError('timeup merge readback')
    return out


def verify(raw, base, n_spawners):
    """The counting contract on a composed map: menu starts the timer and never writes CLEAR; one depletion row each."""
    import W25C_menu as menu
    import W6C_trigger as trigger
    rows = trigger.rows(raw)
    n = XA2.names(base)
    m = [r for r in rows if r['kind'] == XA2.KIND_MENU and r['params'] == [menu.HOST, str(menu_id(base))]]
    if len(m) != 1:
        raise ValueError(f'{base}: {len(m)} menu result rows')
    cmds = [c for b in m[0]['branches'] for g in b['cmds'] for c in g]
    if not any(c['code'] == XA2.TIMER for c in cmds):
        raise ValueError(f'{base}: menu row does not start the timer (108)')
    if any(c['code'] == XA2.SET_FLAG and c['params'][:1] == [n['clear']] for c in cmds):
        raise ValueError(f'{base}: menu row writes {n["clear"]} (stand-in barrage) - refused for release')
    up = [r for r in rows if r['kind'] == XA2.KIND_TIMEUP and not r['params']]
    if len(up) != 1 or not any(c['params'][:1] == [n['active']] for b in up[0]['branches'] for g in b['cmds'] for c in g):
        raise ValueError(f'{base}: expected one timeup row with the base branch, found {len(up)}')
    dep = sum(r['kind'] == XA2.KIND_DEPLETION and r['params'] and r['params'][0] in set(spawners(base)) for r in rows)
    if dep != n_spawners:
        raise ValueError(f'{base}: {dep} depletion rows for {n_spawners} yard spawners')
    return dict(base=base, menu=menu_id(base), depletion_rows=dep, timer=True, standin=False)


def mount_all(packaged, root=BX.X.ROOT, provided=False, **kw):
    import XS_event_provider as EP
    segin()
    home = Path(packaged) / 'mods' / ('ut' if kw.get('qa_area') else 'w5-wrlv') / 'romfs'
    out = {'segin': (EP.mount if provided else UT.mount)(packaged, UT.ROOT / UT.STAGE, **kw)}
    out['segin']['xa_rows'] = finish(home, 'segin')
    out.update(BX.mount_all(packaged, root, provided=provided, **kw))
    raw = merge_timeup((home / XA2.TRIGGER).read_bytes())
    (home / XA2.TRIGGER).write_bytes(raw)
    out['verify'] = [verify(raw, b, len(spawners(b))) for b in BASES]
    return out


def provider(before, after, out_dir):
    """Contract §2 sidecar: this layer's map and the map it was built on (the composer diffs them)."""
    d = Path(out_dir) / 'trigger-provider'
    d.mkdir(parents=True, exist_ok=True)
    (d / 'trigger_map_t2.bin').write_bytes(after)
    (d / 'base.bin').write_bytes(before)
    (d / 'provider.json').write_text(json.dumps({'provider': 'xs-barrage-rows', 'owner': 'XS', 'base': 'file:base.bin',
                                                 'table': XA2.TRIGGER, 'note': 'Star Barrage counting rows, five bases'},
                                                indent=1), encoding='utf-8')
    return d


def check():
    """Static: each base's counting rows on the stock map, then all five as providers composed over stock."""
    import W25C_menu as menu
    import W6C_trigger as trigger
    import XS_trigger_compose as C
    from unittest.mock import patch
    with patch.object(sys, 'argv', [sys.argv[0], '--stock', '--doubles', 'singles', '--tf7']):
        import W6T_trainers  # noqa: F401  (reads argv at import, as XA2.check does)
    stock = (trigger.BIN / 'trigger' / 'map' / 'trigger_map_t2.bin').read_bytes()
    res, acc = [], stock
    for base in BASES:                                      # as mount_all: one composed map, bases in order
        names = spawners(base)
        one = XA2.apply(stock, base, names, menu.HOST, menu_id(base))
        res.append(verify(one, base, len(names)))
        acc = XA2.apply(acc, base, names, menu.HOST, menu_id(base))
    layer = merge_timeup(acc)
    try:                                                    # the un-merged map is refused by the composer (kept as proof)
        C.compose(stock, [('five-bases-unmerged', acc, stock)])
        unmerged = 'accepted'
    except C.Refused as e:
        unmerged = f'refused: {e}'
    composed, rep = C.compose(stock, [('xs-barrage-rows', layer, stock)])
    rep['_out']['unmerged_timeup'] = unmerged
    for base in BASES:
        verify(composed, base, len(spawners(base)))
    return res, rep['_out']


if __name__ == '__main__':
    if sys.argv[1:] == ['check']:
        res, out = check()
        for r in res:
            print(json.dumps(r))
        print('composed five bases over stock:', json.dumps(out))
