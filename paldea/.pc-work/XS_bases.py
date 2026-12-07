"""XS: Team Star bases 2-5 (Schedar, Navi, Ruchbah, Caph) as UT_team_star stages, parameterised per base.

UT_team_star.py is not edited: use(base) rebinds its module globals (BASE, CREW, flags, carrier, menu, bank) and swaps
in the pieces that were Segin-specific:
  * sites(): SV's own spots, Y snapped with XU_ground. Gate trainer at the ajito_<crew>_010 grunt/butler NPC
    (Navi has none: UT's gate-camera rule), leader at the ajito_<crew>_030 arrival (Navi: 040 boss spot, no 030
    position decoded), barrage grunt 3 u beside the gate trainer, Starmobile 8 u from the leader toward the yard.
  * entries(): Compass teams (XS_OPTION, default opt1) for the leader, Compass gate rows (no opt variants), singles.
    Stock Violet identity is kept for the mount check (Segin's UT stage is the stock profile: noted, not changed).
  * per-base names: carrier ut2..ut5, code ut2..ut5, NPC group <area>_xs<n>_npc, spawner/court ids, menu Ev_xs_<base>,
    menu result 9742+2(n-2), bank xs_<base>.
  * Barrage: Segin's stage has no stand-in (the host latch FEVT_UT_SEGIN_RUSH_CLEAR is Segin-only, UT_star_barrage.c).
    STAND-IN (default here, XS_BARRAGE=standin): "Bring it on!" sets RUSH_ACTIVE and RUSH_CLEAR, so the yard never
    spawns and the leader opens at once. XS_BARRAGE=host keeps Segin's host-latched barrage (needs a generic host).
Clive's exit talk is in xs-finale-02 (XS_finale_b); clear rows + markers in XS_starfall_flags; calls/LP in XS_cass.

    python -B XS_bases.py stage | check [base ...]     private/xs-bases-01/<base>-01 (D: only)
    mount_all(packaged, root) composes them after UT's Segin mount (same rules as UT.mount, one base at a time).
"""
import math
import os
import sys
from pathlib import Path

os.environ.setdefault('W6T_PROFILE', 'stock')
import UT_team_star as UT  # noqa: E402
import XU_ground  # noqa: E402

ROOT = UT.PRIVATE / 'xs-bases-01'
OPTION = int(os.environ.get('XS_OPTION', '1'))
BARRAGE_MODE = os.environ.get('XS_BARRAGE', 'standin')
EG_NAME = {'schedar': 'Schedar', 'navi': 'Navi', 'ruchbah': 'Ruchbah', 'caph': 'Caph'}
# SV spots: (x, y, z, yaw rad, source). Positions from D:/Games/Paldea/temp/xs/probe-ajito.txt.
SV = {
    'schedar': dict(gate=(3681.33, 112.11, -2013.4, 2.38, 'ajito_honoo_010 sitappa_d'),
                    leader=(3533.59, 97.02, -1973.08, 2.62, 'ajito_honoo_030 honoo_boss')),
    'navi': dict(gate=None,
                 leader=(3118.1, 136.52, -3201.87, 0.87, 'ajito_doku_040 doku_boss (030 not decoded)')),
    'ruchbah': dict(gate=(2284.08, 66.16, -4630.52, 1.65, 'ajito_fairy_010 jentle_a (butler)'),
                    leader=(2227.35, 30.37, -4800.39, 0.0, 'ajito_fairy_030 fairy_boss')),
    'caph': dict(gate=(4176.25, 250.01, -3735.75, -2.62, 'ajito_kakutou_010 sitappa_e'),
                 leader=(4472.49, 307.41, -3629.65, -1.75, 'ajito_kakutou_030 kakutou_boss')),
}
PACKS = {'ruchbah': dict(gate=UT.GRUNT_M, leader='tr0310_mr-tr0310_00')}   # stand-ins: no butler pack; Ortega unconfirmed


def snap(x, y, z):
    h, status = XU_ground.snap(x, z, y)
    if status != 'collider':
        raise ValueError(f'XS no collider at ({x}, {z}): {status}')
    return [UT._f32(x), UT._f32(h), UT._f32(z)]


def use(base):
    """Rebind UT's per-base globals. Every UT function reads them at call time."""
    crew = UT.CREWS[base]
    n = crew['order']
    up = base.upper()
    UT.BASE, UT.CREW, UT.STAGE = base, crew, f'{base}-01'
    UT.RUSH_ACTIVE, UT.RUSH_CLEAR = f'FEVT_UT_{up}_RUSH_ACTIVE', f'FEVT_UT_{up}_RUSH_CLEAR'
    UT.RUSH_HOST, UT.RUSH_LIVE = f'FSYS_UT_{up}_RUSH_HOST', f'FSYS_UT_{up}_RUSH_LIVE'
    UT.FLAGS = (UT.RUSH_ACTIVE, UT.RUSH_CLEAR, UT.RUSH_HOST, UT.RUSH_LIVE)
    UT.CLEAR = f'CROSSOVER_SV_DAN_{crew["crew"]}_CLEAR'
    UT.CLEAR_WORK = f'WEVT_DAN_{crew["crew"]}_CLEAR'
    UT.BOSS_KEY, UT.BOSS_ENCOUNTER = f'spn_pld_star_{base}_01', f'btl_ect_pld_star_{base}_01'
    UT.CARRIER = UT.CODE = f'ut{n}'
    UT.CAR_OBJECT = f'spn_{UT.CODE}_{900:014d}'
    UT.MENU_BASE, UT.BANK = 9742 + 2 * (n - 2), f'xs_{base}'
    UT.eg_base, UT.sites, UT.entries, UT.menu_rows, UT.build = eg_base, sites, entries, menu_rows, build
    UT.boss_result = boss_result
    return crew


def eg_base():
    from EG_star_data import OUT
    import json
    base = json.loads(OUT.read_bytes())['bases'][EG_NAME[UT.BASE]]
    points = base['rush_candidate']['za_grunt_points']
    if len(points) != UT.CREW['points'] or base['clear'] != [UT.CLEAR_WORK]:
        raise ValueError(f'EG {UT.BASE} census changed')
    if base['rules']['clearPokemonNum'] != UT.BARRAGE['target']:
        raise ValueError(f'{UT.BASE} clear target differs from AjitoCommonLevel')
    return base, points


def sites(points):
    sv = SV[UT.BASE]
    if sv['gate']:
        gx, gy, gz, face, src = sv['gate']
        gate = snap(gx, gy, gz)
    else:   # UT's rule: 8 u from the decoded gate camera toward the nearest pop point
        cam = UT.CREW['gate_camera']
        near = min(points.values(), key=lambda p: math.hypot(p[0] - cam[0], p[2] - cam[2]))
        gx, gz = UT._toward(cam, near, 8.0)
        gate, face, src = snap(gx, near[1], gz), math.atan2(cam[0] - gx, cam[2] - gz), 'gate camera + 8 (UT rule)'
    side = (math.cos(face), -math.sin(face))
    bell = snap(gate[0] + 3.0 * side[0], gate[1], gate[2] + 3.0 * side[1])
    lx, ly, lz, lyaw, lsrc = sv['leader']
    leader = snap(lx, ly, lz)
    centre = [sum(p[i] for p in points.values()) / len(points) for i in range(3)]
    cx, cz = UT._toward(leader, centre, 8.0)
    h, status = XU_ground.snap(cx, cz, leader[1])
    car = [UT._f32(cx), UT._f32(h if status == 'collider' else UT._ground(cx, cz, leader[1])), UT._f32(cz)]
    return {'gate': dict(xyz=gate, yaw=face, scene=src), 'bell': dict(xyz=bell, yaw=face, scene=src + ' + 3 (barrage)'),
            'leader': dict(xyz=leader, yaw=lyaw, scene=lsrc), 'car': dict(xyz=car, yaw=lyaw, scene='leader + 8 to yard')}


def entries(spots):
    import DK_league as dk
    import W6T_trainers as w
    if w.PROFILE != 'stock':
        raise ValueError('run with W6T_PROFILE=stock; Compass rows are read explicitly')
    sv, za = w.read_sv(), w.read_za()
    w.PROFILE = 'compass'
    try:
        compass = w.read_sv()['trdata']
    finally:
        w.PROFILE = 'stock'
    ctx = w.load_ctx(sv, za)
    forms = dk.planned(sv['identity'])
    admit, stock, _ = w.dlc_models()
    ctx.update(w12_admit=forms.apply(admit), za_catalog_forms=stock, forms_only=True, w12_03b_models=forms.models)
    items, active, _ = dk.cv.inputs(dk.cl.W19, dk.cv.MOVES)
    dev_names = {value: name for name, value in za['enums']['DevID'].items()}
    packs = PACKS.get(UT.BASE, {})
    n, label = UT.CREW['order'], EG_NAME[UT.BASE]
    cast = ((f'{label} gate', UT.CREW['gate'], packs.get('gate', UT.GRUNT_F), 'gate', 'sch_girl', []),
            (UT.CREW['leader_name'], f'{UT.CREW["leader"]}_opt{OPTION}', packs.get('leader', UT.CREW['pack']),
             'leader', 'businessman', [UT.RUSH_CLEAR]),
            (f'{label} barrage grunt', None, UT.GRUNT_M, 'bell', None, []))
    out = []
    for index, (name, key, pack, spot, za_cls, requires) in enumerate(cast):
        site = spots[spot]
        ids = w.ident(f'ut_{UT.BASE}_{spot}')
        ids['trid'] = f'paldea_ut_{UT.BASE}_{spot}'
        spatial = dict(ids=ids, name=name, pack=pack, area=UT.AREA, za_xyz=site['xyz'], za_rot=[0.0, site['yaw'], 0.0],
                       tile=w.tile_of(site['xyz'][0], site['xyz'][2]), spawner=f'spawner_pld_u{n}o_{index:08d}',
                       court=f'bae_pld_u{n}_{index:04d}', source_scene=site['scene'])
        if key is None:
            out.append(dict(spatial, trader=True, requires=requires, progress=None))
            continue
        source = compass[key]
        if source['battleType'] != '_1vs1':
            raise ValueError(f'{key} is not a singles battle')
        cls = w.za_class(za_cls, None)
        entry = dk.variant(source, name, cls, ctx, za, sv, active, items, {})
        entry['za_row']['trid'] = ids['trid']
        for slot in range(1, 7):
            member = entry['za_row'][f'poke{slot}']
            member['devId'] = dev_names.get(member['devId'], member['devId'])
        if len(entry['team']) != sum(source[f'poke{s}']['devId'] != 'DEV_NULL' for s in range(1, 7)):
            raise ValueError(f'{name} lost a source party slot')
        entry.update(spatial, name_label=source['trNameLabel'], requires=requires, progress=None, sv_key=key,
                     **{'class': cls})
        out.append(entry)
    return sv['identity'], out


def build(packs):
    """UT.build with a per-base NPC namespace (UT's is fixed to 'ut', which would collide across bases)."""
    import W6T_trainers as w
    saved = w.scene_files
    w.scene_files = lambda actors, area, namespace='ut': saved(actors, area, namespace=f'xs{UT.CREW["order"]}')
    try:
        record, files = _UT_BUILD(packs)
    finally:
        w.scene_files = saved
    group = f'{UT.AREA}_xs{UT.CREW["order"]}_npc'
    record['link'] = f'../{UT.AREA}/sub_scene/{group}_/{group}.trscn'
    record['ut'].update(barrage_mode=BARRAGE_MODE, compass_option=OPTION, native_verified=False)
    return record, files


def menu_rows(ut, actors):
    import W25C_menu as menu
    from W25_gym_tests import branch, on, off, SET
    bell, = [a for a in actors if a.get('trader')]
    npc = bell['ids']['npc']
    key = menu.key(f'ut_{UT.BASE}')
    labels = ['msg_ut_prompt', 'msg_ut_yes', 'msg_ut_no']
    text = ut['menu']['text']
    menus = {key: dict(menu=f'Ev_xs_{UT.BASE}', prompt=labels[0], options=labels[1:], bank=UT.BANK, speaker=npc,
                       base=UT.MENU_BASE, cancel=True, sv_prompt=text[0], sv_options=text[1:])}
    talk = dict(kind=1, params=[npc], branches=[
        branch([on(ut['gate_flag']), off(UT.RUSH_ACTIVE), off(UT.RUSH_CLEAR)], {'code': 22, 'params': [menu.HOST, key]})])
    sets = [SET(UT.RUSH_ACTIVE)] + ([SET(UT.RUSH_CLEAR)] if ut.get('barrage_mode') == 'standin' else [])
    result = dict(kind=10, params=[menu.HOST, str(UT.MENU_BASE)], branches=[branch([], *sets)])
    return menus, talk, result, labels


_UT_BUILD, _UT_RESULT = UT.build, UT.boss_result


def boss_result(raw, work_names, operand):
    """PG (tf22) already composes this boss's first-clear row (clear, work, TM) beside DG's mirror; keep both
    (XS_starfall_flags and XS_cass patch them). UT's own row only where UT would accept it (none, or DG's plain one)."""
    import W6C_trigger as trigger
    found = [r for r in trigger.rows(raw) if r['kind'] == 20 and (r['params'] or []) == [UT.BOSS_KEY]]
    clear = {'code': 8, 'params': [UT.CLEAR, 'TRUE']}
    if len(found) > 1 and all(any(clear in g for b in r['branches'] for g in b['cmds']) for r in found):
        return raw
    return _UT_RESULT(raw, work_names, operand)
BASES = ('schedar', 'navi', 'ruchbah', 'caph')


def stage(names, check=False):
    for base in names:
        use(base)
        UT.stage(UT.PACKS, check=check, root=ROOT)


def mount_all(packaged, root=ROOT, **kw):
    """After UT's Segin mount: one UT.mount per base (each checks its own collisions and needs W9's encounter)."""
    return {base: (use(base), UT.mount(packaged, Path(root) / f'{base}-01', **kw))[1] for base in BASES}


if __name__ == '__main__':
    assert sorted(SV) == sorted(BASES) and len({9742 + 2 * (UT.CREWS[b]['order'] - 2) for b in BASES}) == 4
    action, names = sys.argv[1], tuple(sys.argv[2:]) or BASES
    stage(names, check=action == 'check')
