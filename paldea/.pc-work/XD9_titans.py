"""XD9: Titan proof specs beyond xd-klawf-t01 (never edits t01): Klawf t02 (phase-1 spawn on the ground), the other
five Titans' a-step proofs, and Klawf's phase-2 proof (b-step, lint only until its site save exists).

Same base as XD8_klawf (za-mh-75 + pc6gc, VX shared build + the four XD candidate layers, titan-scale-03 last in the
test overlay, input-hash checked), plus two overlay keys:
  arrival_xyz : where the Poco travel row lands (XD.arrival on the served jump table), per Titan
  ground      : {spawner object: y} = the Titan spawner's height moved onto SV's ground, in BOTH places UN_titans
                writes it: the pokemon_spawner_transform row (Position.Y, decoded/encoded with W9's schema; every
                other row identical) and the field spawner scene object payload (its 12 xyz bytes, once in each served
                scene file un-titans-06 placed it in: the spawner scene and its _0 partition).
Why: SV's phase-1 points are the START of scripted entrances (XD9_points.py: Klawf clings 6.5 m up, Bombirdier
flies at +38 m, Iron Treads drops from +50 m, Orthworm is burrowed 3.2 m down, Dondozo 12.8 m under the lake surface);
the ground there equals SV's heightfield. Z-A has no ground-snap field on spawner/encount/boss rows, so the port puts
the battle-ready pose on the ground.
usage: XD9_titans.py specs | dry | run <plan.json> | check <plan.json>"""
import json
import math
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import XD8_klawf as XD8  # noqa: E402  (XD overlay = arrival/event + pc6gc + titan-scale-03 last)

XD, XD2 = XD8.XD, XD8.XD2
ROUTES = Path('D:/Games/Paldea/pc-agent-20261114/private/un/titans-06-stock/routes.json')
TRANSFORM = 'world/ik_data/field/spawner_transform_data/pokemon_spawner_transform/pokemon_spawner_transform/' \
            'pokemon_spawner_transform_array.bin'
UN_STORE = Path('D:/Games/Paldea/shared-build/store/cand')
CUR = {'xyz': None}
_arrival, _overlay = XD.arrival, XD.overlay
XD.arrival = lambda raw, position=None: _arrival(raw, tuple(CUR['xyz']))

# key -> (label, arrival xz (snapped at build), arrival note, phase objects to ground, extra input, depends on)
TITANS = {
    'IWA': ('xd-klawf-t02', None, 'a03 arrival', {'spn_un_titan_kla_0001'}, None,
            'nothing (t01 shows the float/drop this fixes)'),
    'HIKOU': ('xd-bomb-t01', (519.0, -2313.0), 'XD3 arrival', {'spn_un_titan_bom_0001', 'spn_un_titan_bom_0002'},
              ['9300:RSTICK_UP:40', '9420:RSTICK_DOWN:20'], 'nothing static; t01 pass (layer + overlay path proven)'),
    'HAGANE': ('xd-orth-t01', 'toward:phase2:25', '25 m from phase 1 toward phase 2', {'spn_un_titan_ort_0001'},
               None, 't01 pass'),
    'JIMEN': ('xd-treads-t01', 'toward:escape:20', '20 m from phase 1 toward SV escape_eff', {'spn_un_titan_iro_0001'},
              None, 't01 pass'),
    'DRAGON': ('xd-dondozo-t01', 'toward:land:35', '35 m south of phase 1 (lake edge)', {'spn_un_titan_don_0001'},
               None, 't01 pass + XU lake answer (03_07 water vs solid, request file item 3)'),
}
ESCAPE = {'JIMEN': (653.8, -2861.5)}
LAND = {'DRAGON': (1638.2, -4100.8)}          # SV dammy_sushi, on land south of the lake


def routes():
    return {r['key']: r for r in json.loads(ROUTES.read_text(encoding='utf-8'))}


def ground_y(x, z, y, up=20):
    """SV ground (== mounted walkable collider, XD9_points): highest walkable surface at or below y, else the lowest
    one above (burrowed or submerged points), searched 60 m below .. `up` m above."""
    import XU_ground
    walk = [h for h, ny in XU_ground.surfaces(x, z, y - 60, y + up) if ny >= 0.7]
    XD.require(walk, f'XD9: no walkable collider at {x:.1f} {z:.1f}')
    below = [h for h in walk if h <= y + 0.5]
    return float(max(below) if below else min(walk))


def arrival_for(key, route):
    spec = TITANS[key][1]
    if spec is None:
        return list(XD.ARRIVAL)
    p1 = route['phases'][0]['point']['xyz']
    if isinstance(spec, tuple):
        x, z = spec
    else:
        _, target, dist = spec.split(':')
        tx, tz = {'phase2': lambda: route['phases'][1]['point']['xyz'][::2], 'escape': lambda: ESCAPE[key],
                  'land': lambda: LAND[key]}[target]()
        d = math.hypot(tx - p1[0], tz - p1[2])
        x, z = p1[0] + (tx - p1[0]) * float(dist) / d, p1[2] + (tz - p1[2]) * float(dist) / d
    return [round(x, 2), round(ground_y(x, z, p1[1], up=60) + 1.5, 2), round(z, 2)]


def ground_targets(key, route):
    out = {}
    for p in route['phases']:
        if p['object'] in TITANS[key][3]:
            x, y, z = p['point']['xyz']
            out[p['object']] = {'sv': [x, y, z], 'y': round(ground_y(x, z, y) + 0.05, 3)}
    return out


# ------------------------------------------------------------------ overlay
def scene_files(xyz):
    """rels of the un-titans-06 scene files holding these 12 xyz bytes (the spawner scene and its partition)."""
    root = sorted(UN_STORE.glob('un-titans-06@*'), key=lambda p: p.stat().st_mtime)[-1] / 'romfs'
    needle = struct.pack('<3f', *xyz)
    hits = [p for p in root.rglob('*.tr*') if p.stat().st_size < 4 << 20 and needle in p.read_bytes()]
    XD.require(1 <= len(hits) <= 2, f'XD9: want the spawner scene(s) with {xyz}, got {[h.name for h in hits]}')
    return [h.relative_to(root).as_posix() for h in hits]


def transform(raw, targets):
    import W9_boss_build as b
    from W9_flat import Schema
    from W9_flat_write import encode
    schema = Schema((b.ZA / (b.T['transform'] + '.bfbs')).read_bytes())
    data = schema.decode(raw, enum_names=False)
    targets = {k: struct.unpack('<f', struct.pack('<f', v))[0] for k, v in targets.items()}   # as stored (f32)
    seen = {}

    def walk(o):
        if isinstance(o, dict):
            if o.get('Name') in targets:
                seen[o['Name']] = o['Position']['Y']
                o['Position']['Y'] = targets[o['Name']]
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(data)
    XD.require(set(seen) == set(targets), f'XD9: transform rows missing {set(targets) - set(seen)}')
    body = encode(schema, data)
    back, old = schema.decode(body, enum_names=False), schema.decode(raw, enum_names=False)
    walk(old)                                                     # old with the same edits must equal the new decode
    XD.require(back == old, 'XD9: transform edit changed more than the target rows')
    return body, seen


def overlay(value, overlay_romfs):
    value = dict(value)
    CUR['xyz'] = value.pop('arrival_xyz')
    ground = value.pop('ground')
    state = _overlay(value, overlay_romfs)
    out = Path(overlay_romfs)
    files = {}
    if ground:
        body, old = transform(XD.served(overlay_romfs, TRANSFORM), {k: v['y'] for k, v in ground.items()})
        files[TRANSFORM] = body
        for name, g in ground.items():
            sv = struct.pack('<3f', *g['sv'])
            for rel in scene_files(g['sv']):
                cur = files.get(rel) or XD.served(overlay_romfs, rel)
                XD.require(cur.count(sv) == 1, f'XD9: {name} xyz not unique in served {rel}')
                files[rel] = cur.replace(sv, struct.pack('<3f', g['sv'][0], g['y'], g['sv'][2]))
    for rel, body in files.items():
        t = out / rel
        XD.require(not t.exists(), f'XD9: two overlay writers for {rel}')
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(body)
    return dict(state, arrival=CUR['xyz'], ground={k: v['y'] for k, v in ground.items()}, xd9_files=sorted(files))


XD.overlay = overlay


# ------------------------------------------------------------------ plans
def fight_events():
    return [e for f, e in XD.events(XD.base_plan()['input']) if 9800 <= f < 10800]


def plan_a(key, route):
    label, _, note, _, look, _ = TITANS[key]
    p = dict(XD8.plan(), label=label)
    p[XD.KEY] = dict(p[XD.KEY], arrival_xyz=arrival_for(key, route), ground=ground_targets(key, route))
    if key != 'IWA':
        ev = [e for f, e in XD.events(p['input']) if f < 9300]
        pans = look or ['9300:RSTICK_LEFT:60', '9450:RSTICK_LEFT:60', '9600:RSTICK_LEFT:60']
        p['input'] = ','.join(ev + pans + fight_events())
        p['capture_frames'] = [3400, 4200, 8800, 9360, 9510, 9660, 9850, 10000, 10300, 10700]
    p['xd9'] = {'titan': route['titan'], 'arrival_note': note, 'depends': TITANS[key][5]}
    return p


def plan_b2():
    """Klawf phase 2 proof = XD2 b05 (seed site-xd-klawf-site: phase-1 fight start, then win, walk, phase 2) +
    titan-scale-03 + Klawf phase-1 ground."""
    r = routes()['IWA']
    p = dict(XD2.plans()['b01'], label='xd-klawf-t03')
    p[XD.KEY] = dict(p[XD.KEY], titan_scale=XD8.LAYER.name, arrival_xyz=list(XD.ARRIVAL),
                     ground=ground_targets('IWA', r))
    p['xd9'] = {'titan': 'Klawf', 'depends': 'site save site-xd-klawf-site (WF_site_save --capture-from '
                'xd-klawf-a03 --name xd-klawf-site --hour 10, after a03 passes)'}
    return p


SEE = {
    'a': '{label} ({titan} Titan proof). 3400/4200 player at the arrival ({note}); 8800-9660 camera pans: PASS = '
         '{titan} standing ON the ground at Titan size ({size}), not floating or sunk; 9850-10700 lock-on + Rogue boss '
         'HP bar, moves land, no white-screen wait. Log: overlay ground {ground}, titan_files=71. Depends on: {dep}.',
    'b': 'xd-klawf-t03 (Klawf phase-2 proof; seed site-xd-klawf-site). 2400-3000 Continue at the Klawf site; '
         '3400-8800 phase-1 Klawf (5x, on the ground) HP drops to KO; log FSYS_YMAP_SCENARIO_NUSI_IWA true once; then '
         'phase-2 Klawf at the second point, same 5x size (SV 5/5), HP bar, KO; log FSYS_YMAP_SCENARIO_NUSI_IWA_02. '
         'No Arven ally cut-in (not ported; see XD9_titans.md). Depends on: {dep}.',
}
SIZE = {'IWA': '~12 m wide', 'HIKOU': '~15 m wingspan', 'HAGANE': '~12.5 m long', 'JIMEN': '~11.5 m wide',
        'DRAGON': '~30 m long, ~10 m tall'}


def write_spec(p, see, stem='XD9'):
    XD.require(not (XD.QA / p['label']).exists() and not (XD.PRIVATE / 'runs' / p['label']).exists(), 'label in use')
    pp = HERE / f'{stem}_{p["label"]}.json'
    pp.write_text(json.dumps(p, indent=1), encoding='utf-8')
    s = HERE / f'{stem}_{p["label"]}-spec.json'
    s.write_text(json.dumps({
        'label': p['label'], 'cwd': HERE.as_posix(), 'timeout_seconds': 900,
        'purpose': f'XD Titan proof on {XD2.HOST} + {XD2.MEM}, VX shared build + candidate_layers '
                   f'{p["candidate_layers"]} + XD overlay (arrival {p[XD.KEY]["arrival_xyz"]}, event, pc6gc, Titan '
                   f'spawner on ground, {XD8.LAYER.name} last, input-hash checked). Hidden, muted, private save copy. '
                   + see,
        'command': [XD.PY, '-B', Path(__file__).as_posix(), 'run', pp.as_posix()],
        'env': {'PYTHONIOENCODING': 'utf-8', 'SR_FAST_STAGE': '1', 'FT_BC': 'on', 'W4T_IDX': 'keep',
                'VP_TEST_HOST': XD2.HOST, 'LARECOMP_APP_MEMORY_MB': XD2.MEM_MB},
    }, indent=1), encoding='utf-8')
    return s


def all_plans():
    rs = routes()
    out = [(plan_a(k, rs[k]), SEE['a'].format(label=TITANS[k][0], titan=rs[k]['titan'], note=TITANS[k][2],
                                              size=SIZE[k], ground=sorted(ground_targets(k, rs[k])),
                                              dep=TITANS[k][5])) for k in TITANS]
    b = plan_b2()
    out.append((b, SEE['b'].format(dep=b['xd9']['depends'])))
    return out


def dry(p):
    """Overlay into a scratch D: run dir exactly as a run would (vp-shared.json with the XD group + current pin)."""
    import shutil
    import XD8_titan_scale3 as T3
    d = Path('D:/Games/Paldea/temp/xd/xd9-dry') / p['label']
    shutil.rmtree(d, ignore_errors=True)
    ov = d / 'data' / 'mods' / 'test-overlay' / 'romfs'
    ov.mkdir(parents=True)
    pin = json.loads(Path('D:/Games/Paldea/shared-build/current.json').read_text(encoding='utf-8'))
    (d / 'vp-shared.json').write_text(json.dumps({'pin': pin, 'candidates': {'entry': str(T3.xd_group())}}))
    try:
        st = XD.overlay(p[XD.KEY], str(ov))
        n = sum(1 for f in ov.rglob('*') if f.is_file())
        return {'files': n, 'ground': st['ground'], 'arrival': st['arrival'], 'xd9_files': st['xd9_files']}
    finally:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'specs':
        for p, see in all_plans():
            print(write_spec(p, see))
    elif cmd == 'dry':
        for p, _ in all_plans():
            print(p['label'], json.dumps(dry(p)))
    elif cmd == 'check':
        print(json.dumps(XD.static(json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig')))))
    elif cmd == 'run':
        raise SystemExit(XD.run(sys.argv[2]))
