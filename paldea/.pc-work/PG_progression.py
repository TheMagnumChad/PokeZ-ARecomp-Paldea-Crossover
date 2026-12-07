"""PG: battle outcomes -> quest progression, once-only rewards, badge count and Nemona's badge battles (data only).

Layers over a W25 -tf7 release (DK -tf7 / W6T / W6C -09 under it). Facts decoded from Violet's Lua (PG_progression.md):
gym leader loss -> the script returns before any write; win -> badge, TM, WEVT_GYM_<K>_CLEAR. Nemona's badge battles
(champ_0060 / 0110 / 0128) complete and pay out on a win or a loss. Money stays on the SV TrainerData moneyRate.

    python -B PG_progression.py --stage  [--compass] [--gate qa-open|production]
    python -B PG_progression.py --check  [--compass] [--gate ...]   (rebuild, decode, simulate; no writes)
    python -B PG_progression.py --source-check                      (re-reads the item ids from Violet's Lua)
    python -B PG_progression.py --specs                             (two native specs; stock qa-open)
    PG_progression.py --stock --doubles skip --w12 03b --run|--dry-check <control.json>
Static except --run, which only the lead's slot runner may call. Generated game data stays on D:."""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
if __name__ == '__main__' and not {'--run', '--dry-check'} & set(sys.argv):
    os.environ.setdefault('BX_SV_FIXTURE', '1')
    # W6T picks its stage from argv at import; PG only builds on the Fix 7 stack.
    singles = 'singles' if '--compass' in sys.argv else 'skip'        # the Compass DK base is the singles stack
    for flag, extra in ((('--tf22' if '--tf22' in sys.argv else '--tf21' if '--tf21' in sys.argv else '--tf20' if '--tf20' in sys.argv else '--tf7'), []), ('--w12', ['03b']), ('--doubles', [singles])):
        if flag not in sys.argv:
            sys.argv += [flag, *extra]
    if '--compass' not in sys.argv and '--stock' not in sys.argv:
        sys.argv.append('--stock')

import argparse
import math
import struct
from itertools import combinations

import DK_league as dk
import DK_run
import W25_gym_tests as g
import W25_run
import W4_scene_write as scene
from DK_league import B, cl, cv, trigger, w
from DD_progress_flags import TITANS, STAR_BASES
from DG_mirror_writers import STAR_BOSSES

ROOT = w.PRIVATE / ('chatgpt/FR/PG' if w.TF20 else 'chatgpt/PG')
PARTY_SUFFIX = w.TALK_SUFFIX if w.TF20 else '-tf7'
RELEASE = 'pg-progress-01' + PARTY_SUFFIX
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
WORKS_STAGE = w.PRIVATE / 'claude2/w7-sv-work-01/mods/w7-sv-work/romfs/ik_event/bin/flag/system_work.bin'
WORKS_SHA = 'ed5c077fa56b8d0998b0d265627e65cc8fbe841617b996a137b1a5724008bc7b'
WORKS = 'ik_event/bin/flag/system_work.bin'
BOSS_TABLE = 'ik_event/bin/event_boss_battle_data/boss_btl_data_global.bin'
BOSS_RESULT = 'ik_event/bin/trigger/boss_battle/trigger_boss_battle_global.bin'
EVENT_BLOCK, SYSTEM_BLOCK, WORK_BLOCK = 0x58505c5e, 0xed6f46e7, 0xfada7742

# ------------------------------------------------------------------------------------- SV facts (Violet Lua)
GYM_TM = {'mushi': 348, 'kusa': 347, 'denki': 375, 'mizu': 349, 'normal': 352, 'ghost': 2174, 'esper': 2180,
          'koori': 2184}                                   # SV item given on the leader's win path
STAR_TM = {'AKU': 389, 'HONOO': 365, 'DOKU': 2162, 'FAIRY': 406, 'KAKUTOU': 2227}       # dan_<crew> clear scenes
# Violet rival number -> (badges held when she appears, SV item, SV quantity, Z-A quantity, SV event)
NEMONA = {4: (2, 27, 3, 3, 'champ_0060'), 5: (4, 2231, 5, 1, 'champ_0110'), 6: (6, 24, 3, 3, 'champ_0128')}
TITAN_PHASE = {'spn_pld_titan_klawf_02': 'IWA', 'spn_pld_titan_bombirdier_02': 'HIKOU',
               'spn_pld_titan_orthworm_02': 'HAGANE', 'spn_pld_titan_iron_treads_02': 'JIMEN',
               'spn_pld_titan_great_tusk_02': 'JIMEN', 'spn_pld_titan_tatsugiri_01': 'DRAGON'}
STARTERS = (('0', 'kusa'), ('1', 'hono'), ('2', 'mizu'))   # Z-A starter work; mizu is the fallback (W6C)
REACHED = {n: f'CROSSOVER_PG_BADGES_{n}' for n in (2, 4, 6)}
DONE = {n: f'CROSSOVER_PG_NEMONA_{n:02d}_DONE' for n in NEMONA}
KINDS = tuple(k for k, *_ in dk.GYMS)


def badge(kind):
    return f'FSYS_YMAP_SCENARIO_GYM_CLEAR_{kind.upper()}'


def clear_work(kind, family='GYM'):
    return f'WEVT_{family}_{kind.upper()}_CLEAR'


def flag(name, on=True):
    return [{'name': 'flag_condition', 'op': 1 if on else 2, 'params': [name]}]


def force():
    return [{'name': 'force_condition', 'op': None, 'params': None}]


def starter(value):
    return [{'name': 'work_condition', 'op': 1, 'params': [B.STARTER_WORK, value]}]


def setf(name):
    return {'code': 8, 'params': [name, 'TRUE']}


def setw(name, value='1'):
    return {'code': 9, 'params': [name, value]}


def give(item, qty=1):
    return {'code': 25, 'params': [item, str(qty)]}


def row(kind, key, branches):
    return {'kind': kind, 'params': [key], 'branches': [{'conds': c, 'cmds': [m]} for c, m in branches]}


def item_operands():
    item_map = json.loads((cl.W19 / 'W19_item_map.json').read_bytes())
    items = cv.inputs(cl.W19, cv.MOVES)[0]
    za = w.read_za()
    stock = {v: k for k, v in za['enums']['ItemID'].items()}
    out = {}
    for sv_item in [*GYM_TM.values(), *STAR_TM.values(), *(v[1] for v in NEMONA.values())]:
        entry = item_map.get(str(sv_item))
        if entry is None:                                   # medicine: the same item in both games
            out[sv_item] = dict(operand=stock[sv_item], za=sv_item, sv_move=None)
        else:
            out[sv_item] = dict(operand=items[entry['sv_item']]['symbol'] or entry['dev_name'], za=entry['za_item'],
                                sv_move=entry['sv_move'])
    for kind, _, _, move in dk.GYMS:
        if out[GYM_TM[kind]]['sv_move'] != move:
            raise ValueError(f'{kind}: Lua TM item and DK reward move differ')
    return out


# ------------------------------------------------------------------------------------------- table rows
def gym_rows(actors, ops):
    """Per leader variant: a once-only win row (badge, SV clear work, TM, badge milestones) ahead of DK's row."""
    rows = []
    for kind, actor in zip(KINDS, actors):
        if actor['role'] != f'gym_{kind}_leader_01':
            raise ValueError('DK actor order changed')
        others = [badge(k) for k in KINDS if k != kind]
        for variant in actor['variants'].values():
            btl, won = variant['ids']['btl'], dk.role_ids(actor['role'])['flag']
            fresh = [flag(won, False), flag(badge(kind), False)]
            pay = [setf(won), setf(badge(kind)), setw(clear_work(kind)), give(ops[GYM_TM[kind]]['operand'])]
            branches = []
            for held, reached in ((5, (2, 4, 6)), (3, (2, 4)), (1, (2,))):
                extra = [setf(REACHED[n]) for n in reached]
                branches += [([*fresh, *map(flag, group)], pay + extra) for group in combinations(others, held)]
            branches.append((fresh, pay))
            branches.append(([force()], [setf(won)]))      # badge or win already held: close the talk, pay nothing
            rows.append(row(12, btl, branches))
    return rows


def loss_commands(base_rows):
    """The stock default defeat (whiteout) commands, copied so a phase wildcard cannot redirect a boss loss."""
    found = [r for r in base_rows if r['kind'] == 13 and not r['params'] and r['branches'][0]['conds'] == [force()]]
    stock, = found
    group, = stock['branches'][0]['cmds']
    if [c['code'] for c in group] != [22, 21, 22, 8, 46]:
        raise ValueError('stock default defeat row changed')
    return group


def nemona_btl(kind, number, name):
    return f'btl_pld_pg_nemona_{kind}_{number:02d}_{name}'


def nemona_rows(sites, ops):
    rows = []
    for site in sites:
        for number, (_, item, _, qty, _) in NEMONA.items():
            for _, name in STARTERS:
                btl = nemona_btl(site['kind'], number, name)
                pay = [setf(DONE[number]), give(ops[item]['operand'], qty)]
                x, y, z = site['za_xyz']
                yaw = site['za_rot'][1]
                stay = [{'code': 61, 'params': [f'{x + 2 * math.sin(yaw):.2f}', f'{y:.2f}',
                                                f'{z + 2 * math.cos(yaw):.2f}',
                                                f'{(math.degrees(yaw) + 360) % 360 - 180:.2f}']},
                        {'code': 27, 'params': ['BATTLE_LOSE_STAY']}]
                again = ([force()], [setf(DONE[number])])
                rows.append(row(12, btl, [([flag(DONE[number], False)], pay), again]))
                rows.append(row(13, btl, [([flag(DONE[number], False)], pay + stay),
                                          ([force()], [setf(DONE[number]), *stay])]))
    return rows


def nemona_talk(sites):
    out = []
    for site in sites:
        branches = []
        for number, (held, *_) in NEMONA.items():
            base = [flag(REACHED[held]), flag(DONE[number], False)]
            for value, name in STARTERS:
                conds = base + ([starter(value)] if value != '2' else [])
                branches.append((conds, [{'code': 23, 'params': [nemona_btl(site['kind'], number, name)]}]))
        out.append(row(1, site['npc'], branches))
    return out


def element(kind, op, params):
    return {'param': [{'condition': kind, 'op': op, 'param': params}]}


def nemona_spawn(sites, trids):
    """npc -> [(appearing elements, trid, court)]: she exists only while a badge battle is due; the earliest
    unfinished one wins, and each branch carries the trid its talk branch starts (W6C Fix 7)."""
    info = {}
    for site in sites:
        branches = []
        for number, (held, *_) in NEMONA.items():
            for value, name in STARTERS:
                elements = [element('flag_condition', 1, [REACHED[held]]), element('flag_condition', 2, [DONE[number]])]
                if value != '2':
                    elements.append(element('work_condition', 1, [B.STARTER_WORK, value]))
                branches.append((elements, trids[number, name], site['court']))
        info[site['npc']] = branches
    return info


def nemona_sites(dk_manifest, others):
    """One Nemona at each gym exterior, in front of the leader, clear of every DK and W25 actor."""
    taken = [a['position'] for a in dk_manifest['actors']] + [a['position'] for a in others if a.get('position')]
    placed = dk.placements()
    sites = []
    for i, kind in enumerate(KINDS):
        leader = dk_manifest['actors'][i]['position']
        yaw = placed[i][1]
        arrival = (leader[0] + 1, leader[1], leader[2])    # the QA approach point beside the leader
        for ahead, side in ((5, 0), (5, 3), (5, -3), (6.5, 0), (3.5, 4), (3.5, -4)):
            xyz = [leader[0] + ahead * math.sin(yaw) + side * math.cos(yaw), leader[1],
                   leader[2] + ahead * math.cos(yaw) - side * math.sin(yaw)]
            if min(math.dist(xyz, p) for p in taken) >= 2.5 and math.dist(xyz, arrival) >= 3.5:
                break
        else:
            raise ValueError(f'no free spot for Nemona at {kind}')
        sites.append(dict(kind=kind, npc=w.ident(f'pg_nemona_{kind}')['npc'], spawner=f'spawner_pld_pgn_{i:08}',
                          court=f'bae_pld_pgn_{i:04}', za_xyz=xyz, za_rot=[0., yaw, 0.], tile=w.tile_of(xyz[0], xyz[2])))
    return sites


def boss_rows(boss_ids, ops):
    rows, writes = [], {}
    for key, family in TITAN_PHASE.items():
        if key not in boss_ids:
            continue
        done = TITANS[family]
        writes[key] = done
        rows.append(row(20, key, [([flag(done, False)], [setf(done)]), ([force()], [setf(done)])]))
    for key, mirror in STAR_BOSSES.items():
        crew, = [c for c, f in STAR_BASES.items() if f == mirror]
        writes[key] = mirror
        rows.append(row(20, key, [
            ([flag(mirror, False)], [setf(mirror), setw(clear_work(crew, 'DAN')), give(ops[STAR_TM[crew]]['operand'])]),
            ([force()], [setf(mirror)])]))
    if len(writes) != 10:
        raise ValueError(f'expected five Titan finishes and five Starmobiles, found {sorted(writes)}')
    return rows, writes


# ------------------------------------------------------------------------------------------------- build
def lower(profile, gate):
    """Effective lower members under PG: W25 over DK over the W6T base, every one SHA-checked."""
    combined = os.environ.get('PG_ET_ROOT')
    root = Path(combined) / f'{profile}-{gate}' if combined else g.stage_root(profile, gate, 'field')
    raw = g._long(root / 'manifest.json').read_bytes()
    m = json.loads(raw)
    dk_root = dk.STAGES / profile
    dk_raw = (dk_root / 'manifest.json').read_bytes()
    dkm = json.loads(dk_raw)
    expected = m.get('composition', {}).get('base', '') if combined else m['stage']
    if combined and (m['stage'] != 'w25-combined' or m['pending_tests'] or m['gate'] != gate or m['profile'] != profile):
        raise ValueError('PG requires all eight combined gym tests for the selected gate and profile')
    valid_stage = expected == f'w25-gymtests-02{PARTY_SUFFIX}-{gate}-field' if combined else expected.startswith('w25-gymtests-01' + PARTY_SUFFIX)
    if w.sha(dk_raw) != m['dk_manifest_sha256'] or not valid_stage:
        raise ValueError('PG needs the W25 -tf7 release built on this DK -tf7 release')
    base_dir = dk.base_overlay(profile)
    base = json.loads((base_dir / 'overlay-manifest.json').read_bytes())

    def read(key):
        for files, folder in ((m['files'], root / 'romfs'), (dkm['files'], dk_root / 'romfs'),
                              (base['files'], base_dir / 'mods' / base['mod'] / 'romfs')):
            if key in files:
                body = g._long(folder / key).read_bytes()
                if w.sha(body) != files[key]['sha256']:
                    raise ValueError(f'lower stage member changed: {key}')
                return body
        raise KeyError(key)
    held = set(m['files']) | set(dkm['files']) | set(base['files'])
    return read, held, m, w.sha(raw), dkm


def insert(body, rows, kind):
    """Append rows ahead of the first stock wildcard of `kind` and ahead of every lower row with the same key."""
    have = trigger.rows(body)
    keys = {(r['kind'], tuple(r['params'])) for r in rows}
    spots = [i for i, r in enumerate(have) if (r['kind'] == kind and not r['params'])
             or (r['kind'], tuple(r['params'] or ())) in keys]
    return trigger.append(body, rows, before=min(spots) if spots else None)


def build(profile, gate, option=1):
    if profile != w.PROFILE or not w.TF7:
        raise ValueError('Load PG with the matching profile and --tf7')
    read, held, m25, m25_sha, dkm = lower(profile, gate)
    ops = item_operands()
    L = B.L
    sv, za = w.read_sv(), w.read_za()
    items, active, _ = cv.inputs(cl.W19, cv.MOVES)
    forms = dk.planned(sv['identity'])
    ctx = w.load_ctx(sv, za)
    admit, stock, _ = w.dlc_models()
    ctx.update(w12_admit=forms.apply(admit), za_catalog_forms=stock, w12_03b_models=forms.models, forms_only=True)
    sites = nemona_sites(dkm, m25['actors'])

    cls = w.za_class('sch_girl', None)                      # DK's champion Nemona uses the same stand-in
    model = w.pick_variant('rival_07', za['families'][cls['family']])
    teams, trids, trainers = {}, {}, []
    for number in NEMONA:
        for _, name in STARTERS:
            key = f'rival_{number:02d}_{name}' + (f'_opt{option}' if profile == 'compass' else '')
            v = dk.variant(sv['trdata'][key], 'rival_07', cls, ctx, za, sv, active, items,
                           dict(model_id=model, **{'class': cls}))
            trid = w.ident('pg_' + key)['trid']
            v['za_row']['trid'] = trid
            v['za_row']['aiDouble'] = False
            trids[number, name] = trid
            trainers.append(v)
            teams[key] = dict(trid=trid, money_rate=v['za_row']['moneyRate'], team=v['team'],
                              change_gem=v['change_gem'])
    for s in sites:
        s.update(model_id=model, **{'class': cls})
    battles = [dict(ids={'btl': nemona_btl(s['kind'], n, name), 'trid': trids[n, name], 'npc': s['npc']},
                    court=s['court'], **{'class': cls})
               for s in sites for n in NEMONA for _, name in STARTERS]

    files = {}
    result = read(L['result'])
    losses = loss_commands(trigger.rows(result))
    gyms = gym_rows(dkm['actors'][:8], ops)
    nem = nemona_rows(sites, ops)
    defeats = [row(13, r['params'][0], [([force()], losses)]) for r in gyms]
    result = insert(result, gyms + [r for r in nem if r['kind'] == 12], 12)
    # Defeat rows must precede the first defeat wildcard; the stock conditional wildcards are all later than it.
    files[L['result']] = insert(result, defeats + [r for r in nem if r['kind'] == 13], 13)
    files.update(B.talk_tables(nemona_talk(sites), {k: read(k) for k in (B.MAP_TRIGGER, B.NPC_TALK)}))
    files[L['trdata']] = w.build_trdata(read(L['trdata']), trainers, za)
    files[L['btl']] = w.build_btl(read(L['btl']), battles)
    members = [(s['npc'], s['spawner'], s['model_id']) for s in sites]
    asset, placement, transform = (L[k] + '.bin' for k in ('asset', 'placement', 'transform'))
    files[asset], asset_ids = B.build_asset(members, base=read(asset))
    files[placement], _ = B.build_placement(members, asset_ids, base=read(placement),
                                            trainer_info=nemona_spawn(sites, trids),
                                            battle_npcs=nemona_spawn(sites, trids).keys() if w.TF20 else ())
    if w.TF22:                  # LF: Nemona sites carry her SV personal name (extends the W25/DK/W6T bank)
        from LF_trainer_names import patch_imported
        first = f'rival_{next(iter(NEMONA)):02d}_{STARTERS[0][1]}' + (f'_opt{option}' if profile == 'compass' else '')
        label = sv['trdata'][first].get('trNameLabel')
        patch_imported(files, {s['npc']: label for s in sites}, B.SV_SOURCE, lambda key: read(key) if key in held else None)
    files[transform], _ = B.build_transform([(s['spawner'], s['za_xyz'], list(map(math.degrees, s['za_rot'])))
                                             for s in sites], base=read(transform))
    new_flags = [*REACHED.values(), *DONE.values()]
    files[L['flags']] = g._append_flags(read(L['flags']), new_flags, za, 2048)
    works = WORKS_STAGE.read_bytes()
    if w.sha(works) != WORKS_SHA or WORKS in held:
        raise ValueError('W7 work table changed, or a lower layer already carries it')
    files[WORKS] = works
    scenes, _ = w.scene_files(sites, namespace='pgn')
    if scenes.keys() & held:
        raise ValueError('PG scene collides with a lower layer')
    files.update(scenes)
    link = '../p1_wrld_pgn_npc_/p1_wrld_pgn_npc.trscn'
    for suffix in ('', '_0'):
        key = f'{w.SCN}/p1_wrld/sub_scene/p1_wrld_w6t_npc_/p1_wrld_w6t_npc{suffix}.trscn'
        parent = scene.parse(read(key))
        parent['objects'].append(scene.subscene(link))
        parent['deps'].append(link)
        files[key] = scene.write(parent)
        if scene.parse(files[key]) != parent:
            raise ValueError('container link did not read back')

    # Titan / Team Star results ride the W9 boss stack (DG release), not the trainer stack.
    mod = 'w9-boss-c-cu01-dg01' if profile == 'compass' else 'w9-boss-cu01-dg01'
    boss_root = w.PRIVATE / 'w9/staging' / mod / 'overlay/mods' / mod / 'romfs'
    boss_base = g._long(boss_root / BOSS_RESULT).read_bytes()
    from W9_flat import guess
    boss_ids = {r['s0'] for r in guess(g._long(boss_root / BOSS_TABLE).read_bytes(), depth=8)['s0']['items']}
    results, writes = boss_rows(boss_ids, ops)
    boss = {BOSS_RESULT: insert(boss_base, results, 20), WORKS: works}

    def entry(body, before):
        return dict(bytes=len(body), sha256=w.sha(body), before=before)
    manifest = dict(
        stage=f'{RELEASE}-{gate}', profile=profile, gate=gate, option=option, native_verified=False,
        w25_stage=m25['stage'], w25_sha256=m25_sha, dk_manifest_sha256=m25['dk_manifest_sha256'],
        base_mod=m25['base_mod'], base_stage=m25['base_stage'], edition=sv['edition'], source_sha256=sv['sha256'],
        new_system_flags=new_flags, rewards={str(k): v for k, v in ops.items()}, nemona=teams,
        sites=[{k: s[k] for k in ('kind', 'npc', 'spawner', 'court', 'za_xyz', 'za_rot')} for s in sites],
        files={k: entry(v, w.sha(read(k)) if k in held else None) for k, v in files.items()},
        boss=dict(base_mod=mod, requires=['w7-sv-flags (Titan and Star flags)'], writes=writes,
                  files={BOSS_RESULT: entry(boss[BOSS_RESULT], w.sha(boss_base)), WORKS: entry(works, None)}))
    manifest['fix6'] = w.fix6_block(files, [w.AREA])
    return files, boss, manifest


def stage_dir(profile, gate):
    if os.environ.get('PG_ET_ROOT'):
        return Path(os.environ['PG_ET_ROOT']) / ('pg2' if w.TF20 else 'pg') / f'{profile}-{gate}'
    return ROOT / 'release' / f'{RELEASE}-{gate}' / profile


def stage(profile, gate, option):
    files, boss, m = build(profile, gate, option)
    root = stage_dir(profile, gate)
    wanted = {'romfs/' + k: v for k, v in files.items()} | {'boss/romfs/' + k: v for k, v in boss.items()}
    wanted['manifest.json'] = cl.json_bytes(m)
    long_root = g._long(root)                              # scene members exceed MAX_PATH
    present = {f.relative_to(long_root).as_posix() for f in long_root.rglob('*') if f.is_file()}
    if present - wanted.keys() or any((long_root / k).read_bytes() != wanted[k] for k in present):
        raise ValueError(f'PG stage exists with different contents; it is never rewritten: {root}')
    for name in sorted(wanted.keys() - present, key=lambda n: n == 'manifest.json'):
        target = long_root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as out:
            out.write(wanted[name])
    print('staged', root, len(files), 'files +', len(boss), 'boss files')
    return m


# ---------------------------------------------------------------------------------------- check (simulation)
def holds(cond, state):
    name, op, params = cond['name'], cond['op'], cond['params']
    if name == 'force_condition':
        return True
    if name == 'flag_condition':
        return (params[0] in state['flags']) == (op == 1)
    if name == 'work_condition' and op == 1:
        return state['works'].get(params[0], '0') == params[1]
    return False                                           # phase and other quest conditions: not in these states


def dispatch(rows, kind, key, state):
    """First row of this kind (own key or wildcard) with a true branch runs its commands (model, not native)."""
    for r in rows:
        if r['kind'] != kind or (r['params'] and r['params'][0] != key):
            continue
        for b in r['branches']:
            if all(any(holds(c, state) for c in group) for group in b['conds']):
                return [c for group in b['cmds'] for c in group]
    return []


def apply(cmds, state):
    for c in cmds:
        p = c['params']
        if c['code'] == 8:
            (state['flags'].add if p[1] == 'TRUE' else state['flags'].discard)(p[0])
        elif c['code'] == 9:
            state['works'][p[0]] = p[1]
        elif c['code'] == 25:
            state['bag'][p[0]] = state['bag'].get(p[0], 0) + int(p[1])
    return state


def new_state(flags=(), works=None):
    return dict(flags=set(flags), works=dict(works or {}), bag={})


def spawned(info, state):
    for elements, trid, court in info:
        if all((e['param'][0]['param'][0] in state['flags']) == (e['param'][0]['op'] == 1)
               if e['param'][0]['condition'] == 'flag_condition'
               else state['works'].get(e['param'][0]['param'][0], '0') == e['param'][0]['param'][1]
               for e in elements):
            return trid, court
    return None


def check(profile, gate, option):
    from W7_sv_registration import rows as flag_rows
    files, boss, m = build(profile, gate, option)
    root = g._long(stage_dir(profile, gate))
    if (root / 'manifest.json').read_bytes() != cl.json_bytes(m):
        raise ValueError('staged manifest differs from a rebuild (run --stage)')
    for prefix, group in (('romfs', files), ('boss/romfs', boss)):
        for k, v in group.items():
            if g._long(stage_dir(profile, gate) / prefix / k).read_bytes() != v:
                raise ValueError(f'staged file differs: {k}')
    read, held, m25, _, dkm = lower(profile, gate)
    L = B.L
    result = trigger.rows(files[L['result']])
    before = trigger.rows(read(L['result']))
    it = iter(result)
    if not all(any(r == x for x in it) for r in before):
        raise ValueError('lower result rows changed or reordered')
    talk = trigger.rows(files[B.MAP_TRIGGER])
    ops = {int(k): v for k, v in m['rewards'].items()}
    sys_flags = set(flag_rows(files[L['flags']])[1])
    all_flags = sys_flags | set(flag_rows(read(w.ZA_EVENT_FLAG))[1])
    work_names = set(flag_rows(files[WORKS])[1])
    boss_table = trigger.rows(boss[BOSS_RESULT])
    for table in (result, talk, boss_table):
        for r in table:
            if not r['params'] or not r['params'][0].startswith(('btl_pld_', 'npc_pld_', 'spn_pld_')):
                continue
            for b in r['branches']:
                for c in [c for gr in b['cmds'] for c in gr]:
                    if c['code'] == 9 and c['params'][0] not in work_names:
                        raise ValueError(f'unregistered work {c["params"][0]}')
                    if c['code'] == 8 and c['params'][0].startswith(('CROSSOVER', 'FSYS', 'FEVT')) \
                            and c['params'][0] not in all_flags:
                        raise ValueError(f'unregistered flag {c["params"][0]}')
    wins = 0
    for kind, actor in zip(KINDS, dkm['actors']):
        won, own, tm = dk.role_ids(actor['role'])['flag'], badge(kind), ops[GYM_TM[kind]]['operand']
        others = [badge(k) for k in KINDS if k != kind]
        for variant in actor['variants'].values():
            btl = variant['ids']['btl']
            for held_n in range(8):
                for group in combinations(others, held_n):
                    state = apply(dispatch(result, 12, btl, new_state(group)), new_state(group))
                    want = {won, own, *group, *(REACHED[n] for n in REACHED if held_n + 1 >= n)}
                    if state['flags'] != want or state['works'] != {clear_work(kind): '1'} or state['bag'] != {tm: 1}:
                        raise ValueError(f'{kind}: wrong win state with {held_n} badges')
                    again = apply(dispatch(result, 12, btl, state), dict(state, bag={}))
                    if again['bag'] or again['flags'] != want:
                        raise ValueError(f'{kind}: reward is not once-only')
                    wins += 1
            for held_flags in ([own], [won]):               # badge from an older save / win without badge
                state = apply(dispatch(result, 12, btl, new_state(held_flags)), new_state(held_flags))
                if state['bag'] or state['works']:
                    raise ValueError(f'{kind}: guard paid out with {held_flags}')
            lose = dispatch(result, 13, btl, new_state())
            if [c['code'] for c in lose] != [22, 21, 22, 8, 46] or apply(lose, new_state())['flags']:
                raise ValueError(f'{kind}: a loss writes progress or leaves the whiteout path')
        # retry after a loss: DK's talk still starts the battle (production adds the test flag)
        order = [badge(k) for k in KINDS][:KINDS.index(kind)]
        state = new_state([g.passed(kind), *order])       # PASSED only matters for the production gate
        start = B.strip_prebattle(dispatch(talk, 1, dk.role_ids(actor['role'])['npc'], state))
        if not start or start[-1]['code'] != 23:
            raise ValueError(f'{kind}: leader does not battle in a fresh/retry state')
        paid = apply(dispatch(result, 12, start[-1]['params'][0], state), state)
        after = dispatch(talk, 1, dk.role_ids(actor['role'])['npc'], paid)
        if any(c['code'] == 23 for c in after):
            raise ValueError(f'{kind}: leader battles again after the badge')
    # Nemona
    trids = {(n, name): m['nemona'][f'rival_{n:02d}_{name}' + (f'_opt{option}' if profile == 'compass' else '')]['trid']
             for n in NEMONA for _, name in STARTERS}
    info = nemona_spawn(m['sites'], trids)
    btl_rows = {nemona_btl(s['kind'], n, name): (trids[n, name], s['court'])
                for s in m['sites'] for n in NEMONA for _, name in STARTERS}
    nemona = 0
    for site in m['sites']:
        for count in range(9):
            for value, name in STARTERS:
                for kind in (12, 13):
                    state = new_state([REACHED[n] for n in REACHED if count >= n], {B.STARTER_WORK: value})
                    due = [n for n, v in NEMONA.items() if count >= v[0]]
                    for number in due + [None]:
                        seen = spawned(info[site['npc']], state)
                        start = B.strip_prebattle(dispatch(talk, 1, site['npc'], state))
                        if number is None:
                            if seen or any(c['code'] == 23 for c in start):
                                raise ValueError('Nemona present with no battle due')
                            break
                        btl = nemona_btl(site['kind'], number, name)
                        if [c['params'] for c in start] != [[btl]] or seen != btl_rows[btl]:
                            raise ValueError(f'Nemona talk/placement mismatch {site["kind"]} {number} {name}')
                        item = ops[NEMONA[number][1]]['operand']
                        cmds = dispatch(result, kind, btl, state)
                        got = apply(cmds, dict(state, bag={}))['bag']
                        stays = any(c['params'] == ['BATTLE_LOSE_STAY'] for c in cmds)
                        if got != {item: NEMONA[number][3]} or DONE[number] not in state['flags'] or stays != (kind == 13):
                            raise ValueError(f'Nemona {number}: wrong {"loss" if kind == 13 else "win"} result')
                        if apply(dispatch(result, kind, btl, state), dict(state, bag={}))['bag']:
                            raise ValueError('Nemona reward is not once-only')
                        nemona += 1
    # bosses
    for key, written in m['boss']['writes'].items():
        state = apply(dispatch(boss_table, 20, key, new_state()), new_state())
        star = key in STAR_BOSSES
        if written not in state['flags'] or len(state['bag']) != int(star) or len(state['works']) != int(star):
            raise ValueError(f'boss {key}: wrong result')
        again = apply(dispatch(boss_table, 20, key, state), dict(state, bag={}))
        if again['bag']:
            raise ValueError(f'boss {key}: reward is not once-only')
    if B.sorted_trdata(files[L['trdata']]) != files[L['trdata']]:
        raise ValueError('TrainerData is not sorted')
    print(f'OK {m["stage"]} {profile}: {wins} gym win states, 8 loss/retry, {nemona} Nemona results, '
          f'{len(m["boss"]["writes"])} boss finishes, {len(sys_flags)} system flags')


def source_check():
    """Each reward item id and clear work appears together in one Violet event function."""
    import runpy
    from BG_lua import read_proto
    from violet_mother_script_registration import PARSER, parse_chunk
    blob = (w.PRIVATE / 'w25/violet_main_dynamic.blua').read_bytes()
    chunk = runpy.run_path(str(PARSER))['Chunk']
    protos = []
    for extent in parse_chunk(blob, chunk, [])[1]:
        words, constants = read_proto(blob, chunk, extent)
        loads = {(x >> 15) - 65535 for x, in struct.iter_unpack('<I', words) if x & 127 == 1}     # LOADI
        protos.append(({c for c in constants if isinstance(c, str)}, loads))

    def one(marker, item):
        hit = [p for p in protos if marker in p[0] and item in p[1]]
        if not hit:
            raise ValueError(f'{marker}: item {item} not found in Violet Lua')
        return hit[0]
    for kind, item in GYM_TM.items():
        one(clear_work(kind), item)
    for crew, item in STAR_TM.items():
        one(clear_work(crew, 'DAN'), item)
    for number, (_, item, qty, _, event) in NEMONA.items():
        strings, loads = one(f'rival_{number:02d}_hono_01', item)
        if 'SYS_GAMEOVER_FINISH_EV' not in strings or qty not in loads:
            raise ValueError(f'{event}: loss-tolerant battle or quantity not found')
    print('OK source: 8 gym, 5 Team Star and 3 Nemona rewards match Violet Lua')


# ------------------------------------------------------------------------------------------- mount and run
def stage_for(value):
    root = stage_dir(value['league_profile'], value['w25_gate'])
    raw = g._long(root / 'manifest.json').read_bytes()
    if w.sha(raw) != value['pg_sha256']:
        raise ValueError('PG stage identity changed')
    m = json.loads(raw)
    if m['w25_sha256'] != value['w25_sha256'] or value['w25_layout'] != 'field':
        raise ValueError('PG was built on a different W25 stage')
    for k, e in m['files'].items():
        body = g._long(root / 'romfs' / k).read_bytes()
        if (len(body), w.sha(body)) != (e['bytes'], e['sha256']):
            raise ValueError(f'PG staged file changed: {k}')
    return root, m


def mount(value, data):
    root, m = stage_for(value)
    if value.get('et_combined'):
        from W25b_run import mount as mount_gyms
    else:
        mount_gyms = W25_run.mount
    base = mount_gyms(value, data)
    mods = Path(data).resolve() / 'mods'
    romfs = Path('\\\\?\\' + str(mods / m['base_mod'] / 'romfs'))
    for k, e in m['files'].items():
        target = romfs / k
        if e['before']:
            if w.sha(target.read_bytes()) != e['before']:
                raise ValueError(f'Expected the lower copy before PG: {k}')
        else:
            for owner in mods.iterdir():
                other = Path('\\\\?\\' + str(owner / 'romfs' / k))
                if other.exists() and w.sha(other.read_bytes()) != e['sha256']:
                    raise ValueError(f'Conflicting file under PG: {owner.name}/{k}')
        target.parent.mkdir(parents=True, exist_ok=True)
        # W25/DK wrote private copies; a new file must not already exist in the base mod.
        with target.open('wb' if e['before'] else 'xb') as out:
            out.write(g._long(root / 'romfs' / k).read_bytes())
    return dict(mode='pg-progression', w25=base, stage=m['stage'], files=len(m['files']))


def saved_state(raw, layout, expect):
    import za_native_hotel_save_location_token as records
    from AS_run_w18_mega import BAG_KEY, BAG_WIDTH, MONEY_KEY

    def payload(key, width):
        _, headers = records.headers(raw, (*layout[:2], key), include_party=True, minimum_party_width=width)
        h = headers[key]
        if h.width != width:
            raise ValueError(f'Native save block width changed: {key:x}')
        return records.small_payload(raw, key, h, layout[0])
    on = set()
    for key in (EVENT_BLOCK, SYSTEM_BLOCK):
        on |= {h for h, v in struct.iter_unpack('<QB7x', payload(key, 0x8000)) if v == 1}
    works = dict(struct.iter_unpack('<QI4x', payload(WORK_BLOCK, 0x1000)))
    bag = payload(BAG_KEY, BAG_WIDTH)
    return dict(flags={n: w.fnv1a64(n) in on for n in expect['flags']},
                works={n: works.get(w.fnv1a64(n), 0) for n in expect['works']},
                items={str(i): struct.unpack_from('<I', bag, i * 16 + 4)[0] for i in expect['items']},
                money=struct.unpack('<I', payload(MONEY_KEY, 4))[0])


def judge(before, after, expect):
    wrong = []
    for phase, got in (('before', before), ('after', after)):
        want = expect[phase]
        for group in ('flags', 'works', 'items'):
            wrong += [f'{phase} {group} {k}={got[group][k]}' for k, v in want[group].items() if got[group][k] != v]
    delta = after['money'] - before['money']
    if (delta > 0) != expect['money_rises'] or delta < 0:
        wrong.append(f'money delta {delta}')
    return wrong


def run(path):
    from hashlib import sha256
    import run_unified_za_qa as qa
    from AS_run_w18_mega import QA, SAVE_MAIN, read_source
    from BO_check import SAVE_AUTH, contract, staged_main_path

    plan = json.loads(Path(path).read_bytes())
    value = plan['w6t_ingredient']
    if value['qa_label'] != plan['label']:
        raise ValueError('control label and QA label differ')
    stage_for(value)
    seed = plan.get('qa_save_seed')
    original = (QA / seed / SAVE_MAIN).read_bytes() if seed else read_source()
    if not seed and plan.get('supplied_save_seed') != 'lumiose-open-01':
        raise ValueError('Expected the Lumiose private seed')
    layout = contract()
    with staged_main_path().open('rb') as exe:
        ro_start = struct.unpack_from('<I', exe.read(256), 0x24)[0]
    with (w.PRIVATE / 'w9/za/main.rodata.bin').open('rb') as ro:
        ro.seek(SAVE_AUTH - ro_start)
        salt = ro.read(128)

    def authentic(raw):
        return len(salt) == 128 and sha256(salt[:64] + raw[:-32] + salt[64:]).digest() == raw[-32:]
    if not authentic(original):
        raise ValueError('Seed save authentication failed')
    expect = plan['pg_expect']
    before = saved_state(original, layout, expect)
    bad = [x for x in judge(before, before, dict(expect, after=expect['before'], money_rises=False))]
    if bad:
        raise ValueError(f'Seed save is not in the expected pre-state: {bad[:4]}')
    qa.LAYERS['w6t_ingredient'] = 'PG_progression'
    result = qa.main(path)
    if result:
        return result
    saved = (QA / plan['label'] / SAVE_MAIN).read_bytes()
    if not authentic(saved):
        raise ValueError('Post-run private save authentication failed')
    after = saved_state(saved, layout, expect)
    wrong = judge(before, after, expect)
    (QA / plan['label'] / 'PG-outcome.json').write_bytes(cl.json_bytes(
        dict(before=before, after=after, wrong=wrong, save_sha256=w.sha(saved))))
    return int(bool(wrong))


def dry_check(path):
    plan = json.loads(Path(path).read_bytes())
    value = plan['w6t_ingredient']
    _, m = stage_for(value)
    W25_run.stage_for(value)
    DK_run.verify(value['league_profile'], value['league_sha256'])
    import za_w4_area_layer
    za_w4_area_layer.route(value['area'], value['travel_position'])
    frames = [int(s.split(':')[0]) for s in plan['input'].split(',')]
    assert max(frames) < plan['stop_frame'] <= 15800 and len(plan['capture_frames']) <= 18
    print(json.dumps({'ok': True, 'stage': m['stage'], 'last_input': max(frames), 'stop': plan['stop_frame']}))


# --------------------------------------------------------------------------------------------------- specs
def specs():
    """a01: win QA-open Katy -> badge/work/TM -> save. c01: Continue that save -> no rematch, no second TM."""
    profile, gate = 'stock', 'qa-open'
    root = stage_dir(profile, gate)
    raw = g._long(root / 'manifest.json').read_bytes()
    m = json.loads(raw)
    dk_sha = w.sha((dk.STAGES / profile / 'manifest.json').read_bytes())
    actor = json.loads((dk.STAGES / profile / 'manifest.json').read_bytes())['actors'][0]
    donor = json.loads((HERE / 'DK_katy_cortondo_01-tf6.json').read_bytes())    # DK's Katy approach, battle, save
    tm = m['rewards'][str(GYM_TM['mushi'])]['za']
    flags = [dk.role_ids(actor['role'])['flag'], badge('mushi'), REACHED[2]]
    work = clear_work('mushi')

    def state(done):
        return dict(flags=dict(zip(flags, (done, done, False))), works={work: int(done)}, items={str(tm): int(done)})
    first = 'pg-badge-a01' + PARTY_SUFFIX
    labels = []
    for label, seed in ((first, None), ('pg-badge-c01' + PARTY_SUFFIX, first)):
        if seed is None:
            inputs, stop = donor['input'], 15800
            caps = [c for c in donor['capture_frames'] if c < 15600] + [15700]
        else:
            ev, caps, end = W25_run.schedule([('leader',), ('save',)], 0)
            inputs = W25_run.BOOT + ',' + ','.join(f'{t}:{b}:{n}' for t, b, n in sorted(ev))
            stop = end + 300
            caps = sorted({4220, 8900, 9600, *caps})
        value = dict(area='p1_wrld', travel_position=donor['w6t_ingredient']['travel_position'], w6t=m['base_stage'],
                     link_readonly_w4_assets=True, qa_label=label, league_profile=profile, league_sha256=dk_sha,
                     option=1, nemona_team='kusa', w25_gate=gate, w25_layout='field', w25_sha256=m['w25_sha256'],
                     pg_sha256=w.sha(raw))
        plan = dict(label=label, stop_frame=stop, capture_frames=caps[:18], input=inputs, trace_reads=True,
                    w6t_ingredient=value,
                    pg_expect=dict(flags=flags, works=[work], items=[tm], before=state(seed is not None),
                                   after=state(True), money_rises=seed is None))
        plan['qa_save_seed' if seed else 'supplied_save_seed'] = seed or 'lumiose-open-01'
        control = HERE / f'PG_{label}.json'
        control.write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')
        purpose = ('Hold until w6c-yng1-a10 (Fix 7) shows a trainer battle. ' + (
            'Continue the pg-badge-a01 save: Katy must not battle again; save must still hold the badge, '
            'WEVT clear work, exactly one Pounce TM and unchanged money.' if seed else
            'QA-open Katy: win, then save. Save must gain the Katy win, Bug Badge, WEVT_GYM_MUSHI_CLEAR=1, one '
            'Pounce TM and prize money; no badge-2 milestone. Run pg-badge-c01 afterwards from this save.'))
        cwd = HERE.as_posix()
        spec = dict(label=f'paldea-unified-za-{label}', purpose=purpose, cwd=cwd, timeout_seconds=2400,
                    command=[PY, '-B', f'{cwd}/PG_progression.py', '--stock', '--doubles', 'skip', '--w12', '03b',
                             '--run', control.as_posix()],
                    env={'PYTHONIOENCODING': 'utf-8', 'BX_SV_FIXTURE': '1'})
        out = HERE / f'PG_{label}-spec.json'
        out.write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
        labels.append(out.name)
    print('specs', labels)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for flag_name in ('--stage', '--check', '--source-check', '--specs', '--stock', '--compass', '--tf7', '--tf20', '--tf21', '--tf22'):
        p.add_argument(flag_name, action='store_true')
    p.add_argument('--gate', choices=('qa-open', 'production'), default='qa-open')
    p.add_argument('--option', type=int, choices=(1, 2, 3), default=1)
    p.add_argument('--doubles', choices=('skip', 'singles'))
    p.add_argument('--w12', choices=('03b',))
    p.add_argument('--run', type=Path)
    p.add_argument('--dry-check', type=Path)
    a = p.parse_args()
    profile = 'compass' if a.compass else 'stock'
    if a.run:
        return run(a.run)
    if a.dry_check:
        return dry_check(a.dry_check)
    if a.source_check:
        source_check()
    if a.stage:
        stage(profile, a.gate, a.option)
    if a.check:
        check(profile, a.gate, a.option)
    if a.specs:
        specs()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
