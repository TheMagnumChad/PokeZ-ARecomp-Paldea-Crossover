"""HS Levincia: SV "Where in Levincia Is Mr. Walksabout?" three-view stream test, replacing the W25b town search.

Static builder only (no game launch, lock, compiler or host build). Output goes to private D: (chatgpt/HS/r1).

SV rule (read from Violet main.blua by `rule`, pinned in VIEWS / CURSOR below):
  * Gym_denki_uiCursor's view table (a static _hx_tab_array of three records) gives per round: objName (the
    principal), sceneName (first/second/third_training), eventWork (WEVT_GYM_DENKI_TEST_NPC_01/02), playerPos,
    cameraPos and cameraAng (pitch, yaw, roll in degrees; the camera looks down -Z), hideObjNames, objAnim and
    isHeadOnly. No FOV is authored: the view setter writes only position and rotation, so SV uses the event
    camera's default projection.
  * Hit test (cursor class): every FieldNpc/FieldNpcPokemon in the training scene is a candidate. Each anchor is
    its root position + (0, h, 0), h = 0.2 m when the object name contains "poke", else 1.0 m (third view: the
    principal rides event_obj_boat01_move02, attached to joint1 at (1.8906, 0.983, -3.669), yaw -pi/2). The
    anchor is projected by the live camera. The pick is the nearest candidate whose screen distance is below
    50 * (1 + zoom) px; zoom 0..1 steps every 15 frames over 60 frames while held and pulls the camera to
    0.5 of its distance from the cursor target. No candidate in range means no pick (cursor stays).
  * Judgement: the attempt counter increments; the camera flies to 3.0 m from the anchor. A decoy plays
    PLAY_GYM_ELEC_INCORRECT_ANSWER and gym_denki_020_denki_26 + _27, zooms back out to the view pose and returns
    to Search: unlimited retries in the same view. The principal plays CORRECT_ANSWER, turns (head only when
    isHeadOnly) and ends the view. UI_SP_2 (Retire) leaves the test.
HS stage (layers on HH + W25b with the same release name, so PG composes unchanged):
  * Mr. Walksabout (Clavell) per round stays at SV's principal position (W25b denki_round{r}).
  * The six synthetic W25b decoys (+-1.6 m) are replaced by SV's own human bystanders of each training scene at
    their SV positions (36 actors: the two W25b decoy names per round are relocated, the rest are new). Each
    shows only while its round's ROUND{r}_FOUND is off. Talking to one during its round gives SV's wrong lines
    (26/27) and leaves the round open (SV retry); outside the round it idles.
  * Iono's round openers also set CROSSOVER_SV_GYMTEST_DENKI_VIEW{r}_OPEN (system bridge flags). The mh-20 plan
    (MH20_denki_view.md) forces the SV camera pose while VIEW{r}_OPEN is on and ROUND{r}_FOUND is off, runs the
    cursor/hit test above and fires the stock talk on the resolved NPC, so host and talk paths share one branch.
    Without the host the same branches are reached by walking to and talking to the picked NPC.
  Open: SV's Pokemon bystanders (npc_gym_denki_poke_*) are hit candidates in SV but are not placed (species not
  read); the moving boat is not ported (view-3 principal stands at his scene root); hideObjNames 'pokecen_woman'
  (view 2) has no Z-A counterpart.

  HS_levincia.py rule                                             (decode + compare with the pins)
  HS_levincia.py regions                                          (static hit-region fixture, nominal FOV)
  HS_levincia.py --stock --tf7 --doubles skip --w12 03b build
  HS_levincia.py --stock --tf7 --doubles skip --w12 03b check
  HS_levincia.py specs                                            (D:/Games/Paldea/temp/hs + hs-ready.txt)
"""
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import IR_tf21 as IR

HERE = Path(__file__).resolve().parent
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
ROOT = PRIVATE / ('chatgpt/HS/r1' + IR.SUFFIX)
CH = PRIVATE / 'chatgpt/CH/stock-04-gated'
OUT = IR.out('hs')
READY = IR.ready('hs-ready.txt')
REPLACE = IR.ready('hs-replacements.txt')
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
FLAGS = ['--stock', IR.FLAG, '--doubles', 'skip', '--w12', '03b']

# ---------------------------------------------------------------------------------------------- SV pins
VIEW_CLASS, VIEW_TABLE = 'CF8840A722B5C4365', 'SCCC84FA2E73F4D35'
CURSOR_CLASS = 'C198497B2606840A7'
VIEWS = {
    1: dict(objName='event_npc_gym_denki_020_first_principal', sceneName='first_training',
            eventWork='WEVT_GYM_DENKI_TEST_NPC_01', objAnim=47, isHeadOnly=True,
            playerPos=[4052.064, 42.75, -2538.979], cameraPos=[4041.98, 46.25, -2509.83],
            cameraAng=[-7.06, -36.04, 0], hideObjNames=[]),
    2: dict(objName='event_npc_gym_denki_020_second_principal', sceneName='second_training',
            eventWork='WEVT_GYM_DENKI_TEST_NPC_02', objAnim=0, isHeadOnly=None,   # nil (falsy): body turn
            playerPos=[4109.183, 42.743, -2777.879], cameraPos=[4085.45, 52.1, -2774.34],
            cameraAng=[-20.23, -71.3, -0.0], hideObjNames=['pokecen_woman']),
    3: dict(objName='event_npc_gym_denki_020_third_principal', sceneName='third_training',
            eventWork=None, objAnim=47, isHeadOnly=True,
            playerPos=[4103.114, 45.23, -2636.635], cameraPos=[4119.62, 66.56, -2611.79],
            cameraAng=[-44.93, 31.9, -0.0], hideObjNames=[]),
}
# Cursor statics (C198497B2606840A7): radius base, zoom distance ratio, zoom frames, anchor heights.
CURSOR_STATICS = {'S3BF59E9071AF8C10': 50, 'S303B89B5CFBD8033': 0.5, 'SEDF277E63C8240FB': 60,
                  'SBEA5C39BEAF512FE': 0.2, 'S558E6CE49363CBE2': 1.0}
CURSOR = dict(radius_px=50, radius_zoom_gain=1.0, zoom_ratio=0.5, zoom_frames=60, zoom_step_frames=15,
              anchor_poke_m=0.2, anchor_npc_m=1.0, judge_focus_m=3.0, judge_move_s=1.0,
              boat='event_obj_boat01_move02', boat_joint='joint1', boat_offset=[1.8906039, 0.983, -3.669],
              boat_yaw=-0.5 * math.pi, wrong=['gym_denki_020_denki_26', 'gym_denki_020_denki_27'],
              retry='unlimited (state returns to Search)', retire='UI_SP_2', fov='not authored (event camera default)')
ROUND_ORDER = ('first', 'second', 'third')

KEY = 'denki'
TALKED = 'CROSSOVER_W25_DENKI_TALKED'
FOUND = lambda r: f'CROSSOVER_W25_DENKI_ROUND{r}_FOUND'            # noqa: E731
VIEW = lambda r: f'CROSSOVER_SV_GYMTEST_DENKI_VIEW{r}_OPEN'        # noqa: E731
PASSED = 'CROSSOVER_SV_GYMTEST_DENKI_PASSED'
BADGE = 'FSYS_YMAP_SCENARIO_GYM_CLEAR_DENKI'
KUSA_DONE = ['CROSSOVER_SV_GYMTEST_KUSA_PASSED', 'FSYS_YMAP_SCENARIO_GYM_CLEAR_KUSA']
WON = lambda t: f'CROSSOVER_W6T_DK_{t.upper()}_WON'                # noqa: E731
DONOR = {'tr0440_backpacker': 'backpacker', 'tr0400_ol': 'ol', 'tr0630_s_youthm': 'sch_young_m',
         'tr0680_s_youthf': 'sch_young_f', 'tr0730_infantf': 'sch_infant_f', 'tr0750_childf': 'sch_child_f',
         'tr0760_youthm': 'sch_young_m', 'tr0770_youthf': 'sch_young_f', 'tr0780_adultm': 'musician',
         'tr0790_adultf': 'ol', 'tr0800_middlem': 'sch_senior_m', 'tr0810_middlef': 'sch_senior_f'}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def _long(p):
    return Path('\\\\?\\' + str(Path(p).resolve()))


# ---------------------------------------------------------------------------------------------- SV rule
def _tokens(f, code):
    """Value stream of a static initializer slice: strings, ints, floats, bools (UNM folds into the last)."""
    out = []
    for i in code:
        op = i & 0x7f
        if op == 3:                                   # LOADK
            out.append(f.k[i >> 15])
        elif op == 1:                                 # LOADI
            out.append((i >> 15) - 65535)
        elif op == 2:                                 # LOADF
            out.append(float((i >> 15) - 65535))
        elif op in (5, 7):                            # LOADFALSE / LOADTRUE
            out.append(op == 7)
        elif op == 49 and out and isinstance(out[-1], (int, float)) and not isinstance(out[-1], bool):   # UNM
            out[-1] = -out[-1]
    return out


def _views(f, init):
    ks = init.k
    start = next(pc for pc, i in enumerate(init.code) if i & 0x7f == 3 and ks[i >> 15] == VIEW_TABLE)
    end = next(pc for pc, i in enumerate(init.code) if pc > start and i & 0x7f == 3 and
               isinstance(ks[i >> 15], str) and ks[i >> 15] in ('CB0DD237C39C4F0E5',))
    tok = _tokens(init, init.code[start:end])
    fields = ('objName', 'objAnim', 'isHeadOnly', 'sceneName', 'eventWork', 'playerPos', 'cameraPos', 'cameraAng',
              'hideObjNames')
    recs, i = [], 0
    while i < len(tok):
        if tok[i] == '__fields__':
            i += 1 + 2 * len(fields)                  # key, True pairs
            rec = {}
            while i < len(tok) and tok[i] != '__fields__':
                k = tok[i]
                if k in ('playerPos', 'cameraPos', 'cameraAng'):
                    rec[k] = [v for v in tok[i + 1:i + 4]]
                    i += 4
                elif k == 'hideObjNames':
                    j, names = i + 1, []
                    while j < len(tok) and tok[j] != '__fields__':
                        if isinstance(tok[j], str) and tok[j] not in ('_hx_tab_array', 'length'):
                            names.append(tok[j])
                        j += 1
                    rec[k], i = names, j
                elif k in fields:
                    if i + 1 < len(tok) and tok[i + 1] in fields:      # nil value (LOADNIL is not a token)
                        rec[k], i = None, i + 1
                    else:
                        rec[k], i = tok[i + 1], i + 2
                else:
                    i += 1
            recs.append(rec)
        else:
            i += 1
    return recs


def _norm(v):
    if isinstance(v, dict):
        return {str(k): _norm(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_norm(x) for x in v]
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return round(float(v), 6) + 0.0
    return v


def _strs(o, out):
    if isinstance(o, dict):
        for x in o.values():
            _strs(x, out)
    elif isinstance(o, (list, tuple)):
        for x in o:
            _strs(x, out)
    elif isinstance(o, str):
        out.add(o)
    return out


def _statics(init, cls, want):
    ks, code, got = init.k, init.code, {}
    for pc in range(len(code) - 4):
        a, b, c, d = code[pc:pc + 4]
        if a & 0x7f == 3 and ks[a >> 15] == cls and c & 0x7f == 3 and ks[c >> 15] in want:
            v = _tokens(init, [d])
            if v:
                got[ks[c >> 15]] = v[0]
    return got


def rule():
    """Decode the three SV view records, the cursor statics and the hit/judge shape from Violet main.blua."""
    import HH_lua54 as L
    import W25_inventory as I
    from W9_archive import Game
    from sv_source import fixture_or_selected
    with Game('sv', source=fixture_or_selected()) as game:
        blob = I.lua_strings(game)[0]
    f = L.load(blob)
    protos = [g for _, g in L.walk(f)]
    init = next(g for g in protos if VIEW_TABLE in g.k and 'first_training' in g.k)
    recs = _views(f, init)
    statics = _statics(init, CURSOR_CLASS, set(CURSOR_STATICS))
    strs = lambda g: {k for k in g.k if isinstance(k, str)}                      # noqa: E731
    lt = L.OPS.index('LT')
    nearest = [g for g in protos if {'length', 'vec2'} <= strs(g) and sum(i & 0x7f == lt for i in g.code) >= 2
               and 'S004AE29F555A1639' in strs(g)]
    anchor = [g for g in protos if 'poke' in g.k and {'SBEA5C39BEAF512FE', 'S558E6CE49363CBE2'} <= strs(g)]
    wrong = [g for g in protos if set(CURSOR['wrong']) <= strs(g) and 'S65DEA067A97CA788' in strs(g)]
    judge = [g for g in protos if {'isHeadOnly', 'Search'} <= strs(g) and 3.0 in g.k]
    boat = [g for g in protos if CURSOR['boat'] in g.k and 'joint1' in g.k and 1.8906039 in g.k]
    setter = [g for g in protos if {'cameraPos', 'cameraAng', 'sceneName', 'hideObjNames'} <= strs(g)]
    fov = [g for g in setter if strs(g) & {'fov', 'FOV', 'fieldOfView', 'Fov'}]
    got = {i + 1: r for i, r in enumerate(recs)}
    want = VIEWS
    facts = dict(views=got, cursor_statics=statics, nearest_rule=len(nearest), anchor_rule=len(anchor),
                 wrong_lines=len(wrong), judge=len(judge), boat=len(boat), view_setter=len(setter),
                 fov_in_setter=len(fov))
    ok = (_norm(got) == _norm(want) and statics == CURSOR_STATICS and nearest and anchor and wrong and judge and boat
          and setter and not fov)
    facts['ok'] = bool(ok)
    if not ok:
        raise ValueError(f'SV Levincia view rule changed: {json.dumps(facts, default=str)[:1500]}')
    return facts


# ---------------------------------------------------------------------------------------------- hit regions
def _basis(ang):
    p, y = math.radians(ang[0]), math.radians(ang[1])
    fwd = (-math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p))
    right = (math.cos(y), 0.0, -math.sin(y))
    up = (right[1] * fwd[2] - right[2] * fwd[1], right[2] * fwd[0] - right[0] * fwd[2],
          right[0] * fwd[1] - right[1] * fwd[0])
    return fwd, right, up


def anchor(name, xyz):
    h = CURSOR['anchor_poke_m'] if 'poke' in name else CURSOR['anchor_npc_m']
    return [xyz[0], xyz[1] + h, xyz[2]]


def regions(view, placements, *, fov_y=50.0, size=(1920, 1080), zoom=0.0, cam=None):
    """SV hit regions for one view: [(name, sx, sy, radius, depth)] for anchors in front of the camera.
    fov_y and size are the live camera's (the host passes them); SV authors neither."""
    v = VIEWS[view]
    cam = cam or v['cameraPos']
    fwd, right, up = _basis(v['cameraAng'])
    w, h = size
    k = (h / 2) / math.tan(math.radians(fov_y) / 2)
    out = []
    for name, xyz in placements.items():
        a = anchor(name, xyz)
        d = [a[i] - cam[i] for i in range(3)]
        z = sum(d[i] * fwd[i] for i in range(3))
        if z <= 0.05:
            continue
        x, y = sum(d[i] * right[i] for i in range(3)), sum(d[i] * up[i] for i in range(3))
        out.append((name, w / 2 + k * x / z, h / 2 - k * y / z, CURSOR['radius_px'] * (1 + zoom), z))
    return out


def pick(regs, x, y):
    """SV rule: nearest candidate whose screen distance is below the radius; None when none is in range."""
    best, dist = None, None
    for name, sx, sy, r, _ in regs:
        dd = math.hypot(sx - x, sy - y)
        if dd < r and (dist is None or dd < dist):
            best, dist = name, dd
    return best


def judge(view, name):
    if name is None:
        return 'none'
    return 'correct' if name == VIEWS[view]['objName'] else 'decoy'


def sv_actors():
    """SV training-scene actors per view: {view: {name: (xyz, template)}} (roots, humans and Pokemon)."""
    from W25b_positions import SCENES, _objects
    from W9_archive import Game
    from sv_source import fixture_or_selected
    out = {}
    with Game('sv', source=fixture_or_selected()) as game:
        for r in (1, 2, 3):
            rows = {}
            for name, pose, depth, o in _objects(game, SCENES[f'denki_{r}']):
                if depth or not name.startswith(('event_npc_', 'npc_')) or not pose or pose[2] is None:
                    continue
                ss = _strs({k: v for k, v in o.items() if k != 'children'}, set())
                tpl = next((t for t in DONOR if t in ss), 'tr0080_principal' if name.endswith('_principal') else
                           'pokemon' if 'poke' in name else None)
                rows[name] = ([round(float(c), 4) for c in pose[2]], tpl)
            out[r] = rows
    return out


def regions_fixture():
    actors = sv_actors()
    report = {}
    for r in (1, 2, 3):
        pl = {n: xyz for n, (xyz, _) in actors[r].items()}
        principal = VIEWS[r]['objName']
        assert principal in pl and sum(n.endswith('_principal') for n in pl) == 1
        regs = regions(r, pl)
        by = {n: (sx, sy) for n, sx, sy, *_ in regs}
        on = {n for n, (sx, sy) in by.items() if 0 <= sx < 1920 and 0 <= sy < 1080}
        if principal in by:
            px, py = by[principal]
            assert judge(r, pick(regs, px, py)) == 'correct'
            assert pick(regs, px + 2000, py) is None and judge(r, None) == 'none'
            zoomed = regions(r, pl, zoom=1.0)
            assert all(z[3] == 2 * CURSOR['radius_px'] for z in zoomed)
        decoy = next((n for n in by if n != principal), None)
        if decoy:
            assert judge(r, pick(regs, *by[decoy])) in ('decoy', 'correct')
        overlap = [(a, b) for a, (ax, ay) in by.items() for b, (bx, by_) in by.items()
                   if a < b and math.hypot(ax - bx, ay - by_) < CURSOR['radius_px']]
        report[r] = dict(candidates=len(pl), in_front=len(by), on_screen_at_50deg=len(on),
                         principal_on_screen=principal in on,
                         principal_px=[round(c) for c in by.get(principal, (float('nan'),) * 2)],
                         overlapping_pairs=len(overlap))
    return report


# ---------------------------------------------------------------------------------------------- install
def plan_actors(actors=None):
    """HS decoys: SV human bystanders per view. The first two take W25b's decoy names (relocated)."""
    actors = actors or sv_actors()
    out = []
    for r in (1, 2, 3):
        humans = [(n, xyz, tpl) for n, (xyz, tpl) in actors[r].items()
                  if n.startswith('event_npc_') and not n.endswith('_principal')]
        for i, (n, xyz, tpl) in enumerate(humans):
            name = f'denki_decoy_{r}{i + 1}' if i < 2 else f'denki_sv{r}_{n.rsplit("_", 1)[1]}'
            out.append(dict(round=r, name=name, sv=n, xyz=xyz, donor=DONOR.get(tpl, 'backpacker'), template=tpl))
    return out


def install(g, event):
    """HH (and with it W25b, menu backend) plus the HS Levincia replacing the town search. Idempotent."""
    import HH_sunflora as HH
    import W25b_tests as b2
    import W6C_build as B
    if getattr(g, '_HS', None):
        return g._HS
    state = HH.install(g, event)
    g._HS = state
    actors = sv_actors()
    decoys = plan_actors(actors)
    state['hs_decoys'] = decoys
    names = {d['name'] for d in decoys}
    for a in g.ACTORS:
        if a['name'] in names:
            a['pos'] = ('sv', f'hs_{a["name"]}', None)
            a['donor'] = next(d['donor'] for d in decoys if d['name'] == a['name'])
    have = {a['name'] for a in g.ACTORS}
    for d in decoys:
        if d['name'] not in have:
            g.ACTORS.append(dict(gym=KEY, name=d['name'], kind='talk', donor=d['donor'],
                                 pos=('sv', f'hs_{d["name"]}', None)))
    g.HOOK['system_flags'] = list(g.HOOK.get('system_flags', ())) + [VIEW(r) for r in (1, 2, 3)]
    sv_hook = g.HOOK['sv']

    def sv(svd, za):
        out = sv_hook(svd, za)
        for d in decoys:
            state['pos'][f'hs_{d["name"]}'] = d['xyz']
        for r in (1, 2, 3):
            if any(abs(a - b) > 0.01 for a, b in zip(state['pos'][f'denki_round{r}'], actors[r][VIEWS[r]['objName']][0])):
                raise ValueError(f'W25b round {r} is not at the SV principal position')
        return out
    g.HOOK['sv'] = sv
    original_scripts = b2.scripts

    def scripts(g_, st, s, ids):
        original_scripts(g_, st, s, ids)
        if st is state:
            _denki(g_, st, s, ids)
    b2.scripts = scripts
    original_placement = B.build_placement

    def build_placement(members, asset_ids, *, base=None, **kw):
        gates = {f'npc_pld_w25_{d["name"]}': FOUND(d['round']) for d in decoys}
        append = B._schema_append

        def gated(key, edit, *, base=None):
            def edit2(v):
                rows = edit(v)
                for row in (r for grp in v.get('values', ()) for r in grp['root']) if key == 'placement' else ():
                    if row.get('id') in gates and len(row['appearingConditionList']) == 1:
                        row['appearingConditionList'][0]['element'] = [{'param': [{
                            'condition': 'flag_condition', 'op': 2, 'param': [gates[row['id']]]}]}]
                        state.setdefault('hs_gated', set()).add(row['id'])
                return rows
            return append(key, edit2, base=base)
        B._schema_append = gated
        try:
            return original_placement(members, asset_ids, base=base, **kw)
        finally:
            B._schema_append = append
    B.build_placement = build_placement
    manifest_hook = g.HOOK['manifest']

    def manifest(m, f):
        out = manifest_hook(m, f)
        m['hs'] = dict(
            replaces='W25b Levincia town search (two synthetic +-1.6 m decoys per round)',
            views={r: dict(v, principal_actor=f'denki_walksabout_{r}') for r, v in VIEWS.items()},
            cursor=CURSOR, view_flags=[VIEW(r) for r in (1, 2, 3)], found=[FOUND(r) for r in (1, 2, 3)],
            decoys=[{k: d[k] for k in ('round', 'name', 'sv', 'xyz', 'donor')} for d in decoys],
            gated=sorted(state.get('hs_gated', ())), sv_rule_facts=state.get('hs_facts'),
            host='MH20_denki_view.md (camera pose + cursor hit test, plan only)',
            open=['SV Pokemon bystanders (npc_gym_denki_poke_*) are SV hit candidates; not placed (species unread)',
                  'view-3 boat (event_obj_boat01_move02) not ported; principal at his scene root',
                  "hideObjNames 'pokecen_woman' (view 2) has no Z-A counterpart",
                  'SV FOV is the event camera default (not authored); the host uses the live Z-A camera FOV'])
        return out
    g.HOOK['manifest'] = manifest
    return state


def _denki(g, state, s, ids):
    """Iono's round openers set VIEW{r}_OPEN; new SV bystanders get the W25b decoy rows (SV retry)."""
    on, off, SET, branch = g.on, g.off, g.SET, g.branch
    W = lambda n: ids[n]['flag']                                                  # noqa: E731
    opener = {1: [], 2: [on(W('gym_denki_02'))], 3: [on(W('gym_denki_04'))]}
    rows = s.rows['denki_iono']['branches']
    hit = set()
    for br in rows:
        for r, cond in opener.items():
            if json.dumps(br['conds']) == json.dumps(cond) and r not in hit:
                br['cmds'][0].insert(0, SET(VIEW(r)))
                hit.add(r)
    if hit != {1, 2, 3}:
        raise ValueError(f'Iono round openers not found: {sorted(hit)}')
    gate = {1: [on(TALKED)], 2: [on(W('gym_denki_02'))], 3: [on(W('gym_denki_04'))]}
    for d in state['hs_decoys']:
        dn = d['name']
        s.npc(dn, branch(gate[d['round']] + [off(FOUND(d['round']))], s.talk(dn, *CURSOR['wrong'])),
              branch([], s.talk(dn, 'denki_decoy_idle')))


# ---------------------------------------------------------------------------------------------- fixture
def scenario(mc):
    """Static replay of the HS rule on the staged trigger tables (replaces W25b_fixture.scenario_denki)."""
    import W25b_fixture as fx
    mc.reset()
    fx.refuse(mc, 'denki')
    names = {a['name'] for a in mc.m['actors'] if a['gym'] == 'denki'}
    decoys = [n for n in names if n.startswith(('denki_decoy_', 'denki_sv'))]
    assert len(decoys) == 36, len(decoys)
    first = sorted(n for n in decoys if n.startswith(('denki_decoy_1', 'denki_sv1_')))
    mc.talk_to(first[-1])
    assert mc.log[-1] != 'gym_denki_020_denki_26__gym_denki_020_denki_27' and FOUND(1) not in mc.flags
    mc.talk_to('denki_reception')
    mc.talk_to('denki_iono')
    assert mc.hud and VIEW(1) in mc.flags
    for n in (first[0], first[-1], first[0]):                     # wrong picks, then retry
        mc.talk_to(n)
        assert mc.log[-1].endswith('denki_26__gym_denki_020_denki_27') and FOUND(1) not in mc.flags, n
    assert not mc.talk_to('gym_denki_02')
    mc.talk_to('denki_walksabout_1')
    assert FOUND(1) in mc.flags
    mc.talk_to(first[0])
    assert not mc.log[-1].endswith('denki_27')
    assert mc.talk_to('gym_denki_02')
    mc.talk_to('denki_iono')
    assert VIEW(2) in mc.flags
    mc.talk_to(sorted(n for n in decoys if n.startswith('denki_sv2_'))[0])
    assert mc.log[-1].endswith('denki_27') and FOUND(2) not in mc.flags
    mc.talk_to('denki_walksabout_2')
    assert mc.talk_to('gym_denki_04')
    mc.talk_to('denki_iono')
    assert VIEW(3) in mc.flags
    mc.talk_to('denki_decoy_31')
    assert mc.log[-1].endswith('denki_27') and FOUND(3) not in mc.flags
    mc.talk_to('denki_walksabout_3')
    mc.talk_to('denki_iono')
    assert fx.P('denki') in mc.flags
    return {'decoys': len(decoys), 'leader': fx.leader_after(mc, 'denki')}


def _patch_fixture():
    import HH_sunflora as HH
    import W25b_fixture
    HH._patch_fixture()
    W25b_fixture.scenario_denki = scenario


def check_stage(root):
    """HS structure on a staged root: decoy appearance gates and the manifest section."""
    import W6C_build as B
    from W9_flat import Schema
    import HH_sunflora as HH
    m = json.loads((root / 'manifest.json').read_bytes())
    hs = m.get('hs') or {}
    if len(hs.get('decoys', ())) != 36:
        raise ValueError('not an HS stage')
    key = B.L['placement']
    value = Schema(B._za(key + '.bfbs')).decode(_long(root / 'romfs' / (key + '.bin')).read_bytes())
    rows = {r['id']: r for grp in value['values'] for r in grp['root']}
    npc = {a['name']: a['npc'] for a in m['actors']}
    for d in hs['decoys']:
        el = rows[npc[d['name']]]['appearingConditionList'][0]['element'][0]['param'][0]
        if el != {'condition': 'flag_condition', 'op': 2, 'param': [FOUND(d['round'])]}:
            raise ValueError(f'{d["name"]}: appearance gate {el}')
    pos = {a['name']: a['position'] for a in m['actors']}
    for d in hs['decoys']:
        q = pos[d['name']]          # Y is ground-snapped by the W25 placer; X/Z must match SV
        if abs(q[0] - d['xyz'][0]) > 0.05 or abs(q[2] - d['xyz'][2]) > 0.05 or abs(q[1] - d['xyz'][1]) > 2.0:
            raise ValueError(f'{d["name"]}: not at SV {d["sv"]}: {q} vs {d["xyz"]}')
    return dict(decoy_gates=len(hs['decoys']), hh=HH.check_stage(root))


# ---------------------------------------------------------------------------------------------- stage
def build():
    import W25_glaseado as dz
    import W25_gym_tests as g
    import W25_combined as gyms
    import W25C_menu as menu
    import ET_stage
    import HH_sunflora as HH
    event = CH / 'mods/ch-paldea-services/romfs' / menu.EVENT
    et = json.loads((PRIVATE / ('chatgpt/ET/r1' + IR.SUFFIX) / 'stock-production/manifest.json').read_bytes())
    if et['ch_event_sha256'] != g.w.sha(event.read_bytes()):
        raise ValueError('CH event differs from the ET production base')
    hh_facts, facts = HH.rule(), rule()
    _patch_fixture()
    state = install(g, event)
    state['hs_facts'] = facts
    combined = ROOT / 'stock-production'
    if not combined.exists():
        base = g.build('stock', 'production', 'field')
        manifest, files = dz.build('stock', combined_base=base)
        manifest['ch_event_sha256'] = manifest['w25c']['event_check']['base_sha256']
        manifest['stage'] = 'w25-combined'
        manifest['final_build_ready'] = not manifest['pending_tests']
        manifest['composition'] = dict(base=base[1]['stage'], overlay=dz.LAYOUT,
                                       appended_tables=[dz.ATH, dz.REG], menu_base='ch-paldea-services')
        manifest['hh']['sv_rule_facts'] = hh_facts
        ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT) as scratch:
            stage = Path(scratch) / 'stage'
            for key, data in files.items():
                dest = g._long(stage / 'romfs' / key)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            (stage / 'manifest.json').write_bytes(g.cl.json_bytes(manifest))
            gyms.check(stage, event, 'stock')
            check_stage(stage)
            stage.rename(combined)
    gyms.check(combined, event, 'stock')
    print(json.dumps(check_stage(combined)))
    env = dict(os.environ, PG_ET_ROOT=str(ROOT), BX_SV_FIXTURE='1', PYTHONIOENCODING='utf-8')
    for verb in ('--stage', '--check'):
        r = subprocess.run([PY, '-B', str(HERE / 'PG_progression.py'), verb, '--gate', 'production', *FLAGS],
                           cwd=HERE, env=env, capture_output=True, text=True)
        (ROOT / f'pg{verb[1:]}.log').write_text(r.stdout + r.stderr, encoding='utf-8')
        if r.returncode:
            raise SystemExit(f'PG {verb} failed; see {ROOT / f"pg{verb[1:]}.log"}')
    ET_stage.assemble(ROOT, 'stock', 'production', event=event)
    print(json.dumps(dict(hs=str(combined), pg=str(ROOT / IR.PG_DIR / 'stock-production'),
                          effective=str(ROOT / IR.EFFECTIVE / 'stock-production'))))


def check():
    import W25_gym_tests as g
    import W25_combined as gyms
    import W25C_menu as menu
    _patch_fixture()
    event = CH / 'mods/ch-paldea-services/romfs' / menu.EVENT
    for sub in ('stock-production', IR.EFFECTIVE + '/stock-production'):
        gyms.check(ROOT / sub, event, 'stock')
        print(sub, json.dumps(check_stage(ROOT / sub)))
    del g


# ---------------------------------------------------------------------------------------------- specs
class Chain:
    """HD-style legs on the HS production stage (HH Chain with HS roots and the HS runner)."""
    def __init__(self, seed):
        self.field = json.loads((ROOT / 'stock-production/manifest.json').read_bytes())
        self.pg = ROOT / IR.PG_DIR / 'stock-production/manifest.json'
        dk = json.loads((PRIVATE / IR.DK_RELEASE / self.field['dk_stage'] / 'stock/manifest.json').read_bytes())
        self.positions = {a['name']: a['position'] for a in self.field['actors']}
        self.positions.update({a['role']: a['position'] for a in dk['actors']})
        self.prev, self.prior, self.specs, self.seed = None, [], [], seed

    def leg(self, name, actor, steps, sets=(), clears=(), before_clear=(), note='', boot=None, prior=None):
        import W25b_run as replay
        label = IR.label(f'hs-lv-{name}')
        x, y, z = self.positions[actor]
        value = dict(area='p1_wrld', travel_position=[x, y, z - 1.2], w6t=self.field['base_stage'],
                     link_readonly_w4_assets=True, qa_label=label, league_profile='stock',
                     league_sha256=self.field['dk_manifest_sha256'], option=1, nemona_team='kusa',
                     w25_gate='production', w25_layout='field', et_combined=True, hs_root=ROOT.as_posix(),
                     w25_sha256=sha((ROOT / 'stock-production/manifest.json').read_bytes()),
                     pg_sha256=sha(self.pg.read_bytes()))
        if json.loads(self.pg.read_bytes())['w25_sha256'] != value['w25_sha256']:
            raise ValueError('HS PG was built on a different HS combined stage')
        events, caps, tick = [], [4220, 8900], 9200
        for step in steps:
            ev, frames, tick = replay.schedule([step], 0, start=tick)
            events.extend(ev)
            caps.extend(frames)
        caps = sorted(set(caps + [tick + 40]))
        stop = tick + 180
        assert stop <= 15800 and len(caps) <= 18, (label, stop, len(caps))
        expect = dict(before_set=list(self.prior if prior is None else prior[1]), after_set=sorted(set(sets)),
                      after_clear=list(clears))
        if before_clear:
            expect['before_clear'] = list(before_clear)
        plan = dict(label=label, stop_frame=stop, capture_frames=caps, input=','.join(
            [boot or replay.R.BOOT] + [f'{t}:{b}:{n}' for t, b, n in sorted(events)]), trace_reads=True,
            w6t_ingredient=value, w25_expect=expect, hd_observation=note or name)
        plan['qa_save_seed'] = (prior[0] if prior else None) or self.prev or self.seed
        control, spec = OUT / f'{label}.json', OUT / f'{label}-spec.json'
        control.write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')
        spec.write_text(json.dumps(dict(
            label='paldea-unified-za-' + label, purpose=plan['hd_observation'], cwd=HERE.as_posix(),
            timeout_seconds=3600, command=[PY, '-B', (HERE / 'HS_run.py').as_posix(), *FLAGS, control.as_posix()],
            env=dict(PYTHONIOENCODING='utf-8', BX_SV_FIXTURE='1', **IR.ENV)), indent=1) + '\n', encoding='utf-8')
        self.specs.append(spec)
        if prior is None:
            self.prev, self.prior = label, sorted(set(sets))


def specs(seed=IR.label('hh-k-leader')):
    OUT.mkdir(parents=True, exist_ok=True)
    c = Chain(seed)
    talk = lambda pages: ('talk', 0, pages)          # noqa: E731
    save = ('save',)
    leader = 'gym_denki_leader_01'
    decoy = 'denki_decoy_11'
    c.prior = list(KUSA_DONE)
    c.leg('lock', leader, [talk(4), save], [], [PASSED, BADGE], [PASSED, BADGE],
          note='Iono refuses before the test. Inspect the refusal and field return.')
    c.leg('start', 'denki_iono', [talk(20), save], [TALKED, VIEW(1)], [PASSED, FOUND(1)],
          note='Iono starts Where in Levincia Is Mr. Walksabout?; VIEW1_OPEN set (SV first_training view).')
    start = (c.prev, list(c.prior))
    c.leg('v1-correct', 'denki_walksabout_1', [talk(2), save], [TALKED, VIEW(1), FOUND(1)], [PASSED],
          prior=start, note='View 1 correct pick, no decoy first: Clavell at SV first_principal; ROUND1_FOUND.')
    c.leg('v1-wrong', decoy, [talk(2), save], [TALKED, VIEW(1)], [FOUND(1), PASSED],
          note='View 1 wrong pick: an SV first_training bystander gives denki_26/27; round stays open.')
    c.leg('v1-retry', 'denki_walksabout_1', [talk(2), save], [TALKED, VIEW(1), FOUND(1)], [PASSED],
          note='Retry after the decoy: Clavell found (ROUND1_FOUND). Inspect that view-1 bystanders are gone.')
    have = [TALKED, VIEW(1), FOUND(1)]
    for r, trainer in ((2, 'gym_denki_02'), (3, 'gym_denki_04')):
        have += [WON(trainer)]
        c.leg(f'fight{r - 1}', trainer, [talk(2), ('battle', 2600), save], have, [PASSED],
              note=f'Poke Maniac battle before view {r}.')
        have += [VIEW(r)]
        c.leg(f'open{r}', 'denki_iono', [talk(4), save], have, [FOUND(r), PASSED],
              note=f'Iono opens view {r} (SV {ROUND_ORDER[r - 1]}_training); VIEW{r}_OPEN set.')
        have += [FOUND(r)]
        c.leg(f'v{r}', f'denki_walksabout_{r}', [talk(2), save], have, [PASSED],
              note=f'View {r} correct pick: Clavell at SV {ROUND_ORDER[r - 1]}_principal; ROUND{r}_FOUND.')
    c.leg('pass', 'denki_iono', [talk(4), save], have + [PASSED], [BADGE], [PASSED],
          note='Iono after all three finds: denki_d_04..07, PASSED set.')
    c.leg('reload', 'denki_iono', [], have + [PASSED], [BADGE], boot='900:A:10',
          note='Continue only. PASSED and the three round flags must persist after Save/Continue.')
    c.leg('leader', leader, [talk(2), ('battle', 3200), save], have + [PASSED, BADGE], [],
          note='Iono battle unlocked by the test flag; require the badge after the win.')
    READY.write_text(''.join(str(p) + '\n' for p in c.specs), encoding='utf-8')
    hd = IR.out('hd')
    old = lambda a: (hd / f"{IR.label(f'hd-denki-{a}')}-spec.json").as_posix()      # noqa: E731
    new = lambda b: (OUT / f"{IR.label(f'hs-lv-{b}')}-spec.json").as_posix()         # noqa: E731
    rep = {'lock': 'lock', 'start': 'start', 'decoy': 'v1-wrong', 'find1': 'v1-retry', 'fight1': 'fight1',
           'find2': 'v2', 'fight2': 'fight2', 'find3': 'v3', 'pass': 'pass', 'reload': 'reload', 'leader': 'leader'}
    REPLACE.write_text(''.join(f'{old(a)} -> {new(b)}\n' for a, b in rep.items()) +
                       f'# added: {new("v1-correct")} (branch from {IR.label("hs-lv-start")}), '
                       f'{new("open2")}, {new("open3")}\n', encoding='utf-8')
    return c.specs


if __name__ == '__main__':
    verb = sys.argv[-1]
    if verb == 'rule':
        print(json.dumps(rule(), default=str))
    elif verb == 'regions':
        print(json.dumps(regions_fixture()))
    elif verb == 'build':
        build()
    elif verb == 'check':
        check()
    elif verb == 'specs':
        print('\n'.join(map(str, specs())))
    else:
        raise SystemExit(__doc__)
