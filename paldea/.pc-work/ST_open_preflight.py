"""Check opening-layer inputs without mounting or hashing the full world."""
import json


def check_vc(stage):
    from VC_league import AREA, CHAMBER, INTERVIEW, ROUTES, STAGE
    from VC2_league import CONTACTS, STAGE as RETAIL

    doc = check_uf(stage)
    if (doc['revision'] not in (STAGE, RETAIL) or doc['revision'] != stage.name
            or set(doc['rooms']) != {INTERVIEW, CHAMBER}
            or set(doc['routes']) != ROUTES.keys()
            or set(doc['door_gates']) != {pair[1] for pair in ROUTES.values()}
            or set(doc['encounters']) != {AREA, INTERVIEW, CHAMBER}):
        raise ValueError(f'VC mount preflight: League route bindings changed in {stage}')
    for area, entry in doc['encounters'].items():
        if entry['area'] != area or not entry['members'] or set(entry['members']) - doc['files'].keys():
            raise ValueError(f'VC mount preflight: missing encounter resources for {area}')
    if doc['revision'] == RETAIL:
        from VC_league import ce
        from W4_scene_write import parse
        from W17_dex import ZA_LANGS

        contacts = [(row['name'], row['area']) for row in doc['sites'].get('league_contacts', ())]
        if contacts != [(name, area) for _, name, area in CONTACTS]:
            raise ValueError('VC2 mount preflight: retail League position contacts changed')
        texts = {f'ik_message/dat/{lang}/script/vc_league.{ext}'
                 for lang in ZA_LANGS for ext in ('dat', 'tbl')}
        if texts - doc['files'].keys():
            raise ValueError('VC2 mount preflight: missing localized League bank')
        for area in (AREA, INTERVIEW, CHAMBER):
            if any(parse((stage / 'romfs' / path).read_bytes())['objects']
                   for path in ce.aliases(ce.leaf_path(area))):
                raise ValueError('VC2 scripted routes must not stage donor doors')
    return doc


def check_uf(stage):
    from CE_transitions import aliases, leaf_path, root_path
    from OY_door import WORLD, long

    receipt = stage / 'manifest.json'
    _require_file(receipt, long)
    doc = json.loads(receipt.read_bytes())
    if doc.get('kind') != 'uf_door_stage' or not doc.get('rooms'):
        raise ValueError(f'UF mount preflight: invalid doorway stage {stage}')
    required = set(aliases(leaf_path(WORLD)))
    for area in doc['rooms']:
        required.update(aliases(root_path(area)))
        required.update(aliases(leaf_path(area)))
    if doc.get('revision') in ('oy-doors-03', 'oy-doors-04'):
        import UM_gate as gate
        from W21_tables import NPC_TABLES

        tables = set(doc.get('npc_tables', ()))
        if not tables or not tables <= NPC_TABLES.keys():
            raise ValueError(f'UM mount preflight: invalid NPC tables in {stage}')
        required.update(tables)
        if {route[1]['area'] for route in doc['routes'].values()} != doc['rooms'].keys():
            raise ValueError(f'UM mount preflight: door routes and room registry disagree in {stage}')
        expected = dict(room=gate.ROOM, area=gate.AREA, point=gate.KEYS[1],
                        event=gate.STOPPER[1], marker=gate.STOPPER[0], flags=gate.RECEIPT_FLAGS)
        if doc.get('artazon_stopper') != expected or doc['routes'][gate.ROOM][1]['area'] != gate.AREA:
            raise ValueError(f'UM mount preflight: Artazon stopper binding changed in {stage}')
    if doc.get('revision') == 'oy-doors-04':
        import UV_doors as uv

        if doc.get('lighthouse_stopper') != uv.stopper() or doc['routes'][uv.ROOM][1]['area'] != uv.AREA:
            raise ValueError(f'UV mount preflight: lighthouse stopper binding changed in {stage}')
    if missing := required - doc['files'].keys():
        raise ValueError(f'UF mount preflight: unstaged doorway members {sorted(missing)}')
    for member in doc['files']:
        _require_file(stage / 'romfs' / member, long)
    return doc


def check_uv_area(stage, crater):
    from CE_transitions import aliases, leaf_path, root_path
    from OY_door import long
    from UV_area_doors import DLC_STOPPER_FLAG, FIELD, PROGRESSION, SWITCH_FLAG, WORLD

    doc = json.loads((stage / 'manifest.json').read_bytes())
    if doc.get('kind') != 'uv_area_doors' or set(doc.get('lab_variants', ())) != {'locked', 'unlocked'}:
        raise ValueError('UV mount preflight: wrong Area Zero doorway stage')
    required = set(aliases(leaf_path(WORLD))) | set(aliases(leaf_path(FIELD)))
    for area in doc['rooms']:
        required.update(aliases(root_path(area)))
        required.update(aliases(leaf_path(area)))
    required.update(f'uv-variants/{state}.trscn' for state in doc['lab_variants'])
    if missing := required - doc['files'].keys():
        raise ValueError(f'UV mount preflight: unstaged doorway members {sorted(missing)}')
    for member in doc['files']:
        _require_file(stage / 'romfs' / member, long)
    progression = json.loads((stage.with_name(PROGRESSION.name) / 'zero-lab.json').read_bytes())
    if (progression.get('switch_flag') != SWITCH_FLAG
            or progression.get('unlocked_stopper_flag') != DLC_STOPPER_FLAG
            or any(progression['states'][state]['sha256'] != doc['files'][f'uv-variants/{state}.trscn']['sha256']
                   for state in doc['lab_variants'])):
        raise ValueError('UV mount preflight: Zero Lab progression and doorway leaves disagree')
    exterior = json.loads((crater / 'overlay-manifest.json').read_bytes())
    if (exterior.get('area_id') != FIELD or exterior.get('failed_parts')
            or exterior.get('start_position') != doc['routes']['area-zero-descent'][1]['arrival_xyz']
            or not set(aliases(root_path(FIELD))) <= {row['logical_path'] for row in exterior['files']}):
        raise ValueError('UV mount preflight: crater root and descent disagree')
    return doc, exterior


def _require_file(path, long_path):
    if not long_path(path).is_file():
        raise ValueError(f'Opening mount preflight: missing {path}')


def _stage_members(stage, long_path, variant=''):
    path = stage / 'manifest.json'
    _require_file(path, long_path)
    doc = json.loads(path.read_bytes())
    for key in doc['files']:
        mod, member = key.split('/', 1)
        _require_file(stage / 'mods' / mod / 'romfs' / member, long_path)
    if variant:
        prefix = variant + '/'
        members = [key for key in doc['variants'] if key.startswith(prefix)]
        if not members:
            raise ValueError(f'Opening mount preflight: {stage.name} has no variant {variant}')
        for key in members:
            name, mod, member = key.split('/', 2)
            _require_file(stage / 'variants' / name / 'mods' / mod / 'romfs' / member, long_path)
    return doc


def check_oy(oy):
    doc = _stage_members(oy.STAGE, oy.long)
    added = {f'{mod}/{member}' for mod, member in oy.added_members()}
    if missing := added - doc['files'].keys():
        raise ValueError(f'OY mount preflight: {oy.STAGE.name} does not supply {sorted(missing)}')

    overlay_manifest = oy.OVERLAY / 'overlay-manifest.json'
    _require_file(overlay_manifest, oy.long)
    raw = overlay_manifest.read_bytes()
    if oy.sha(raw) != doc['report']['base']['overlay_manifest_sha256']:
        raise ValueError('OY mount preflight: p1_wrlv overlay changed since OY was staged')
    overlay = json.loads(raw)

    _, ek5 = oy.ek5()
    house_layers = [(ek5.OVERLAY / 'overlay-manifest.json', ek5.ROMFS)]
    house_layers.extend((stage / 'manifest.json', stage / 'romfs') for stage in (oy.NR.STAGE, oy.OK.STAGE))
    house_sources = {}
    for manifest, romfs in house_layers:
        _require_file(manifest, oy.long)
        house_sources.update((member, romfs / member) for member in json.loads(manifest.read_bytes())['files'])

    world_members = {row['relative_file'] for row in overlay['files']}
    world_members.add(overlay['registry_file'])
    for key in doc['files']:
        mod, member = key.split('/', 1)
        relative = f'mods/{mod}/romfs/{member}'
        if key in added:
            if relative in world_members:
                raise ValueError(f'OY mount preflight: outdoor door already supplied by the overlay: {key}')
            continue
        source = house_sources.get(member) if mod == ek5.MOD else None
        if source is None and relative in world_members:
            source = oy.OVERLAY / relative
        if source is None:
            raise ValueError(f'OY mount preflight: no source for required replacement {key}')
        _require_file(source, oy.long)


def check_qf(qf):
    check_oy(qf.OY)
    _stage_members(qf.PK.STAGE, qf.long, qf.PK.VARIANT)
    _stage_members(qf.STAGE, qf.long, qf.VARIANT)
