"""XR: re-emit every XR W12 post-step layer from a given W12 mod (e.g. the coming -03c form conversion):
eyes-01, mats-01, cfg-all-02 (+ cfg-02 starters, cfg-poco-01 subset), lookat-all-01/-02, slots-all-01, first-areas-01.
Each layer is written as <standard name>-<tag>; --compare checks every one against today's layer byte for byte.
--forms widens cfg / anim-diff / slots from base folders (pm*_00_00) to every folder (form folders keep SV's folder
name, e.g. pm0050_00_11; folders without an SV source, the W18 customs, are skipped by each step).
Run with W12_env.PYTHON (toolkit flatc for eyes/mats).
Usage: XR_w12_postall.py --mod <mod dir holding romfs/> --tag T [--forms] [--compare]"""
import hashlib, json, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_w12_eyes as EY  # noqa: E402
import XR_w12_mats as MT  # noqa: E402
import XR_w12_cfg as CF  # noqa: E402
import XR_w12_cfg_all as CA  # noqa: E402
import XR_anim_diff as AD  # noqa: E402
import XR_slots_all as SL  # noqa: E402
import XR_lookat_joint as LJ  # noqa: E402
import XR_first_areas as FA  # noqa: E402

R = Path('D:/Games/Paldea/pc-agent-20261114/private')
TMP = Path('D:/Games/Paldea/temp/xr/postall')
STARTERS = ['pm1016_00_00', 'pm1010_00_00']


def subset(src, name, folders):
    out = R / name
    man = {}
    for f in folders:
        for p in sorted((R / src / 'romfs/ik_pokemon/data' / f[:6] / f).glob('*')):
            mem = 'ik_pokemon/data/%s/%s/%s' % (f[:6], f, p.name)
            (out / 'romfs' / mem).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, out / 'romfs' / mem)
            b = p.read_bytes()
            man[mem] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    (out / (name + '.json')).write_text(json.dumps({'source': src + ' subset', 'files': man}, indent=1))


def lookat_base(name, cfg_layer, report):
    cfg = json.load(open(report))
    out = R / name
    man = {}
    for g in [g for g, v in cfg.items() if (v.get('axes_tilt_deg') or 0) > 5]:
        mem = 'ik_pokemon/data/%s/%s/%s_base.tralk' % (g[:6], g, g)
        src = R / cfg_layer / 'romfs' / mem
        if src.is_file():
            (out / 'romfs' / mem).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, out / 'romfs' / mem)
            b = src.read_bytes()
            man[mem] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    (out / (name + '.json')).write_text(json.dumps({'files': man}, indent=1))


def compare(new, ref):
    a = {p.relative_to(R / new / 'romfs').as_posix(): p.read_bytes() for p in (R / new / 'romfs').rglob('*') if p.is_file()}
    b = {p.relative_to(R / ref / 'romfs').as_posix(): p.read_bytes() for p in (R / ref / 'romfs').rglob('*') if p.is_file()}
    diff = [k for k in set(a) | set(b) if a.get(k) != b.get(k)]
    return len(a), len(b), sorted(diff)[:3], len(diff)


POCO = ['Wingull', 'Buizel', 'Arrokuda', 'Lechonk', 'Tarountula', 'Pawmi', 'Hoppip', 'Wattrel']


def main(a):
    mod = Path(a[a.index('--mod') + 1])
    tag = a[a.index('--tag') + 1]
    romfs = mod / 'romfs'
    data = romfs / 'ik_pokemon' / 'data'
    glob = 'pm*/pm*_??_??' if '--forms' in a else 'pm*/pm*_00_00'
    TMP.mkdir(parents=True, exist_ok=True)
    n = {k: '%s-%s' % (k, tag) for k in ('xr-w12-eyes-01', 'xr-w12-mats-01', 'xr-w12-cfg-all-02', 'xr-w12-cfg-02',
                                          'xr-w12-cfg-poco-01', 'xr-w12-lookat-all-01', 'xr-w12-lookat-all-02',
                                          'xr-w12-slots-all-01', 'xr-first-areas-01')}
    for v in n.values():
        assert not (R / v).exists(), v
    # eyes / mats (cover every folder already)
    EY.STORE = romfs
    EY.build(n['xr-w12-eyes-01'], EY.scan())
    MT.STORE = mod
    MT.build(n['xr-w12-mats-01'], mod, MT.scan(mod))
    # cfg (scope by glob), starters, poco subset
    CF.S = data
    CA.GLOB = glob
    CA.REPORT = TMP / ('cfg-report-%s.json' % tag)
    CA.main(n['xr-w12-cfg-all-02'])
    CF.build(STARTERS, n['xr-w12-cfg-02'])
    # Poco Path ports (8): names -> folders from the W12 port report the install wrote (FA.by; was temp/XR-poco-ports.json,
    # same dict, checked XR17)
    poco = {n: FA.by[n] for n in POCO}
    subset(n['xr-w12-cfg-all-02'], n['xr-w12-cfg-poco-01'], list(poco.values()))
    # look-at
    lookat_base(n['xr-w12-lookat-all-01'], n['xr-w12-cfg-all-02'], CA.REPORT)
    LJ.X.S = data
    LJ.build(n['xr-w12-lookat-all-02'], base=n['xr-w12-lookat-all-01'], report=str(CA.REPORT))
    # slots (anim diff on this mod)
    AD.STORE = data
    AD.GLOB = glob
    diff = {f: r for f in sorted(p.name for p in data.glob(glob)) if (r := AD.one(f))}
    SL.diff, SL.S = diff, data
    out = R / n['xr-w12-slots-all-01']
    man = {}
    for g in sorted(diff):
        SL.fix(g, out, man)
    (out / (n['xr-w12-slots-all-01'] + '.json')).write_text(json.dumps({'source': 'XR_slots_all.py', 'files': man}, indent=1))
    FA.build(n['xr-first-areas-01'], rename={k: v for k, v in n.items()})
    if '--compare' in a:
        for k, v in n.items():
            if (R / k).exists():
                print('%-22s new %4d ref %4d files; differing %d %s' % (k, *compare(v, k)[:2], compare(v, k)[3], compare(v, k)[2]))


if __name__ == '__main__':
    main(sys.argv[1:])
