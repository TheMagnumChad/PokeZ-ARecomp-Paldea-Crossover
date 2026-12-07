"""NZ: boot straight into an Area Zero room with the NR-fixed GC NPCs (GC_SUFFIX stage, GC_stage.py). Static authoring only.

  NZ_gc_run.py <control.json> --dry-check   static: stage SHAs, prerequisites, mod clashes, path lengths
  NZ_gc_run.py <control.json>               run (lead slot only: hidden, muted, private save copy)

Same layer as GC_run (CE doors-02 + W4Z p1_az0b + EA doors-04, W12 + W16, gc mod, gc containers linked into the private
room roots) but the private travel row is retargeted to the room's own door arrival (EA door_pairs) instead of the Zero
Gate, so the first frames are inside p1_ei11 (station 1) or p1_ei21 (Zero Lab) with the room's NPC 1 unit ahead.
Needs W4Z_w4z-az-st01 and EA_ea-rooms-st01 first (both static, lead slot). Run env: W6_TALK=tf21 GC_SUFFIX=-nz1.
Control key nz_gc: {'room': 'p1_ei11' | 'p1_ei21', 'travel_position': [x, y, z]}; the control label is the QA label."""
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import GC_run as R  # noqa: E402  (imports GC_stage with the GC_SUFFIX / W6_TALK of this process)

G = R.G
KEY = 'nz_gc'
ROOMS = ('p1_ei11', 'p1_ei21')
VALUE = {'trainers': 'stand-in', 'qa_warp': False}


def check_value(value, label):
    pos = value.get('travel_position')
    if value.get('room') not in ROOMS or not (isinstance(pos, list) and len(pos) == 3
                                              and all(isinstance(v, (int, float)) for v in pos)):
        raise ValueError(f'Unexpected NZ GC control {value!r}')
    if not G.STAGE.name.endswith(G.SUFFIX) or not G.SUFFIX or not G.TF21:
        raise ValueError(f'Run with GC_SUFFIX set and W6_TALK=tf21 (stage {G.STAGE.name})')


def dry_check(value, label):
    import CE_transitions as ce
    import EK5_run
    check_value(value, label)
    manifest = G.verify()
    needs = R.prerequisites()
    da, generated = ce.checked_stage(ce.BASE)
    members = EK5_run.base_members() | {p.split('/romfs/', 1)[1] for p in generated if p.startswith('mods/')}
    if clash := sorted(set(manifest['files']) & members):
        raise ValueError(f'members replaced by two mods: {clash[:3]}')
    root = ce.PRIVATE / 'unified-za-qa' / label / 'data' / 'mods' / G.MOD / 'romfs'
    longest = max(len(str(root / rel)) for rel in manifest['files'])
    if longest >= 260:
        raise ValueError(f'mounted path too long: {longest}')
    return {'stage': G.STAGE.name, 'room': value['room'], 'files': len(manifest['files']), 'clash': 0,
            'longest_gc_path': longest, 'missing': [f'{n} <- {s}' for n, ok, s in needs if not ok]}


def mount(value, data):
    data = Path(data).resolve(strict=True)
    label = data.parent.name
    check_value(value, label)
    manifest = G.verify()
    if missing := [f'{n} ({s})' for n, ok, s in R.prerequisites() if not ok]:
        raise ValueError(f'NZ prerequisites not staged: {missing}')
    import CE_transitions as ce
    import EA_area_zero_rooms as ea
    import W16_mount
    import za_w12_for_w17
    from za_w4_area_layer import route

    ea.LABEL = label
    report = ea.du.checked_files(ea.BASE)
    ea.mount({'stage': ea.BASE.name, 'area': ea.FIELD,
              'travel_position': report['exterior_support']['replay']}, data)
    for logical, body in route(value['room'], value['travel_position']).items():
        ea.replace_private(data / ce.MOD / logical, body)          # boot inside the room
    za_w12_for_w17.mount(data)
    W16_mount.mount(data)

    dst = data / 'mods' / G.MOD
    if dst.exists():
        raise ValueError('gc mod already mounted')
    others = list((data / 'mods').iterdir())
    for rel, source in R.sources(VALUE, manifest).items():
        if hit := [m.name for m in others if G.E.long_path(m / 'romfs' / rel).exists()]:
            raise ValueError(f'{rel} is also replaced by {hit}')
        target = G.E.long_path(dst / 'romfs' / rel)
        os.makedirs(target.parent, exist_ok=True)
        shutil.copyfile(G.E.long_path(source), target)
    shutil.copyfile(G.OVERLAY / 'mods' / G.MOD / 'mod.json', dst / 'mod.json')
    for area, links in manifest['root_links'].items():
        for path in ce.aliases(ce.root_path(area)):
            target = data / ce.MOD / path
            body = target.read_bytes()
            for link in links:
                body = G.E.link(body, link)
            ea.replace_private(target, body)                       # never write through a hard link
    return {'mode': 'nz-gc', 'room': value['room'], 'stage': G.STAGE.name, 'files': len(manifest['files']),
            'linked_areas': sorted(manifest['root_links'])}


if __name__ == '__main__':
    path = Path(sys.argv[1])
    plan = json.loads(path.read_bytes())
    if sys.argv[2:] == ['--dry-check']:
        print(json.dumps(dry_check(plan[KEY], plan['label'])))
        raise SystemExit(0)
    import run_unified_za_qa as qa
    qa.LAYERS[KEY] = 'NZ_gc_run'
    raise SystemExit(qa.main(path))
