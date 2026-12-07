"""XU: Los Platos walker proof run (hidden, muted, private save; GR_run's DT town route).

Mount order (one runner, no VH stack: the VH runner can only land at its RF beach/estate points, ~430 m away):
  1 GR_run town mount: W4Town p1_wrlv world + DT release dt-los-platos-a01 (dt_town_ingredient, BC5 light)
  2 walker layer (XU_WALKERS, default xu-npc-paths-01b): its placement/transform tables and t02 leaf replace DT's
    copies in place (each target must still be DT's byte-exact file: the layer extends it); its param_ai tables
    go to mods/xu-walkers/romfs
  3 navmesh stage (XU_NAV, default xa-nav-route-02 = the route-tile job, covers 04_02): trnm/imaps/resident/imap
    sub-scenes to mods/xu-walkers/romfs; its 2 links added to every mounted p1_wrlv root (UI_navmesh.mount_nav's
    method = XA_root_compose's result for this one-root-writer stack)
    XU_platos_run.py CONTROL.json           run (through run_unified_za_qa, like GR_run)
    XU_platos_run.py --spec [LABEL]         -> D:/Games/Paldea/temp/xu/proof/LABEL.json + LABEL-spec.json (not queued)
"""
import hashlib, json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import DT_town_npcs as dt  # noqa: E402
import GR_run as gr  # noqa: E402
import run_unified_za_qa as qa  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
HERE = Path(__file__).resolve().parent
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
OUT = Path('D:/Games/Paldea/temp/xu/proof')
DT_RELEASE = 'dt-los-platos-a01'
MOD = 'mods/xu-walkers/romfs'
ROOT_DIR = 'world/ik_scene/field/area/p1_wrlv_/'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def _put(path, raw):
    path = Path(dt.target(path.parent, path.name))
    path.parent.mkdir(parents=True, exist_ok=True)
    if os.path.lexists(path):
        os.unlink(path)                      # never write through a hard link into a sealed stage
    with open(path, 'xb') as f:
        f.write(raw)


def mount_walkers(data, name):
    lay = PRIV / name
    man = json.loads((lay / f'{name}.json').read_text(encoding='utf-8'))
    dtroot = PRIV / 'chatgpt/DT' / DT_RELEASE / 'p1_wrlv'
    done = {}
    for rel_r, proof in man['files'].items():
        rel = rel_r.removeprefix('romfs/')
        raw = (lay / rel_r).read_bytes()
        if sha(raw) != proof['sha256']:
            raise ValueError(f'walker layer changed: {rel}')
        hits = [p for p in Path(data).glob('mods/*/romfs') if (p / rel).is_file()]
        if (dtroot / rel).is_file():         # an extended DT file: replace DT's mounted copy, which must be DT's own
            base = sha((dtroot / rel).read_bytes())
            if len(hits) != 1 or sha((hits[0] / rel).read_bytes()) != base:
                raise ValueError(f'expected exactly one mounted DT copy of {rel}')
            _put(hits[0] / rel, raw)
            done[rel] = hits[0].parent.name
        else:
            if hits:
                raise ValueError(f'{rel} already mounted by {hits[0].parent.name}')
            _put(Path(data) / MOD / rel, raw)
            done[rel] = 'xu-walkers'
    return done


def mount_nav(data, name):
    from UI_navmesh import add_links
    st = PRIV / name
    if not st.is_dir():
        raise FileNotFoundError(f'navmesh stage {st} not built yet (region job)')
    ov = json.loads((st / 'xa-overlay.json').read_text(encoding='utf-8'))
    man = json.loads((st / 'xa-manifest.json').read_text(encoding='utf-8'))
    n = 0
    for rel, row in ov['files'].items():
        if rel.startswith(ROOT_DIR):
            continue                          # the stage's own roots are VH-base roots: links are added below
        raw = (st / 'romfs' / rel).read_bytes()
        if sha(raw) != row['sha256']:
            raise ValueError(f'navmesh stage changed: {rel}')
        if any((p / rel).exists() for p in Path(data).glob('mods/*/romfs')):
            raise ValueError(f'navmesh member already mounted: {rel}')
        _put(Path(data) / MOD / rel, raw)
        n += 1
    edited = []
    for romfs in sorted(Path(data).glob('mods/*/romfs')):
        for leaf in ('p1_wrlv.trscn', 'p1_wrlv_0.trscn'):
            t = romfs / ROOT_DIR / leaf
            if t.is_file():
                _put(t, add_links(t.read_bytes(), man['links']))
                edited.append(f'{romfs.parent.name}/{leaf}')
    if not edited:
        raise ValueError('no mounted p1_wrlv root to link the navmesh into')
    return {'nav_stage': name, 'nav_files': n, 'nav_links': man['links'], 'roots_edited': edited}


def mount(value, data):
    gr.key = 'dt_town_ingredient'
    report = gr.mount(value, data)
    report['xu_walkers'] = mount_walkers(data, os.environ.get('XU_WALKERS', 'xu-npc-paths-01b'))
    if os.environ.get('XU_NAV', 'xa-nav-route-02') != 'none':
        report['xu_nav'] = mount_nav(data, os.environ.get('XU_NAV', 'xa-nav-route-02'))
    for folder, _, files in os.walk(data):           # GR_run's path-length rule, again after our writes
        for f in files:
            if len(os.path.abspath(os.path.join(folder, f))) >= 260:
                raise ValueError(f'Mounted path exceeds 259 characters: {folder}/{f}')
    return report


# ------------------------------------------------------------------ spec (static; not queued)
LAND = (2452.0, -1104.0)            # between T02path02's start (2463.5, -1101.6) and T02path04's (2441.7, -1115.1)
PREFIX = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10,9000:A:10,9300:A:10,9550:B:10'
PANS = [(10000 + 900 * k, 'RSTICK_RIGHT', 90) for k in range(7)]     # slow look-around, 7 x ~50 deg
CAPS = [8750, 9600, *range(9900, 16200, 400)]                   # 18 (lint limit)


def spec(label):
    import XU_ground as G
    src = json.loads(Path('D:/Games/Paldea/temp/rd-qm/rdq-dt-cortondo-plaza-a02.json').read_text(encoding='utf-8'))
    gsp = json.loads(Path('D:/Games/Paldea/temp/rd-qm/rdq-gr-dt-spec.json').read_text(encoding='utf-8'))
    y, st = G.snap(LAND[0], LAND[1], 59.6)
    assert st == 'collider'
    holders = [r['name'] for r in json.loads((PRIV / 'chatgpt/DT' / DT_RELEASE / 'placements.json').read_text())][:2]
    ing = dict(src['dt_town_ingredient'], travel_position=[LAND[0], round(y + 0.05, 3), LAND[1]], release=DT_RELEASE,
               require_holders=holders)
    control = dict(src, label=label, stop_frame=16300, capture_frames=CAPS,
                   input=PREFIX + ',' + ','.join(f'{f}:{b}:{d}' for f, b, d in PANS), dt_town_ingredient=ing)
    OUT.mkdir(parents=True, exist_ok=True)
    cp, sp = OUT / f'{label}.json', OUT / f'{label}-spec.json'
    for p in (cp, sp):
        if p.exists():
            raise SystemExit(f'{p} exists: choose a new label')
    cp.write_text(json.dumps(control, indent=1) + '\n', encoding='utf-8')
    s = dict(gsp, label=label, timeout_seconds=2400,
             command=[PY, '-B', (HERE / 'XU_platos_run.py').as_posix(), cp.as_posix()],
             env=dict(gsp['env'], XU_WALKERS='xu-npc-paths-01b', XU_NAV='xa-nav-route-02'),
             purpose=('XU Los Platos walker proof (hidden, muted, private save copy, scripted input). GR_run DT town route '
                      f'({DT_RELEASE}) + walker layer xu-npc-paths-01b (stock patrol pattern: template 16570 self re-arm + '
                      'looping walk path_move) + navmesh xa-nav-route-02 (route-tile region job; must be built first) '
                      f'linked into the p1_wrlv root. Lands at {LAND} beside T02path02/04 starts; stands; 7 slow camera '
                      'pans f10000-15400. READ: f9600 (arrival, walkers at their start points 10-15 m away), then every '
                      '400 f to 15900: the adult man (tr0780, path02) and young man (tr0630, path04) must change place '
                      'between frames, feet on the ground, walk clip (not sliding), turning at the path ends; '
                      'tr0790 (path03) starts 90 m SW and may appear only far. FAIL = walkers frozen at the start '
                      '(navmesh/template not running) or missing (placement).'))
    sp.write_text(json.dumps(s, indent=1) + '\n', encoding='utf-8')
    print(sp.as_posix())


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--spec']:
        spec(a[1] if len(a) > 1 else 'xu-platos-walk-a01')
    elif len(a) == 1:
        qa.LAYERS['dt_town_ingredient'] = '__main__'
        raise SystemExit(qa.main(a[0]))
    else:
        raise SystemExit(__doc__)
