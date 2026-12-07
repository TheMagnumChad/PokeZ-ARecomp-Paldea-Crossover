"""XS bases 2-5 with the navmesh helper's per-base Star Barrage (XA_barrage_rows2), replacing XS_bases2.mount_xa's
XA.names override. After UT.mount for a base: XA2.apply on the composed map trigger (menu result -> ACTIVE, KO=0,
cmd 108; one kind-46 row per yard spawner; kind-71 timeup), and XA2.register on system_flag (FEVT_UT_<BASE>_RUSH_TIMER)
+ temp_work (volatile TEMP_WORK_UT_<BASE>_KO), both written into the mod UT mounted into.
UT runs with the 'host' result row (SET ACTIVE only) and XS_bases2 without its xa TIMER flag, so the timer flag is
registered once (by XA2.register). The stand-in (XS_BARRAGE=standin) stays selectable through XS_bases2 unchanged.

    mount_all(packaged, root=..., provided=False, **kw)   provided=True: XS_event_provider.mount (contract rule 1)
    python -B XS_bases_xa.py check [overlay_romfs ...]     apply+register on composed overlays (default: rel-dry keeps)
"""
import sys
from pathlib import Path

import XA_barrage_rows2 as XA2
import XS_bases2 as X2

UT, X = X2.UT, X2.X


def finish(romfs, base):
    """XA rows + registrations on one composed romfs (the mod UT.mount wrote); returns counts."""
    import W25C_menu as menu
    import W6C_build as b
    romfs = Path(romfs)
    names = [n for n, _, _ in X2.spawners(base)[0]]
    trig = romfs / XA2.TRIGGER
    trig.write_bytes(XA2.apply(trig.read_bytes(), base, names, menu.HOST, UT.MENU_BASE))
    flag, work = romfs / XA2.SYSTEM_FLAG, romfs / XA2.TEMP_WORK
    work_raw = work.read_bytes() if work.is_file() else b._za(XA2.TEMP_WORK)
    f, w = XA2.register(flag.read_bytes(), work_raw, base)
    flag.write_bytes(f)
    work.write_bytes(w)
    return len(names)


def mount_all(packaged, root=X.ROOT, provided=False, **kw):
    import XS_event_provider as EP
    saved = X2.MODE, X.BARRAGE_MODE
    X2.MODE = X.BARRAGE_MODE = 'host'
    out = {}
    try:
        for base in X2.BASES:
            X2.use(base)
            out[base] = (EP.mount if provided else UT.mount)(packaged, Path(root) / f'{base}-01', **kw)
            home = Path(packaged) / 'mods' / ('ut' if kw.get('qa_area') else 'w5-wrlv') / 'romfs'
            out[base]['xa_rows'] = finish(home, base)
    finally:
        X2.MODE, X.BARRAGE_MODE = saved
    return out


def check(paths):
    import shutil
    import tempfile
    import W6C_trigger as trigger
    for p in paths:
        p = Path(p)
        base = p.parts[-5].split('-')[1]                      # rel-dry/xs-<base>-r01/data/mods/test-overlay/romfs
        X2.use(base)
        with tempfile.TemporaryDirectory(dir='D:/Games/Paldea/temp/xs') as t:
            for name in (XA2.TRIGGER, XA2.SYSTEM_FLAG, XA2.TEMP_WORK):
                if (p / name).is_file():
                    (Path(t) / name).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(p / name, Path(t) / name)
            n = finish(t, base)
            rows = trigger.rows((Path(t) / XA2.TRIGGER).read_bytes())
            ko = sum(r['kind'] == XA2.KIND_DEPLETION for r in rows)
            menu = [r for r in rows if r['kind'] == XA2.KIND_MENU and r['params'] == ['PokemonCenterEvent', str(UT.MENU_BASE)]]
            print(base, dict(spawners=n, depletion_rows=ko, menu_rows=len(menu),
                             starts_timer=any(c['code'] == XA2.TIMER for g in menu[0]['branches'][0]['cmds'] for c in g)))


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        check(sys.argv[2:] or [f'D:/Games/Paldea/temp/xs/rel-dry/xs-{b}-r01/data/mods/test-overlay/romfs'
                               for b in ('schedar', 'navi')])
