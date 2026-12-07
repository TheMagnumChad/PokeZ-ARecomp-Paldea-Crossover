"""XS_bases with SV's own models and 2-letter spawn codes (round 4). Stage: private/xs-bases-02.
  * Models (SV base scene model refs): Eri is tr0290_battle (UT's CREWS names tr0330_karate); Ruchbah's butler is
    tr0840_oldm 00_03 (SV uses race01, a 6-file skin overlay pack without a W24 graph receipt: base pack used);
    Ortega tr0310_mr confirmed.
  * Spawn code u2..u5 (W5D requires the donor object-name width: spn_ut_<14 digits>); carriers ut02..ut05 (W5D replaces the stock zone name in place: width of ut01).
  * Barrage modes (XS_BARRAGE): 'standin' (default; "Bring it on!" sets ACTIVE+CLEAR), 'xa' (XA_barrage_rows: stock
    depletion rows count KOs into SYS_WORK_UT_<BASE>_KO, cmd 108 600 s clock, 30th KO sets CLEAR; applied after
    UT.mount by mount_xa), 'host' (UT_star_barrage host latch).
    python -B XS_bases2.py stage | check [base ...]  |  spawners   (writes D:/Games/Paldea/temp/xs/yard-spawners.tsv)"""
import sys
from pathlib import Path

import XS_bases as X

UT = X.UT
X.ROOT = UT.PRIVATE / 'xs-bases-02'
X.PACKS = {'ruchbah': dict(gate='tr0840_oldm-tr0840_00_03', leader='tr0310_mr-tr0310_00'),
           'caph': dict(leader='tr0290_battle-tr0290_00')}
MODE = X.BARRAGE_MODE
_use = X.use


def use(base):
    crew = _use(base)
    UT.CODE, UT.CARRIER = f'u{crew["order"]}', f'ut0{crew["order"]}'   # donor widths: spn_ut_, ut01
    UT.CAR_OBJECT = f'spn_{UT.CODE}_{900:014d}'
    if MODE == 'xa':
        UT.FLAGS = UT.FLAGS + (f'FEVT_UT_{base.upper()}_RUSH_TIMER',)
    return crew


X.use = use
BASES = X.BASES
X.BARRAGE_MODE = MODE if MODE != 'xa' else 'host'   # xa: menu row comes from XA (replaces UT's result row)


def spawners(base, area=UT.AREA):
    """Yard spawner objects as UT.yard_tables names them (the depletion condition's parameter)."""
    import json
    use(base)
    rec = json.loads(UT.long(X.ROOT / f'{base}-01' / 'manifest.json').read_bytes())
    tables, objects = UT.yard_tables(rec['ut'], area, starmobile=False)
    return [(name, xyz, s['id']) for (name, xyz), s in zip(objects, tables['spawner'])], rec


def mount_xa(data, base):
    """After UT.mount (XS_BARRAGE=xa): XA's menu/KO/timeup rows on the composed map, with this base's spawners."""
    import W25C_menu as menu
    import XA_barrage_rows as XA
    use(base)
    names = [n for n, _, _ in spawners(base)[0]]
    saved = XA.names
    XA.names = lambda b, code='ut': dict(saved(b), spawners=names)
    try:
        path, = list((Path(data) / 'mods').glob('*/romfs/' + XA.MAP_TRIGGER))
        body = XA.apply(path.read_bytes(), base, menu.HOST, UT.MENU_BASE)
    finally:
        XA.names = saved
    path.write_bytes(body)
    return len(names)


def mount_all(packaged, root=X.ROOT, **kw):
    out = {}
    for base in BASES:
        use(base)
        out[base] = UT.mount(packaged, Path(root) / f'{base}-01', **kw)
        if MODE == 'xa':
            out[base]['xa_rows'] = mount_xa(packaged, base)
    return out


def write_tsv():
    lines = ['base\tcode\tcarrier\tindex\tspawner_object\tspawner_id\tx\ty\tz\tquota\tseconds\tmenu_base']
    for base in ('segin',) + BASES:
        if base == 'segin':
            import json
            UT.BASE, UT.CREW = 'segin', UT.CREWS['segin']
            rec = json.loads(UT.long(UT.ROOT / UT.STAGE / 'manifest.json').read_bytes())
            UT.CARRIER, UT.CODE, UT.RUSH_ACTIVE, UT.RUSH_CLEAR = 'ut01', 'ut', 'FEVT_UT_SEGIN_RUSH_ACTIVE', 'FEVT_UT_SEGIN_RUSH_CLEAR'
            tables, objects = UT.yard_tables(rec['ut'], UT.AREA, starmobile=False)
            rows, menu_base, code, carrier = list(zip(objects, tables['spawner'])), 9740, 'ut', 'ut01'
            rows = [(n, xyz, s['id']) for (n, xyz), s in rows]
        else:
            rows, rec = spawners(base)
            menu_base, code, carrier = UT.MENU_BASE, UT.CODE, UT.CARRIER
        assert len(rows) == rec['ut']['crew']['points'], base
        for i, (name, xyz, sid) in enumerate(rows):
            lines.append('\t'.join([base, code, carrier, str(i), name, sid, *(f'{v:.3f}' for v in xyz), '30', '600',
                                    str(menu_base)]))
    out = Path('D:/Games/Paldea/temp/xs/yard-spawners.tsv')
    out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(out, len(lines) - 1, 'spawners')


if __name__ == '__main__':
    if sys.argv[1] == 'spawners':
        write_tsv()
    else:
        X.stage(tuple(sys.argv[2:]) or BASES, check=sys.argv[1] == 'check')
