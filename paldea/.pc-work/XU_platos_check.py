"""XU r45: pre-launch check for XU_platos_run.py specs (no game, no mount). Checks what the run would refuse mid-mount:
runner + plan present, DT release and its placements, walker layer files match its manifest, every extended DT file
still equals DT's release copy, navmesh stage (XU_NAV) built with members matching xa-overlay.json.
    XU_platos_check.py SPEC.json ...   -> 'label: PASS' / 'label: FAIL <why>'; exit 1 on any FAIL
"""
import hashlib, json, sys
from pathlib import Path

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
DT = PRIV / 'chatgpt/DT/dt-los-platos-a01/p1_wrlv'
ROOT_DIR = 'world/ik_scene/field/area/p1_wrlv_/'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check(spec):
    s = json.loads(Path(spec).read_text(encoding='utf-8'))
    runner, plan = Path(s['command'][-2]), Path(s['command'][-1])
    for p in (runner, plan, DT.parent / 'placements.json'):
        if not p.is_file():
            return f'missing {p}'
    ctl = json.loads(plan.read_text(encoding='utf-8'))
    if 'dt_town_ingredient' not in ctl:
        return 'plan has no dt_town_ingredient'
    name = s['env'].get('XU_WALKERS', 'xu-npc-paths-01b')
    lay = PRIV / name
    if not (lay / f'{name}.json').is_file():
        return f'walker layer {name} not built'
    for rel_r, row in json.loads((lay / f'{name}.json').read_text(encoding='utf-8'))['files'].items():
        if sha(lay / rel_r) != row['sha256']:
            return f'walker layer changed: {rel_r}'
        rel = rel_r.removeprefix('romfs/')
        if (DT / rel).is_file() and row.get('base_sha256') and sha(DT / rel) != row['base_sha256']:
            return f'DT copy changed under extended file {rel}'
    nav = s['env'].get('XU_NAV', 'xa-nav-route-02')
    if nav != 'none':
        st = PRIV / nav
        if not (st / 'xa-overlay.json').is_file() or not (st / 'xa-manifest.json').is_file():
            return f'navmesh stage {nav} not built yet'
        for rel, row in json.loads((st / 'xa-overlay.json').read_text(encoding='utf-8'))['files'].items():
            if not rel.startswith(ROOT_DIR) and sha(st / 'romfs' / rel) != row['sha256']:
                return f'navmesh stage changed: {rel}'
    return 'PASS'


if __name__ == '__main__':
    bad = 0
    for p in sys.argv[1:] or sys.exit(__doc__):
        try:
            v = check(p)
        except Exception as e:                      # noqa: BLE001
            v = f'{type(e).__name__}: {e}'
        bad |= v != 'PASS'
        print(f"{Path(p).stem.removesuffix('-spec')}: {v if v == 'PASS' else 'FAIL ' + v}")
    sys.exit(bad)
