"""OA: the SV house with SV Mom (NS ntmom) + MW's SV-matching interior light (+ optional mh-28 SV camera view). Static.

Why (JN_house_hang.md "OA"): nt-ek5-mom loads the full SV house with SV Mom but renders overexposed (mean ~179) because the
registry row still names Z-A's stock p1_acad light (JH.STOCK_LIGHTS). MW (KA_bedroom.md "MW: SV-matching interior light",
MW_light.py, private stage ka-02) built the SV light files for the older KA bedroom stage; this stage lays the same light on
the NS ntmom house (nr-ek5-house-01 + REV 04 SV Mom pack). No light value is edited.
  OA_LIGHT=wd (default)  selectors [ka_svtone (SV master tone-map rows), fel_t01_i01_ka (SV interior, no Sky group), '']
  OA_LIGHT=we            selectors [fel_t01_i01_kz, '', '']   (Z-A tone curve kept; fallback if wd looks washed or crushed)
Stage private/oa-house-<v>-01 = every ns-ek5-house-ntmom-01 member, with the registry member rebuilt on MW's stack
(E.registry(MW.STACKS[v]), replacing the stock-light row), plus MW's light files for that variant (+ their probes).

Specs (--specs): current host za-mh-17 (fo-open-trace) and za-mh-28 (sv-camera, LARECOMP_SV_CAMERA=1, W7 arrival for the area
name). The mh-28 camera path is OA_run.py (KL_run with this layer).

  OA_house.py                       build in memory, print summary
  OA_house.py --stage / --check     write private/oa-house-<v>-01 once / rebuild and compare every byte (needs OA_LIGHT)
  OA_house.py --specs               write D:/Games/Paldea/temp/oa/*.json and oa-new-specs.txt
  OA_house.py <plan.json> [--dry-check]   mh-17 plans run it; mh-28 plans go through OA_run.py
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
os.environ['NS_VARIANT'] = 'ntmom'                # NS_house reads this at import
os.environ.setdefault('W6_TALK', 'tf21')

import NS_house as NS  # noqa: E402
import MW_light as MW  # noqa: E402

NR = NS.NR
PRIVATE, TEMP, RUNS = NS.PRIVATE, NS.TEMP, NS.RUNS
sha, require, long = NS.sha, NS.require, NS.long
LIGHT = os.environ.get('OA_LIGHT', 'wd')
require(LIGHT in MW.STACKS, f'OA_LIGHT={LIGHT!r}, want one of {sorted(MW.STACKS)}')
STAGE = PRIVATE / f'oa-house-{LIGHT}-01'
LAYER = 'OA_house'


# ------------------------------------------------------------------------------------------------ build
def build():
    files, report = NS.build()
    files = dict(files)
    B, E = NS.ek5()
    member, registry = E.registry(MW.STACKS[LIGHT])
    require(member in files, f'NS house lacks the registry member {member}')
    require(files[member] != registry, 'registry did not change (stock light stack still named?)')
    files[member] = registry
    light = MW.staged(LIGHT)
    for m, b in light.items():
        require(m not in files, f'light member clashes with an NS member: {m}')
        files[m] = b
    require(max(len(m) for m in files) < 200, 'member path too long')
    return files, dict(report, base='ns-ek5-house-ntmom-01 (NS ntmom)', oa_light=LIGHT, selectors=MW.STACKS[LIGHT],
                       registry_member=member, light_members=sorted(light), members=len(files))


def stage(check=False):
    files, report = build()
    man = {m: {'sha256': sha(b), 'size': len(b)} for m, b in sorted(files.items())}
    if check:
        old = json.loads((STAGE / 'manifest.json').read_bytes())
        require(old['files'] == man, 'OA stage differs from a rebuild')
        for m, b in files.items():
            require(long(STAGE / 'romfs' / m).read_bytes() == b, f'OA staged byte change {m}')
        return {'check': 'passed', 'members': len(files), 'light': LIGHT}
    require(not STAGE.exists(), f'OA stage exists: {STAGE}; use --check')
    for m, b in files.items():
        t = long(STAGE / 'romfs' / m)
        os.makedirs(t.parent, exist_ok=True)
        with open(t, 'xb') as s:
            s.write(b)
    (STAGE / 'manifest.json').write_text(json.dumps({'kind': 'oa_sv_house_sv_light', 'light': LIGHT, 'base': 'ns-ek5-house-ntmom-01',
                                                     'report': report, 'files': man, 'native_verified': False},
                                                    indent=1, default=str), encoding='utf-8')
    return {k: report[k] for k in ('base', 'oa_light', 'selectors', 'registry_member', 'light_members', 'members')}


def staged():
    man = json.loads((STAGE / 'manifest.json').read_bytes())['files']
    files = {}
    for m, e in man.items():
        b = long(STAGE / 'romfs' / m).read_bytes()
        require(sha(b) == e['sha256'], f'OA staged file changed: {m}')
        files[m] = b
    return files


# ------------------------------------------------------------------------------------------------ layer
def select(value):
    return NS.select(value)


def mount(value, data):
    """NS's mount (ek5-tf21 + NR + NS ntmom members), then the OA members on top (registry row + light files)."""
    B, E = NS.ek5()
    out = NS.mount(value, data)
    romfs = Path(data) / 'mods' / E.MOD / 'romfs'
    files = staged()
    manifest = set(E.verify()['files'])
    for member in [m for m in files if m in manifest and long(romfs / m).is_file()]:
        long(romfs / member).unlink()
    for member, body in files.items():
        t = long(romfs / member)
        os.makedirs(t.parent, exist_ok=True)
        t.write_bytes(body)
    return dict(out, oa=LIGHT, oa_written=len(files))


def dry_check(plan):
    report = NS.dry_check(plan)
    report['oa'] = {'light': LIGHT, 'written': len(staged())}
    return report


def mh17():
    M = NS.mh17()
    M.LAYERS['w6c_ingredient'] = M.LAYERS['w6c_ingredient'] | {LAYER}
    return M


# ------------------------------------------------------------------------------------------------ specs
# Same boot/save as nt-ek5-mom (house jump A f3010). Sweep = four right-stick quarter turns (as ka-ek5-wd), no tilt (the
# NT frames showed RSTICK_UP pointing at the ceiling). Compare each capture with the wb/nt-ek5-mom frames (mean ~173-179).
SWEEP_CAPTURES = [4220, 5600, 6300, 6900, 7500, 8100, 8900]
SWEEP_STOP = 9000
# mh-28 SV camera: the follow camera sits at the player (yaw 0, pitch -20, 3.9 m); the right stick only nudges it inside
# +-25 deg yaw / -10..+15 deg pitch and springs back. So instead of full turns: rest views, a right nudge, a left nudge, rest.
CAM_INPUT = ['6000:RSTICK_RIGHT:45', '7000:RSTICK_LEFT:45', '8000:RSTICK_UP:30']
CAM_CAPTURES = [4220, 5600, 5900, 6300, 6700, 7300, 7700, 8300, 8700, 9100]
CAM_STOP = 9200
# (label, host, light)
SPECS = [('oa-ek5-wd', 'mh17', 'wd'), ('oa-ek5-we', 'mh17', 'we'), ('oa-cam-wd', 'mh28', 'wd'), ('oa-cam-we', 'mh28', 'we')]


def specs():
    from W6C_run import BOOT
    base = json.loads((TEMP / 'nt' / 'nt-ek5-mom.json').read_bytes())
    sbase = json.loads((TEMP / 'nt' / 'nt-ek5-mom-spec.json').read_bytes())
    require(base['input'].startswith(BOOT), 'nt-ek5-mom boot changed')
    folder = TEMP / 'oa'
    folder.mkdir(parents=True, exist_ok=True)
    qa = PRIVATE / 'unified-za-qa'
    out = []
    for label, host, light in SPECS:
        require(not (RUNS / label).exists() and not (qa / label).exists(), f'label used: {label}')
        require((PRIVATE / f'oa-house-{light}-01' / 'manifest.json').is_file(), f'stage oa-house-{light}-01 missing; --stage it')
        plan = {k: v for k, v in base.items() if k != 'fo_host'}
        plan['label'] = label
        if host == 'mh17':
            keys = [BOOT, '6000:RSTICK_RIGHT:45', '6600:RSTICK_RIGHT:45', '7200:RSTICK_RIGHT:45', '7800:RSTICK_RIGHT:45']
            plan.update(stop_frame=SWEEP_STOP, capture_frames=SWEEP_CAPTURES, input=','.join(keys),
                        fo_host=dict(base['fo_host'], layers={'w6c_ingredient': LAYER}))
            runner, host_text = 'OA_house.py', 'za-mh-17 + fo-open-trace (Z-A free camera)'
            what = ('bedroom with SV light, no SV camera: four right-stick quarter turns (f6000/6600/7200/7800), captures '
                    'f4220/5600/6300/6900/7500/8100/8900. Compare mean brightness with nt-ek5-mom (~179) and the SV '
                    'bedroom look: pass = room clearly darker/warmer than wb/nt, not black, walls/window/SV Mom visible, '
                    'no hang (the house itself loads as nt-ek5-mom).')
        else:
            keys = [BOOT, *CAM_INPUT]
            plan.update(stop_frame=CAM_STOP, capture_frames=CAM_CAPTURES, input=','.join(keys),
                        svc_host={'module': 'sv-camera', 'env': {'LARECOMP_SV_CAMERA': '1'}, 'log_prefix': '[sv-camera]',
                                  'layers': {'w6c_ingredient': LAYER}},
                        w7_arrival_env={'LARECOMP_W7_ARRIVAL': '1'})
            runner, host_text = 'OA_run.py', 'za-mh-28 (needs the mh-28 build + smoke) with LARECOMP_SV_CAMERA=1 + W7 arrival'
            what = ('SV house on the SV camera module: profile sv_house_t01_i01 (yaw 0, pitch -20, 3.9 m, offset y 1.1, '
                    'delay 0.4, nudge +-25/-10..+15, 7 scroll stops). Input: rest f4220-5600, right nudge f6000, left nudge '
                    'f7000, up nudge f8000, captures every ~400. NOTE: mh-28 has SVC_POSE_PINNED=0, so mode 1 only COMPUTES '
                    'and logs the SV pose ("[sv-camera] pose ..."); the Z-A camera is not moved yet. Pass = profile on + '
                    'pose lines match the SV rest pose, no hang; frames show the SV framing only once the pose sink is pinned.')
        plan_path = folder / f'{label}.json'
        plan_path.write_text(json.dumps(plan, indent=1), encoding='utf-8')
        env = {k: v for k, v in sbase['env'].items() if k != 'NS_VARIANT'}
        env['OA_LIGHT'] = light
        spec = dict(sbase, label=label, env=env,
                    command=[sbase['command'][0], '-B', str(HERE / runner).replace('\\', '/'), str(plan_path).replace('\\', '/')],
                    purpose=f'OA SV house + SV Mom (NS ntmom pack chars3g-nt-01) + MW SV light ({light}: '
                            f'{MW.STACKS[light]}) on stage oa-house-{light}-01, {host_text}. {label}: {what}')
        sp = folder / f'{label}-spec.json'
        sp.write_text(json.dumps(spec, indent=1), encoding='utf-8')
        out.append(str(sp).replace('\\', '/'))
    return out


def plan_rules(plan):
    host = plan.get('fo_host') or plan.get('svc_host')
    require(host and host.get('layers') == {'w6c_ingredient': LAYER}, f'OA plans must register layer {LAYER}')
    require(plan['w6c_ingredient']['trainers'] == 'stand-in', 'OA covers the stand-in variant only')


def main(argv):
    if not argv:
        print(json.dumps(build()[1], indent=1, default=str))
        return 0
    if argv == ['--stage']:
        print(json.dumps(stage(), default=str))
        return 0
    if argv == ['--check']:
        print(json.dumps(stage(check=True)))
        return 0
    if argv == ['--specs']:
        print('\n'.join(specs()))
        return 0
    path = Path(argv[0])
    plan = json.loads(path.read_bytes())
    plan_rules(plan)
    if 'fo_host' not in plan:
        raise SystemExit('mh-28 plans run through OA_run.py')
    if argv[1:] == ['--dry-check']:
        print(json.dumps(dry_check(plan)))
        return mh17().main(['--check', str(path)])
    if argv[1:]:
        raise SystemExit(__doc__)
    return mh17().main([str(path)])


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
