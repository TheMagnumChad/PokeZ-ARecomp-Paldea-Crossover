"""XW: soak specs for the shadow-list helper (LARECOMP_RT_HELPER=verify + the list census), base vhn-g-fe3930da70, host
placeholder za-mh-81 (set VP_TEST_HOST to the helper's label). They cannot launch until that label exists and VH's
allowlist has LARECOMP_RT_HELPER and LARECOMP_LOG_LISTS (host_switches refuses unknown keys at launch; preflight
passes). 60 fps (no HFR), so only the helper differs from today's runs:
  vhn-123t  the teaser battle (vhn-85f3's plan): battle start with many shadow casters, send-outs, banners
  vhn-123n  the stock Lumiose walk (vhn-122c's plan) at night: LARECOMP_CLOCK_START 21:00 UTC (inf: the game's time of
            day follows the clock it reads - check the captures are dark)
  vhn-123l  a load: the teaser's boot, travel menu and arrival in p1_wrlv (keys before f5500, stop 5600)
Read: "[rthelper]" (offloadable lists, mismatches - one turns the helper off for the session -, joins), "[lists]"
census lines, picture equal to the base runs. Layout and refusal rules as XW_hfr_specs.py. Not queued.
  XW_soak_specs.py [--check]
"""
import json
import sys

import XW_cpu_specs2 as C

S = C.S
HOST = 'za-mh-81'
SOAK = {'LARECOMP_RT_HELPER': 'verify', 'LARECOMP_LOG_LISTS': '1', 'LARECOMP_LOG_HITCH_MS': '25'}
NIGHT = '1796158800'  # 2026-12-01 21:00 UTC (VQ65's default is 12:00)


def build():
    base_plan = json.loads((C.SNAP / f'{C.BASE}.json').read_text(encoding='utf-8'))
    base_spec = json.loads((S.TEMP / f'{C.BASE}-spec.json').read_text(encoding='utf-8'))
    walk_plan = json.loads((C.SNAP / 'vhn-122c.json').read_text(encoding='utf-8'))
    walk_spec = json.loads((S.TEMP / 'vhn-122c-spec.json').read_text(encoding='utf-8'))
    teaser_env = {k: v for k, v in base_spec['env'].items() if k not in C.DROP}
    walk_env = {k: v for k, v in walk_spec['env'].items()
                if k not in ('LARECOMP_HFR', 'LARECOMP_INPUT_KEY', 'LARECOMP_FPS_INTERVAL')}
    keys = [k for k in base_plan['input'].split(',') if int(k.split(':')[0]) < 5500]
    load_plan = dict(base_plan, input=','.join(keys), capture_frames=[1800, 2400, 3000, 3300, 3600, 4200, 5000, 5500],
                     stop_frame=5600, function_profile_var=[], boot_check=True)
    rows = {'vhn-123t': (base_plan, base_spec, {**teaser_env, **SOAK}, 3600, 'XW soak: teaser battle, helper verify. '),
            'vhn-123n': (walk_plan, walk_spec, {**walk_env, **SOAK, 'LARECOMP_CLOCK_START': NIGHT}, 1200,
                         'XW soak: stock Lumiose walk at night, helper verify. '),
            'vhn-123l': (load_plan, base_spec, {**teaser_env, **SOAK, 'LARECOMP_QA_WALL_S': '900'}, 1200,
                         'XW soak: boot + travel + arrival load, helper verify. ')}
    out = {}
    for label, (plan, spec, env, timeout, purpose) in rows.items():
        assert not S.used(label) and not (C.SNAP / f'{label}.json').exists(), f'label used: {label}'
        pp = C.SNAP / f'{label}.json'
        env = dict(env, VP_TEST_HOST=HOST)
        out[label] = (dict(plan, label=label), dict(spec, label=label, env=env, timeout_seconds=timeout,
                                                    command=[spec['command'][0], '-B', (C.SNAP / 'run2.py').as_posix(), pp.as_posix()],
                                                    purpose=purpose + __doc__.split('Read: ', 1)[1].split(' Layout', 1)[0]))
    return out


def main(argv):
    rows = build()
    if argv == ['--check']:
        print('check ok:', ', '.join(rows))
        return 0
    for label, (plan, spec) in rows.items():
        text = json.dumps(plan, indent=1)
        (C.SNAP / f'{label}.json').write_text(text, encoding='utf-8')
        (S.TEMP / f'{label}.json').write_text(text, encoding='utf-8')
        (S.TEMP / f'{label}-spec.json').write_text(json.dumps(spec, indent=1), encoding='utf-8')
        print((S.TEMP / f'{label}-spec.json').as_posix())
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
