"""XU: Academy hall walker proof runner = XA_room_proof (XB11 door round trip + room navmesh xa-roomnav-p1_acad-03 +
its links in the room root XB11 composes) + layer xu-npc-paths-03: its walker leaf linked into that same composed
root, and its four tables (placement, transform, action_template_1, path_move) written over the stack's effective
copies, each of which must still be the base the layer was built on (sha256 in the layer manifest).
Plan key 'xa_room_walker' = {'room': 'a_sch_entrance01', 'xu_layer': 'xu-npc-paths-03'}.
    XU_acad_run.py [--check] PLAN.json
    XU_acad_run.py --spec [LABEL]   -> D:/Games/Paldea/temp/xu/proof/LABEL.json + LABEL-spec.json (twin of
                                       xb11-academy-a01 with XA's in-room captures; not queued)
"""
import hashlib, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import XA_room_proof as XA  # noqa: E402

KEY = XA.KEY
PRIV = XA.PRIV
OUT = Path('D:/Games/Paldea/temp/xu/proof')
AREA = {'a_sch_entrance01': 'p1_acad'}


def effective(rel, files):
    """The stack's copy of rel: this overlay's own member, else the candidate group / pinned mods, else stock."""
    if rel in files:
        b = files[rel]
        return b if isinstance(b, (bytes, bytearray)) else Path(b).read_bytes()
    X = XA.X
    pin = X.ce.read_json(X.old.SHARED / 'current.json')
    for root in [X.old.xb.group(X.city.LAYERS) / 'romfs', *(Path(r) / 'romfs' for r in pin['mods'].values())]:
        if (root / rel).is_file():
            return (root / rel).read_bytes()
    import XU_npc_paths_build as B
    return (B.ZA / rel).read_bytes()


def overlay_members(value):
    from DU_interiors import ce, scene
    files = XA.overlay_members(value['room'])
    lay = PRIV / value['xu_layer']
    man = json.loads((lay / f"{value['xu_layer']}.json").read_text(encoding='utf-8'))
    for rel, want in man['base_sha256'].items():
        if hashlib.sha256(effective(rel, files)).hexdigest() != want:
            raise ValueError(f'{rel}: the stack copy is not the base {value["xu_layer"]} was built on; rebuild it')
    area = AREA[value['room']]
    for rel_r, row in man['files'].items():
        rel = rel_r.removeprefix('romfs/')
        if '/area/' in rel and f'/area/{area}/' not in rel:
            continue                                      # other room's leaf (p1_eh09): not part of this route
        raw = (lay / rel_r).read_bytes()
        if hashlib.sha256(raw).hexdigest() != row['sha256']:
            raise ValueError(f'walker layer changed: {rel}')
        files[rel] = raw
    link = man['links'][area]
    for path in ce.aliases(ce.root_path(area)):
        src = files.get(path) or XA.X.old.xb.group(XA.X.city.LAYERS) / 'romfs' / path
        root = scene.parse(bytes(src if isinstance(src, (bytes, bytearray)) else Path(src).read_bytes()))
        if link not in root['deps']:
            root['objects'].append(scene.subscene(link))
            root['deps'].append(link)
        files[path] = ce.encode_scene(root)
    return files


def overlay(value, romfs):
    for logical, body in overlay_members(value).items():
        target = Path(romfs) / logical
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(body, Path):
            os.link(body, target)
        else:
            with target.open('xb') as stream:
                stream.write(body)


def run(path, check):
    plan = json.loads(Path(path).read_text(encoding='utf-8'))
    files = overlay_members(plan[KEY])
    if check:
        print(f"{plan[KEY]['room']}: {len(files)} overlay files checked (navmesh, links, walker leaf + tables)")
        return 0
    if (XA.X.old.xb.QA / plan['label']).exists() or os.environ.get('VP_TEST_HOST') != 'za-mh-75':
        raise ValueError('Expected fresh QA path on mh-75')
    import run_unified_za_qa as qa
    sys.modules['XU_acad_run'] = sys.modules[__name__]
    qa.LAYERS[KEY] = 'XU_acad_run'
    return qa.main(path)


def spec(label):
    src = json.loads(Path('D:/Games/Paldea/temp/xb/xb11-academy-a01.json').read_text(encoding='utf-8'))
    ssp = json.loads(Path('D:/Games/Paldea/temp/xb/xb11-academy-a01-spec.json').read_text(encoding='utf-8'))
    xa = json.loads(Path('D:/Games/Paldea/temp/xa/xa-acad-walk-01.json').read_text(encoding='utf-8'))
    cp, sp = OUT / f'{label}.json', OUT / f'{label}-spec.json'
    for p in (cp, sp):
        if p.exists():
            raise SystemExit(f'{p} exists: choose a new label')
    control = {k: v for k, v in src.items() if k != 'xb11_early'}
    control.update(label=label, capture_frames=xa['capture_frames'],
                   **{KEY: {'room': src['xb11_early'], 'xu_layer': 'xu-npc-paths-03'}})
    s = dict(ssp, label=label, command=[ssp['command'][0], '-B', (HERE / 'XU_acad_run.py').as_posix(), cp.as_posix()],
             purpose=('XU Academy hall walker proof, twin of xb11-academy-a01 (hidden, muted, private save copy, '
                      'scripted input): XB11 academy door round trip + room navmesh xa-roomnav-p1_acad-03 (must be '
                      'built) + xu-npc-paths-03 walker leaf linked in the composed p1_acad root; SV a_sch_entrance01 '
                      'paths 01/02 (ground floor, out and back) and 03 (upper gallery y 11.2). READ: room f10100 then '
                      'every 150 f to 11900: two students (tr0630 youth m, tr0680 youth f) walk the hall floor and one '
                      'the gallery, feet on the floor, walk clip, turning at path ends. FAIL = frozen at start '
                      '(navmesh/template) or missing (placement / link).'))
    OUT.mkdir(parents=True, exist_ok=True)
    cp.write_text(json.dumps(control, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    sp.write_text(json.dumps(s, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(sp.as_posix())


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--spec']:
        spec(a[1] if len(a) > 1 else 'xu-acad-walk-a01')
    elif a:
        raise SystemExit(run(Path(a[-1]), '--check' in a))
    else:
        raise SystemExit(__doc__)
