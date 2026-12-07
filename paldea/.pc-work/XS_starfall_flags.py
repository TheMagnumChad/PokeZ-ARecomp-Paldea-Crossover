"""XS: Starfall Street map-marker writers as an unmounted data layer (static only).

  python -B XS_starfall_flags.py check   self-test of the row patcher (no game data)
  python -B XS_starfall_flags.py stage   patch copies of the staged terminal rows -> private/xs-starfall-flags-01 (D: only)
  python -B XS_starfall_flags.py walk    static playthrough of the Starfall marker sequence: first step without a writer

Writers (SV truth from SI skeletons of ajito_<crew>_040 and team_0110..0190, see XS_starfall.md):
  * base clear (ajito_<crew>_040 hides DAN_<crew>): the first-clear branch of each kind-20 Starmobile result row
    `spn_pld_star_<base>_01` (PG rows and DG mirror rows) gets FSYS_YMAP_SCENARIO_DAN_<crew> = FALSE after the clear write.
  * fifth clear (team_0110 publishes DAN_FINAL): a copy of that branch is put first with the other four clears required,
    adding FSYS_YMAP_SCENARIO_DAN_FINAL = TRUE. First matching branch runs (W6C_trigger), so exactly one fires.
  * Penny win (port collapses team_0130..0190 into one battle): btl_pld_w6t_botan_01 victory row gets DAN_FINAL = FALSE
    (SV hides it at team_0160). DAN_FINAL_02/03 have no staged event and stay held.
Same mechanism as XG37 (command 8 after a positive anchor, conditions kept), widened to kind 20/12 rows.
"""
import copy
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = PRIVATE / 'xs-starfall-flags-01'
XG = Path('D:/Games/Paldea/temp/xg')
BOSS_REL = 'ik_event/bin/trigger/boss_battle/trigger_boss_battle_global.bin'
TRAINER_REL = 'ik_event/bin/trigger/trainer_battle/trigger_trainer_battle_global.bin'
SOURCES = {  # newest staged providers of the terminal rows (tf22 matches oz-ap2-tf22)
    BOSS_REL: PRIVATE / 'chatgpt/FR/PG/release/pg-progress-01-tf22-qa-open/stock/boss/romfs' / BOSS_REL,
    TRAINER_REL: PRIVATE / 'chatgpt/OZ/oz-ap2-tf22/romfs' / TRAINER_REL,
}
CREW_ORDER = ('AKU', 'HONOO', 'DOKU', 'FAIRY', 'KAKUTOU')
SV_040 = {c: f'ajito_{c.lower()}_040' for c in CREW_ORDER}
MARK = 'FSYS_YMAP_SCENARIO_DAN_'
PENNY_BTL, PENNY_WON = 'btl_pld_w6t_botan_01', 'CROSSOVER_W6T_BOTAN_01_WON'
# shortcut: Starmobile field spawners known from UT_team_star.md section 4 (only Segin placed); upgrade when the
# other four bases are staged.
FIELD_REACHABLE = {'spn_pld_star_segin_01', PENNY_BTL}


def setf(flag, value=True):
    return {'code': 8, 'params': [flag, 'TRUE' if value else 'FALSE']}


def cond(flag, on):
    return [{'name': 'flag_condition', 'op': 1 if on else 2, 'params': [flag]}]   # one cond per group; groups AND


def recipes():
    from DG_mirror_writers import STAR_BOSSES
    clears = {flag.split('_')[3]: (key, flag) for key, flag in STAR_BOSSES.items()}   # CROSSOVER_SV_DAN_<CREW>_CLEAR
    assert sorted(clears) == sorted(CREW_ORDER)
    out = []
    for crew in CREW_ORDER:
        key, clear = clears[crew]
        out.append(dict(file=BOSS_REL, kind=20, key=key, anchor=setf(clear), when=cond(clear, False),
                        append=[setf(MARK + crew, False)], sv_events=[SV_040[crew], 'team_0110'],
                        fifth=dict(conds=[cond(f, True) for c, (_, f) in clears.items() if c != crew],
                                   append=[setf(MARK + 'FINAL')])))
    out.append(dict(file=TRAINER_REL, kind=12, key=PENNY_BTL, anchor=setf(PENNY_WON), when=None,
                    append=[setf(MARK + 'FINAL', False)], sv_events=['team_0160'], fifth=None))
    return out


def _after_anchor(branch, anchor, additions):
    group = next(g for g in branch['cmds'] if anchor in g)
    i = group.index(anchor) + 1
    if group[i:i + len(additions)] != additions:
        group[i:i] = copy.deepcopy(additions)


def patch(rows, recipe):
    """Patch every row for the key (PG and DG both carry one). Refuse a missing row or an ambiguous branch."""
    out = copy.deepcopy(rows)
    hits = [r for r in out if r['kind'] == recipe['kind'] and (r['params'] or []) == [recipe['key']]]
    if not hits:
        raise ValueError(f"{recipe['key']}: no kind-{recipe['kind']} row")
    extra = recipe['fifth']['conds'] if recipe['fifth'] else []
    for row in hits:
        base = [i for i, b in enumerate(row['branches'])
                if any(recipe['anchor'] in g for g in b['cmds'])
                and (recipe['when'] is None or recipe['when'] in b['conds'])
                and not any(c in b['conds'] for c in extra)]
        if len(base) != 1:
            raise ValueError(f"{recipe['key']}: expected one anchored branch, got {len(base)}")
        i = base[0]
        branch = row['branches'][i]
        _after_anchor(branch, recipe['anchor'], recipe['append'])
        if recipe['fifth']:
            five = copy.deepcopy(branch)
            five['conds'] = branch['conds'] + extra
            _after_anchor(five, recipe['append'][-1], recipe['fifth']['append'])
            if i == 0 or row['branches'][i - 1] != five:
                row['branches'].insert(i, five)
    return out


MAP_REL = 'ik_event/bin/trigger/map/trigger_map_t2.bin'
YARD, HUNT = 'npc_pld_tz_yard', 'PLD_TZ_HUNT'
TZ_MAP = PRIVATE / 'tz-open-06/mods/ek5/romfs' / MAP_REL          # newest TZ chain stage (VB)


def xg_reveal():
    """XG37's common_0310 proxy insertion (phase-writers.json, TZ yard row)."""
    doc = json.loads((PRIVATE / 'xg-travel-unlock-06/phase-writers.json').read_text(encoding='utf-8'))
    rec, = [i for i in doc['insertions'] if i['provider'] == 'TZ_story.py']
    return rec['anchor'], rec['append_after_anchor']


def reveal_guard(rows, anchor, additions):
    """XG's reveal with a guard: DAN_<crew> is published only while that crew's clear is off. Commands carry no
    conditions, so the hunt branch is expanded into 32 mutually exclusive copies (one per set of cleared crews)."""
    out = copy.deepcopy(rows)
    crews = [c for c in CREW_ORDER if setf(MARK + c) in additions]
    assert len(crews) == 5
    hits = [r for r in out if r['kind'] == 1 and r['params'] == [YARD]]
    if len(hits) != 1:
        raise ValueError(f'{YARD}: expected one talk row, got {len(hits)}')
    row = hits[0]
    clear = {c: f'CROSSOVER_SV_DAN_{c}_CLEAR' for c in crews}
    if any(cond(clear[crews[0]], True) in b['conds'] or cond(clear[crews[0]], False) in b['conds'] for b in row['branches']):
        return out                                                    # already guarded
    base = [i for i, b in enumerate(row['branches']) if any(anchor in g for g in b['cmds'])]
    if len(base) != 1:
        raise ValueError(f'{YARD}: expected one hunt branch, got {len(base)}')
    i = base[0]
    branch = row['branches'][i]
    _after_anchor(branch, anchor, additions)                          # XG37's insertion, idempotent
    copies = []
    for mask in range(32):
        done = {c for n, c in enumerate(crews) if mask >> n & 1}
        b = copy.deepcopy(branch)
        b['conds'] = branch['conds'] + [cond(clear[c], c in done) for c in crews]
        b['cmds'] = [[c for c in g if c not in [setf(MARK + d) for d in done]] for g in b['cmds']]
        copies.append(b)
    row['branches'][i:i + 1] = copies
    return out


def writes(rows):
    return {(c['params'][0], c['params'][1]) for r in rows for b in r['branches'] for g in b['cmds'] for c in g
            if c['code'] == 8 and c['params'] and len(c['params']) == 2}


def check():
    rs = recipes()
    clear = 'CROSSOVER_SV_DAN_AKU_CLEAR'
    pg = {'kind': 20, 'params': ['spn_pld_star_segin_01'], 'branches': [
        {'conds': [cond(clear, False)], 'cmds': [[setf(clear), {'code': 25, 'params': ['TM', '1']}]]},
        {'conds': [[{'name': 'force_condition', 'op': None, 'params': None}]], 'cmds': [[setf(clear)]]}]}
    other = {'kind': 20, 'params': ['x'], 'branches': []}
    r = rs[0]
    got = patch([other, pg], r)
    b = got[1]['branches']
    assert len(b) == 3 and b[0]['conds'][:1] == [cond(clear, False)] and len(b[0]['conds']) == 5
    assert b[0]['cmds'][0] == [setf(clear), setf(MARK + 'AKU', False), setf(MARK + 'FINAL'), pg['branches'][0]['cmds'][0][1]]
    assert b[1]['cmds'][0] == [setf(clear), setf(MARK + 'AKU', False), pg['branches'][0]['cmds'][0][1]]
    assert b[2] == pg['branches'][1] and got[0] == other
    assert patch(got, r) == got, 'not idempotent'
    for bad in ([other], [pg, {**pg, 'branches': pg['branches'][:1] * 2}]):
        try:
            patch(bad, r)
        except ValueError:
            continue
        raise AssertionError('accepted a missing or ambiguous target')
    penny = {'kind': 12, 'params': [PENNY_BTL], 'branches': [
        {'conds': [[{'name': 'force_condition', 'op': None, 'params': None}]], 'cmds': [[setf(PENNY_WON)]]}]}
    assert patch([penny], rs[-1])[0]['branches'][0]['cmds'][0] == [setf(PENNY_WON), setf(MARK + 'FINAL', False)]
    hunt = setf(HUNT)
    adds = [setf(MARK + c) for c in CREW_ORDER] + [setf('FSYS_YMAP_SCENARIO_GYM_DENKI')]
    yard = {'kind': 1, 'params': [YARD], 'branches': [
        {'conds': [cond('PLD_TZ_REST', True), cond(HUNT, False)], 'cmds': [[{'code': 3, 'params': []}, hunt, {'code': 6, 'params': []}]]}]}
    g = reveal_guard([yard], hunt, adds)[0]['branches']
    assert len(g) == 32 and reveal_guard([{**yard, 'branches': g}], hunt, adds)[0]['branches'] == g
    none, aku = g[0], g[1]                                            # mask 0: nothing cleared; mask 1: AKU cleared
    assert none['cmds'][0] == [yard['branches'][0]['cmds'][0][0], hunt, *adds, yard['branches'][0]['cmds'][0][2]]
    assert setf(MARK + 'AKU') not in aku['cmds'][0] and setf(MARK + 'HONOO') in aku['cmds'][0]
    assert cond('CROSSOVER_SV_DAN_AKU_CLEAR', True) in aku['conds'] and len({str(b['conds']) for b in g}) == 32
    return rs


def sha(data):
    return hashlib.sha256(data).hexdigest()


def stage():
    import W6C_trigger as trigger
    from UT_team_star import replace_rows
    rs = check()
    files = {}
    for rel, src in SOURCES.items():
        raw = src.read_bytes()
        rows = trigger.rows(raw)
        new = rows
        for r in rs:
            if r['file'] == rel:
                new = patch(new, r)
        out = replace_rows(raw, {i: row for i, row in enumerate(new) if row != rows[i]})
        if trigger.rows(out) != new:
            raise ValueError(f'{rel}: readback differs')
        target = OUT / 'romfs' / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(out)
        files[rel] = dict(source=str(src), source_sha256=sha(raw), sha256=sha(out), rows=len(new),
                          changed=sum(a != b for a, b in zip(rows, new)))
    anchor, additions = xg_reveal()
    raw = TZ_MAP.read_bytes()
    rows = trigger.rows(raw)
    new = reveal_guard(rows, anchor, additions)
    out = replace_rows(raw, {i: r for i, r in enumerate(new) if r != rows[i]})
    if trigger.rows(out) != new:
        raise ValueError(f'{MAP_REL}: readback differs')
    target = OUT / 'romfs' / MAP_REL
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(out)
    files[MAP_REL] = dict(source=str(TZ_MAP), source_sha256=sha(raw), sha256=sha(out), rows=len(new),
                          changed=1, supersedes='XG37 TZ_story.py insertion (guarded copy, 32 branches)')
    manifest = dict(layer=OUT.name, mounted=False, native_verified=False,
                    reveal_guard=dict(row=YARD, anchor=anchor, additions=additions,
                                      rule='DAN_<crew> TRUE only while CROSSOVER_SV_DAN_<crew>_CLEAR is off'),
                    note='apply after PG/DG/UT boss rows and the Penny victory row are composed; recipes are the '
                         'durable form, romfs copies are previews of the tf22 sources',
                    recipes=rs, files=files)
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    for rel, f in files.items():
        print(f"{rel}: {f['changed']} rows changed of {f['rows']}")


def steps():
    with (XG / 'paldea-marker-sequences.tsv').open(encoding='utf-8', newline='') as s:
        rows = [r for r in csv.DictReader(s, delimiter='\t') if r['story'] == 'Starfall Street']
    crew = [r for c in CREW_ORDER for r in rows if r['marker_id'] == f'DAN_{c}']
    final = sorted((r for r in rows if r['marker_id'].startswith('DAN_FINAL')), key=lambda r: int(r['source_order']))
    return crew + final


def walk():
    import W6C_trigger as trigger
    staged, reach_staged, xs, reach_xs = set(), set(), set(), set()
    for rel, src in SOURCES.items():
        for row in trigger.rows(src.read_bytes()):
            w = writes([row])
            staged |= w
            reach_staged |= w if (row['params'] or [None])[0] in FIELD_REACHABLE else set()
        for row in trigger.rows((OUT / 'romfs' / rel).read_bytes()):
            w = writes([row])
            xs |= w
            reach_xs |= w if (row['params'] or [None])[0] in FIELD_REACHABLE else set()
    xg = {(c['params'][0], c['params'][1]) for i in json.loads(
        (PRIVATE / 'xg-travel-unlock-06/phase-writers.json').read_text(encoding='utf-8'))['insertions']
        for c in i['append_after_anchor']}
    seq = steps()

    def first(have):
        for r in seq:
            if (r['marker_flag'], 'TRUE' if r['action'] == 'ACTIVE' else 'FALSE') not in have:
                return f"{r['event']} {r['action']} {r['marker_flag']}"
        return 'none (all steps have a writer)'
    print(f'{len(seq)} Starfall marker steps (crew order {"/".join(CREW_ORDER)}, then finale source order)')
    print('staged only:          ', first(staged))
    print('staged + XG37:        ', first(staged | xg))
    print('staged + XG37 + XS:   ', first(xs | xg))
    print('  ...field-reachable: ', first(reach_xs | xg))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if cmd == 'check':
        print(f'{len(check())} recipes self-checked')
    elif cmd == 'stage':
        stage()
    elif cmd == 'walk':
        walk()
    else:
        sys.exit(__doc__)
