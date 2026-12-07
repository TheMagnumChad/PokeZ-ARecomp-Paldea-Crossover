"""JO: the release launch environment (module switches of the merged host) that W21's handoff seals into the install.

Source of truth: W21_steps.json, step `bh-handoff`, fields `launch_env` (switch -> value) and `launch_env_off`
(switches that must be unset because they make a release module refuse or conflict). This module checks those
against RELEASE (pinned here, with the MH module each switch belongs to and the modes that module accepts), adds the
data envs a module needs (shop pricing and the composed IF recipe table), and writes
`host/launch-env.json` into the runtime layer so it is part of the sealed inventory. W21_runtime.issue_receipt copies
it into the production receipt as `launch_env`; the launcher's production Play applies it after its offline env.

A host that lacks a module ignores its switch (each module's install returns on an unknown/unset switch), so the
file is the same for every host; `coverage()` reports which switches the selected host's MH manifest carries.
  W21_launch.py [--check]
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
STEPS = HERE / 'W21_steps.json'
NAME = Path('host/launch-env.json')

# switch: (MH module key, release value, modes the module accepts)
RELEASE = {
    'LARECOMP_CV_SIDECAR': ('cv-sidecar', '1', ('1', 'clear')),        # CV raids + IJ TM pickups + DS boss wins (mh-22)
    'LARECOMP_HM_SHOP_PRICE': ('shop-price', '1', ('1', '2')),          # 1 apply (2 = trace)
    'LARECOMP_MP_MEAL': ('meal-power', '1', ('1', 'qa', 'trace')),
    'LARECOMP_HJ_PICNIC': ('hj1-picnic', '1', ('1', 'trace')),
    'LARECOMP_FOL': ('fol-follow', 'anim', ('trace', 'follow', 'face', 'anim')),   # rev 2 (FOL2), full mode
    'LARECOMP_QA_RIDE': ('w8-ride', '1', ('1',)),                       # JA's ride host acts while w8-ride is mounted
    'LARECOMP_JA_RIDE': ('ja-ride', 'b', ('a', 'b', 'trace')),          # JA b01 spec route
    'LARECOMP_W25T3_ESP': ('w25t3', '1', ('1',)),
    'LARECOMP_QA_BC_WRLD': ('w11-bc', '1', ('1',)),
    'LARECOMP_QA_BC_ROYALE': ('w11-bc', '1', ('1',)),
}
# Unset in a release: cv-sidecar refuses with FLAGS_EXT; w25t3 refuses with W25T_ESP; W25O_OLIVE is superseded by
# W25O3; the MP QA/HUD envs are QA only.
OFF = ('LARECOMP_FLAGS_EXT', 'LARECOMP_W25T_ESP', 'LARECOMP_W25O_OLIVE', 'LARECOMP_MP_QA_MEAL',
       'LARECOMP_MP_QA_SECONDS', 'LARECOMP_MP_HUD', 'LARECOMP_QA_BC_WEATHER', 'LARECOMP_QA_BC_LIGHT')
# Other gameplay modules of the merged host that a full release will also need; not set by JO (mode or native proof
# undecided). Listed in the sealed file so the gap is visible.
PENDING = {'LARECOMP_W22_PASSIVES': 'on', 'LARECOMP_W20H_MOVES': 'on', 'LARECOMP_W12P_PACKS': '1',
           'LARECOMP_W5R_ZONE_LOTTERY': '1', 'LARECOMP_W5SV': 'place', 'LARECOMP_W9T_TERA': '?',
           'LARECOMP_W17_DEX_VIEWS': '?', 'LARECOMP_W25O3_OLIVE': 'push'}
PRICE = PRIVATE / 'chatgpt/IJ/price-04'
PRICE_MANIFEST_SHA = 'f4c9006505856a40cecb51241c55877617e1d0d1512422177a9955fd295840ab'
PRICE_TABLE_SHA = 'bef39d6a4517c0da26d048f97509d1b069481baf1a8deb0d4aae486f3393ae5d'
PRICE_COPY = Path('host/shop_prices.bin')
RECIPE_COPY = Path('host/recipes.bin')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def declared(steps=None):
    if steps is None:
        doc = json.loads(STEPS.read_text(encoding='utf-8-sig'))
        steps = {s['id']: s for s in doc['steps']} if isinstance(doc['steps'], list) else doc['steps']
    step = steps['bh-handoff']
    env, off = dict(step.get('launch_env') or {}), list(step.get('launch_env_off') or ())
    require(env == {k: v[1] for k, v in RELEASE.items()}, f'bh-handoff launch_env differs from W21_launch.RELEASE: {env}')
    require(sorted(off) == sorted(OFF), f'bh-handoff launch_env_off differs from W21_launch.OFF: {off}')
    for key, (_, value, modes) in RELEASE.items():
        require(value in modes, f'{key}={value} is not a mode its module accepts {modes}')
    require(not set(env) & set(off) and not set(env) & set(PENDING), 'a switch is both set and off/pending')
    return env, off


def price_table():
    manifest = PRICE / 'manifest.json'
    require(digest(manifest) == PRICE_MANIFEST_SHA, 'IJ price-04 manifest drift')
    doc = json.loads(manifest.read_bytes())
    table = PRICE / 'shop_prices.bin'
    require(digest(table) == PRICE_TABLE_SHA == doc['sha256'], 'IJ price-04 table drift')
    env = doc['env']
    require(env['LARECOMP_HM_SHOP_PRICE'] == RELEASE['LARECOMP_HM_SHOP_PRICE'][1] and
            Path(env['LARECOMP_HM_SHOP_PRICE_TABLE']) == table and
            re.fullmatch(r'[0-9a-f]{16}', env['LARECOMP_HM_SHOP_PRICE_HASH']), 'IJ price-04 env')
    return table, env['LARECOMP_HM_SHOP_PRICE_HASH']


def launch_env(install, steps=None, price_blob=None):
    """The env for a sealed install at `install` (its files live under install/mount)."""
    env, off = declared(steps)
    _, hash_ = price_table()
    sha = PRICE_TABLE_SHA
    if price_blob is not None:
        from hashlib import sha256
        from HU_shop_price_build import fnv64, load_table

        load_table(price_blob)
        hash_, sha = f'{fnv64(price_blob):016x}', sha256(price_blob).hexdigest()
    env = dict(env, LARECOMP_HM_SHOP_PRICE_TABLE=str(Path(install) / 'mount' / PRICE_COPY),
               LARECOMP_HM_SHOP_PRICE_HASH=hash_)
    return {'schema': 1, 'env': env, 'unset': off, 'pending_not_set': dict(PENDING),
            'modules': {k: v[0] for k, v in RELEASE.items()},
            'data': {str(PRICE_COPY): sha}}


# TA: the bb-map-travel renderer + player pin is a base module of every MH label, but its switches are host-dependent,
# so they are not in RELEASE (which every host shares): write() sets the ones the selected host's manifest declares.
MAP_MODULE = 'bb-map-travel'
MAP_SWITCHES = ('LARECOMP_QA_MAP_REGION_RENDER', 'LARECOMP_ZA_MAP_REGION_PAD', 'LARECOMP_QA_POCO_MAP_LIVE_PLAYER')
SP_MAP_SWITCH = 'LARECOMP_SP_MAP'     # module sp-map (Kitakami/Blueberry pages), only on a host whose plan carries it
MAP_ATLAS_DIR = Path('host/map')      # optional layer data: lumiose/paldea/kitakami/blueberry .bc1 (bound only when present)
MAP_ATLAS_ENV = {'lumiose': 'LARECOMP_QA_MAP_ATLAS_LUMIOSE', 'paldea': 'LARECOMP_QA_MAP_ATLAS_PALDEA',
                 'kitakami': 'LARECOMP_QA_MAP_ATLAS_KITAKAMI', 'blueberry': 'LARECOMP_QA_MAP_ATLAS_BLUEBERRY'}


def map_env(plan):
    """Map switches the host plan supports: bb-map-travel's own, and LARECOMP_SP_MAP only with the sp-map module."""
    switches = plan.get('module_switches', {})
    env = {k: '1' for k in MAP_SWITCHES if k in switches.get(MAP_MODULE, ())}
    if SP_MAP_SWITCH in switches.get('sp-map', ()) and any(m.get('key') == 'sp-map' for m in plan.get('modules', ())):
        env[SP_MAP_SWITCH] = '1'
    return env


def write(layer, install, steps=None, price_blob=None, chef_env=None, host_plan=None, door_gate=False,
          league_gate=False):
    """Seal launch-env.json and bind the shop-price and picnic data in the runtime layer."""
    doc = launch_env(install, steps, price_blob)
    copy = Path(layer) / PRICE_COPY
    copy.parent.mkdir(parents=True, exist_ok=True)
    if not copy.exists():
        if price_blob is None:
            table, _ = price_table()
            os.link(table, copy)
        else:
            copy.write_bytes(price_blob)
    require(digest(copy) == doc['data'][str(PRICE_COPY)], 'shop-price table copy changed')
    recipes = Path(layer) / RECIPE_COPY
    if recipes.is_file():
        from NE_picker_build import fnv64

        raw = recipes.read_bytes()
        doc['env'].update(LARECOMP_IF_PICKER_TABLE=str(Path(install) / 'mount' / RECIPE_COPY),
                          LARECOMP_IF_PICKER_HASH=f'{fnv64(raw):016x}')
        doc['data'][str(RECIPE_COPY)] = sha256(raw).hexdigest()
    weather = Path(layer) / 'rw.bin'
    if weather.is_file():
        import RW_release_weather as rw
        from HU_shop_price_build import fnv64

        raw = weather.read_bytes()
        doc['env'].update({rw.SWITCH: 'on', rw.TABLE: str(Path(install) / 'mount' / rw.DATA),
                           rw.HASH: f'{fnv64(raw):016x}'})
        doc['modules'][rw.SWITCH] = 'rw-weather'
        doc['data'][rw.DATA] = sha256(raw).hexdigest()
    if host_plan is not None:
        tj_switch = 'LARECOMP_TJ_DRAGON_TRIAL'
        if tj_switch in host_plan.get('module_switches', {}).get('tj-dragon-trial', ()):
            doc['env'][tj_switch] = '1'
            doc['modules'][tj_switch] = 'tj-dragon-trial'
        tu_switch = 'LARECOMP_TU_FLIGHT'
        if tu_switch in host_plan.get('module_switches', {}).get('tu-flight', ()):
            doc['env'][tu_switch] = '1'
            doc['modules'][tu_switch] = 'tu-flight'
        mapped = map_env(host_plan)
        if mapped:
            doc['env'].update(mapped)
            doc['modules'].update({k: ('sp-map' if k == SP_MAP_SWITCH else MAP_MODULE) for k in mapped})
            for region, switch in MAP_ATLAS_ENV.items():
                atlas = Path(layer) / MAP_ATLAS_DIR / f'{region}.bc1'
                if atlas.is_file() and (switch != MAP_ATLAS_ENV['kitakami'] and switch != MAP_ATLAS_ENV['blueberry']
                                        or SP_MAP_SWITCH in mapped):
                    doc['env'][switch] = str(Path(install) / 'mount' / MAP_ATLAS_DIR / atlas.name)
                    doc['data'][(MAP_ATLAS_DIR / atlas.name).as_posix()] = sha256(atlas.read_bytes()).hexdigest()
    if chef_env:
        doc['env'].update(chef_env)
        doc['modules']['LARECOMP_KP_TERA'] = 'kp-tera'
        doc['modules']['LARECOMP_KP_TERA_CHEF'] = 'kp-tera'
    if door_gate:
        from UM_gate import MODULE, SWITCH, check_host

        check_host(host_plan)
        doc['env']['LARECOMP_PU_DOOR'] = '1'
        doc['modules']['LARECOMP_PU_DOOR'] = 'pu-door'
        doc['env'][SWITCH] = '1'
        doc['modules'][SWITCH] = MODULE
        from UV_gate import MODULE as uv_module, SWITCH as uv_switch
        if uv_switch in host_plan.get('module_switches', {}).get(uv_module, ()):
            doc['env'][uv_switch] = '1'
            doc['modules'][uv_switch] = uv_module
    if league_gate:
        from VC_gate import MODULE, SWITCH, check_host

        check_host(host_plan)
        doc['env'][SWITCH] = '1'
        doc['modules'][SWITCH] = MODULE
    (Path(layer) / NAME).write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    return doc


def read(install):
    doc = json.loads((Path(install) / 'mount' / NAME).read_bytes())
    require(doc.get('schema') == 1 and isinstance(doc.get('env'), dict), 'sealed launch-env.json')
    return doc


def host_manifest(host_label):
    return json.loads((HERE / f'MH_{host_label}-manifest.json').read_text(encoding='utf-8-sig'))


def has_bc6(plan):
    return any(module['key'] == 'w11-bc' and 'BC6_gate.py' in module.get('sources_sha256', {})
               for module in plan['modules'])


def coverage(host_label):
    plan = host_manifest(host_label)
    switches = {e for envs in plan['module_switches'].values() for e in envs}
    # The module list declares the outer switch. BC6 checks the Royale switch inside that module.
    if 'LARECOMP_QA_BC_WRLD' in switches and has_bc6(plan):
        switches.add('LARECOMP_QA_BC_ROYALE')
    return {'host': host_label, 'carried': sorted(k for k in RELEASE if k in switches),
            'missing': sorted(k for k in RELEASE if k not in switches)}


def check():
    import tempfile
    env, _ = declared()
    cov = coverage('mh-26')
    require(not cov['missing'], f'mh-26 lacks release switches {cov["missing"]}')
    plan = host_manifest('mh-26')
    require(plan['cv_sidecar']['schema']['aliases'] == 203 and plan['cv_sidecar'].get('folded_in') == 'mh-22',
            'mh-26 cv_sidecar is not the JO 203-alias fold')
    for key, (module, _, modes) in RELEASE.items():
        field = {'cv-sidecar': 'cv_sidecar', 'shop-price': 'shop_price', 'meal-power': 'meal_power',
                 'hj1-picnic': 'hj1_picnic', 'fol-follow': 'fol_follow', 'ja-ride': 'ja_ride', 'w25t3': 'w25t3'}.get(module)
        if field:
            require(plan[field]['switch'] == key and tuple(plan[field]['modes']) == modes, f'{key}: plan modes')
    c = (HERE / 'MH16_cv_sidecar.c').read_text(encoding='utf-8')
    require('getenv("LARECOMP_FLAGS_EXT")' in c and 'LARECOMP_FLAGS_EXT' in OFF, 'cv-sidecar FLAGS_EXT refusal')
    require('getenv("LARECOMP_W25T_ESP")' in (HERE / 'W25T3_esp.c').read_text(encoding='utf-8'), 'w25t3 refusal')
    with tempfile.TemporaryDirectory(dir='D:/Games/Paldea/temp') as temp:
        layer, install = Path(temp) / 'layer', Path(temp) / 'rt'
        doc = write(layer, install)
        require(read_from(layer)['env'] == doc['env'] and doc['env']['LARECOMP_CV_SIDECAR'] == '1' and
                doc['env']['LARECOMP_HM_SHOP_PRICE_TABLE'] == str(install / 'mount' / PRICE_COPY) and
                digest(layer / PRICE_COPY) == PRICE_TABLE_SHA, 'sealed launch env')
        require(write(layer, install) == doc, 'launch env is not deterministic')
    check_map(plan)
    return {'launch_env': env, 'unset': list(OFF), 'pending_not_set': sorted(PENDING), 'mh-26': cov}


def check_map(plan):
    """TA: map switches are set exactly when the host plan declares them; LARECOMP_SP_MAP only with sp-map."""
    import tempfile
    require(map_env(plan) == {k: '1' for k in MAP_SWITCHES}, 'mh-26 plan does not yield the three bb-map-travel switches')
    bare = {'modules': [], 'module_switches': {}}
    sp = {'modules': [{'key': 'sp-map'}], 'module_switches': {MAP_MODULE: list(MAP_SWITCHES), 'sp-map': [SP_MAP_SWITCH]}}
    require(map_env(bare) == {}, 'a host without bb-map-travel must get no map switches')
    require(SP_MAP_SWITCH not in map_env(plan), 'LARECOMP_SP_MAP set on a host without sp-map')
    require(map_env(sp) == {**{k: '1' for k in MAP_SWITCHES}, SP_MAP_SWITCH: '1'}, 'sp-map host must also get LARECOMP_SP_MAP')
    with tempfile.TemporaryDirectory(dir='D:/Games/Paldea/temp') as temp:
        layer, install = Path(temp) / 'layer', Path(temp) / 'rt'
        for name, host, want in (('plain', plan, set(MAP_SWITCHES)), ('none', bare, set()),
                                 ('sp', sp, set(MAP_SWITCHES) | {SP_MAP_SWITCH})):
            doc = write(layer / name, install, host_plan=host)
            got = {k for k in doc['env'] if k in MAP_SWITCHES or k == SP_MAP_SWITCH}
            require(got == want, f'{name}: sealed map switches {got}')
        require(set(write(layer / 'x', install)['env']) & (set(MAP_SWITCHES) | {SP_MAP_SWITCH}) == set(),
                'no host plan must seal no map switches')


def read_from(layer):
    return json.loads((Path(layer) / NAME).read_bytes())


if __name__ == '__main__':
    print(json.dumps(check()))
