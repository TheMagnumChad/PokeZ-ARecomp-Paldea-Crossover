"""MS: parametric room view runner (fresh labels). Static authoring only; the lead runs it.

Plan key 'ms_room' = {family, area, stage, spawn, kn}:
  family 'ea'  Area Zero / Underdepths rooms on the EA doors-04 stage (EA_area_zero_rooms), any label
  family 'eh'  Academy rooms on DY city-02 + EH rooms-01, then the KN-03 room files for `area` laid over it
The mount reuses EA/EH's own checked mounts, then rewrites the travel tables so the player starts at `spawn` in `area`.
Does not touch EA_/EH_/DS_/EB_ scripts (their LABEL checks are bypassed by patching the module attribute).
usage: MS_room_run.py <plan.json>
"""
import sys
from pathlib import Path

PY_LABEL_PREFIX = 'ms-'


def _retarget(ce, data, area, spawn):
    from DN_terarium import long_path
    from EA_area_zero_rooms import replace_private
    from za_w4_area_layer import route
    for path, body in route(area, spawn).items():
        replace_private(long_path(Path(data) / ce.MOD / path), body)


def mount(value, data):
    import DU_interiors as du
    from DU_interiors import ce
    data = Path(data).resolve(strict=True)
    label = data.parent.name
    if not label.startswith(PY_LABEL_PREFIX) or data != ce.PRIVATE / 'unified-za-qa' / label / 'data':
        raise ValueError('MS requires its fresh private QA copy')
    area, spawn = value['area'], [float(v) for v in value['spawn']]
    if value['family'] == 'ea':
        import EA_area_zero_rooms as ea
        ea.LABEL = label
        if value['stage'] != ea.BASE.name or area not in ea.ROOMS.values():
            raise ValueError('Unexpected EA stage or room')
        report = du.checked_files(ea.BASE)
        state = ea.mount({'stage': ea.BASE.name, 'area': ea.FIELD,
                          'travel_position': report['exterior_support']['replay']}, data)
        _retarget(ce, data, area, spawn)
        return {**state, 'room': area, 'spawn': spawn}
    if value['family'] == 'eh':
        import EH_academy_rooms as eh
        from DN_terarium import long_path
        from EA_area_zero_rooms import replace_private
        if value['stage'] != eh.BASE.name or area not in set(eh.rooms().values()):
            raise ValueError('Unexpected EH stage or room')
        state = eh.mount(eh.BASE.name, data)
        manifest = ce.read_json(ce.LEGACY_BASE / 'manifest.json')
        registry = manifest['registry_file']
        kn = ce.PRIVATE / value['kn'] / area
        files = du.checked_files(kn)['files']
        for p, row in files.items():
            rel = registry if registry.endswith('/romfs/' + p) else ce.MOD + p
            target = long_path(data / rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and ce.digest(target.read_bytes()) == row['sha256']:
                continue
            replace_private(target, ce.verified(kn / 'romfs' / p, row))
        _retarget(ce, data, area, spawn)
        return {**state, 'room': area, 'spawn': spawn, 'kn_files': len(files)}
    raise ValueError('Unknown MS room family')


def main(argv):
    from world_source_args import world_args
    rest = world_args(argv)
    if len(rest) != 1:
        raise SystemExit('usage: MS_room_run.py <plan.json>')
    import run_unified_za_qa as qa
    from DU_interiors import ce
    plan = ce.read_json(Path(rest[0]))
    if not plan['label'].startswith(PY_LABEL_PREFIX) or plan['supplied_save_seed'] != 'lumiose-open-01':
        raise ValueError('Unexpected MS room control')
    qa.LAYERS['ms_room'] = 'MS_room_run'
    return qa.main(Path(rest[0]))


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
