"""WJ runner: Pokédex order/National/Mega Dex capture walk on host za-mh-69 (build run wi4-build), VX shared build.

Plan = run_unified_za_qa control with "shared_build": true, "wj_dex_order_ingredient" (WJ_overlay.overlay writes the
W17 text + w17-dex-order-01 into the test overlay) and "w17_host" {views, unlock}. Host selection and env injection
reuse MH_module_run.runner (same two exact anchors); the host pin is MH_smoke.host_pin('mh-69', 'wi4-build').
After the run the log must show the mh-69 gate with the one switch and the WJ install line with 400/200/243/845 rows.
usage: WJ_run.py <plan.json>          lead slot (hidden, muted, private save copy)
       WJ_run.py <plan.json> check    static: plan, label, seed, overlay sources, route prefix, host pin. No game.
"""
import json
import re
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

JOB, BUILD_RUN = 'mh-69', 'wi4-build'
VIEWS_ENV, UNLOCK_ENV = 'LARECOMP_W17_DEX_VIEWS', 'LARECOMP_W17_DEX_UNLOCK'
FIX_ENV, FRAMES_ENV = 'LARECOMP_WJ_DEX_FIX', 'LARECOMP_WJ_DEX_TITLE_FRAMES'
GP_ENV, GP_QA_ENV = 'LARECOMP_WJ_GIVE_POKEMON', 'LARECOMP_WJ_GIVE_POKEMON_QA'   # WJ_give_pokemon.c (r15)
MS_ENV = 'LARECOMP_WJ_DEX_MILESTONES'   # WJ_dex_milestones.c (r13 proof: needs a host label carrying it)
INSTALLED = '[w17-dex-views] installed base 0 rows 400 200 243 national 845 '
PREFIX_END = 5850   # AV Lumiose route through Boxes + B (menu still open, cursor on Boxes). Its later X at 6100 opens
# the menu's "X Reward List" (Mable's Research), not the Pokedex: wj-dex-01 and mh-p-69r4 f6990 both show Rewards.


def require(ok, message):
    if not ok:
        raise ValueError(message)


def env_of(plan):
    block = plan['w17_host']
    views = Path(block['views'])
    require(views.is_file() and views.resolve().is_relative_to(Path('D:/Games/Paldea/pc-agent-20261114/private').resolve()),
            'views file must be a private file')
    require(set(block['unlock'].split(',')) <= {'lumiose', 'kitakami', 'blueberry', 'hyperspace'}, 'bad unlock list')
    env = {VIEWS_ENV: views.as_posix(), UNLOCK_ENV: block['unlock']}
    fix = plan.get('wj_fix')           # WJ_dex_fix.c (crowns + title frame); needs a host label that carries it
    if fix is not None:
        env[FIX_ENV] = '1'
        if fix.get('frames'):
            require(re.fullmatch(r'\d{1,2},\d{1,2},\d{1,2},\d{1,2}', fix['frames']), 'frames = p,k,b,n')
            env[FRAMES_ENV] = fix['frames']
    if plan.get('wj_milestones'):
        env[MS_ENV] = '1'
    give = plan.get('wj_give')         # {'key': gift row key, 'expect': 'award' | 'unpinned'}
    if give:
        require(re.fullmatch(r'\w{1,40}', give['key']) and give['expect'] in ('award', 'unpinned'), 'bad wj_give')
        env[GP_ENV], env[GP_QA_ENV] = '1', give['key']
    return env


def host_of(plan):
    return plan.get('host_job', JOB), plan.get('build_run', BUILD_RUN)


def static(plan):
    import MH_module_run as mh
    import MH_smoke as smoke
    import WJ_overlay
    import WJ_seed
    require(plan.get('shared_build') is True and plan['supplied_save_seed'] in WJ_seed.SEEDS, 'shared build + WJ seed')
    for name in plan.get('candidate_layers', []):          # VX candidate tier (run_unified passes them to VP_shared)
        require(any((Path('D:/Games/Paldea/shared-build/store/cand')).glob(f'{name}@*')), f'candidate {name} not ingested')
    require(not (mh.QA / plan['label']).exists(), 'label in use')   # runs/<label> is made by the slot before this runs
    WJ_seed.verify(plan['supplied_save_seed'])
    WJ_overlay.files(plan['wj_dex_order_ingredient'])
    route = json.loads(smoke.ROUTE.read_text(encoding='utf-8'))['play']['input'].split(',')
    prefix = [e for e in route if int(e.split(':')[0]) <= PREFIX_END]
    require(plan['input'].split(',')[:len(prefix)] == prefix, 'input must start with the AV Lumiose route to the dex list')
    caps = plan['capture_frames']
    require(caps == sorted(caps) and caps[-1] < plan['stop_frame'] <= caps[-1] + 120 and len(caps) <= 18,
            'captures ascending, <= 18, early exit right after the last')
    env = env_of(plan)
    return mh, smoke, env


def pinned_receipt(mh, smoke, job=JOB, build_run=BUILD_RUN):
    """MH_smoke.host_pin's checks, but the 'built from the current MH sources' unit hashes come from SR_stage_cache
    (memoised with SR_FAST_STAGE=1, keyed on the stat signature of every source prepared() reads): ~1 s instead of a
    368 s MH_build.prepared('mh-69') per run. `check` warms the memo; any MH source edit recomputes it (still refused
    on mismatch). The exe itself is hashed against the receipt by MH_module_run.select at launch."""
    import os
    import SR_stage_cache
    require(os.environ.get('SR_FAST_STAGE') == '1', 'set SR_FAST_STAGE=1 (spec env) so the unit hashes are memoised')
    path = mh.PRIVATE / f'za-{job}' / 'receipt.json'
    require(path.is_file(), f'Build {job} first')
    smoke.av.check_release(build_run)
    receipt = json.loads(path.read_bytes())
    require(receipt['kind'] == mh.HOST_KIND and receipt['merged_unit_sha256'] == SR_stage_cache.prepared_units(job),
            f'za-{job} was built from different MH sources; rebuild under a fresh label')
    return receipt


def run(path):
    plan = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    mh, smoke, env = static(plan)
    job, build_run = host_of(plan)
    receipt = pinned_receipt(mh, smoke, job, build_run)
    mh.HOST_DIR, mh.HOST_JOB = f'za-{job}', job
    mh.host_pin = lambda: receipt
    scope = mh.runner(env)
    scope['LAYERS']['wj_dex_order_ingredient'] = 'WJ_overlay'
    status = scope['main'](Path(path))
    if status:
        return status
    if FIX_ENV in env or MS_ENV in env or GP_ENV in env:   # several module switches: check the gate count and each install line directly
        log = (mh.QA / plan['label'] / 'game.log').read_text(encoding='utf-8', errors='replace')
        want = 1 + (FIX_ENV in env) + (MS_ENV in env) + (GP_ENV in env)
        gate = re.findall(rf'\[mh-gate\] {job} merged host, (\d+) module switches set', log)
        require(gate and all(n == str(want) for n in gate), f'gate: {gate}')
        heads = [INSTALLED] + (['[wj-dex-fix] installed 1 '] if FIX_ENV in env else []) +             (['[wj-dex-milestones] installed 1 '] if MS_ENV in env else []) + (['[wj-give-pokemon] installed 1 '] if GP_ENV in env else [])
        lines = [l for l in log.splitlines() if l.startswith(tuple(heads))]
        require(all(any(l.startswith(h) for l in lines) for h in heads), f'missing install line among {heads}')
        checks = {'installed': lines[:3]}
        if MS_ENV in env:      # proof: the Paldea 10-caught reached flag is set and reads back 1
            sets = [l for l in log.splitlines() if l.startswith('[wj-dex-milestones] set ')]
            require(any('CROSSOVER_DEX_RWD_PAL_010_REACHED' in l and l.endswith('readback 1') for l in sets),
                    f'no reached flag with readback 1: {sets[:3]}')
            checks['milestones'] = sets[:8]
        if GP_ENV in env:      # proof: one award line for the gift (or, before the row pin, its param-unpinned line)
            key, expect = plan['wj_give']['key'], plan['wj_give']['expect']
            gp = [l for l in log.splitlines() if l.startswith('[wj-give-pokemon] ')]
            award = f'[wj-give-pokemon] give {key} ', ' add 1'
            ok = award if expect == 'award' else (f'[wj-give-pokemon] {key} ', ' param-unpinned')
            ok = (lambda l, h=ok[0], t=ok[1]: l.startswith(h) and l.endswith(t))
            require(any(ok(l) for l in gp), f'no {expect} line for {key}: {gp[:4]}')
            checks['give'] = gp[:6]
    else:
        module = next(m for m in __import__('MH_build').modules_for(job) if m.key == 'w17-dex')
        checks = mh.log_checks(module, env, '[w17-dex-views]', plan['label'], install_prefix=INSTALLED)
    summary = {'wj_run': plan['label'], 'host': mh.HOST_DIR, **checks}
    (mh.QA / plan['label'] / 'wj-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return 0


def check(path):
    plan = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    mh, smoke, env = static(plan)
    try:
        receipt = pinned_receipt(mh, smoke, *host_of(plan))
        host = receipt['host_sha256']
    except Exception as error:      # report, do not hide: the build may simply not be released yet
        host = f'not ready: {error}'
    print(json.dumps({'static_check': 'passed', 'label': plan['label'], 'env': sorted(env), 'host': host,
                      'captures': len(plan['capture_frames']), 'stop_frame': plan['stop_frame']}))


if __name__ == '__main__':
    if sys.argv[2:] == ['check']:
        check(sys.argv[1])
    else:
        p, = sys.argv[1:]
        raise SystemExit(run(p))
