"""Stage the five Violet Champion Assessment battles on the League approach."""
import argparse
import json
import math
import os
from pathlib import Path

from DD_progress_flags import BADGES, CHAMPION
from SL_encounters import PRIVATE, animated_assets, digest, long

AREA = 'p1_wrlv'
STAGE = 'league-01'
CAST = (
    ('Rika', 'e4_jimen_01', 'tr0170_ground-tr0170_00', 'ol', 5),
    ('Poppy', 'e4_hagane_01', 'tr0180_steel-tr0180_00', 'sch_infant_f', 5),
    ('Larry', 'e4_hikou_01', 'tr0200_normal-tr0200_00', 'businessman', 5),
    ('Hassel', 'e4_dragon_01', 'tr0160_dragon-tr0160_00', 'dragontamer', 5),
    ('Geeta', 'chairperson_01', 'tr0190_league-tr0190_00', 'ol', 6),
)


def pack_stage(output):
    """Use the selected copy with the same W24 graph conversion as SZ."""
    import W24_extract as extract
    from sv_source import fixture_or_selected, game_paths

    source = fixture_or_selected()
    if source.edition != 'violet':
        raise ValueError('UU League placement is qualified only against Violet')
    if source.game:
        from W9_archive import Game

        za, _ = game_paths()

        def read_za(paths):
            if not paths:
                return {}
            with Game('za', image=za.romfs) as game:
                owners = game.owners(paths)
                return {p: game.read(p, owners[p][0]) if owners[p] else None for p in paths}

        cache = output.parent / (output.name + '-sources')
        extract.SV_ROOT, extract.ZA_ROOT = cache / 'sv', cache / 'za'
        extract.READERS = {'sv': (extract.sv_read, extract.SV_ROOT), 'za': (read_za, extract.ZA_ROOT)}
    os.environ.update(W24_C3_OUT=output.name, W24_C3_REV='04', W24_C3_EXTRA='1', W24_OS_SVFILL='1')
    import W24_convert3 as converter

    if output.resolve() != converter.ROOT.resolve():
        raise ValueError('Expected an isolated private W24 cache')
    keys = converter.keys()
    wanted = tuple(row[2] for row in CAST)
    for key in dict.fromkeys(k for actor in wanted for k in (keys[actor]['base'], actor) if k):
        if (output / key / 'pack-manifest.json').is_file():
            result = converter.check(key)
            if result['mismatched'] or result['extra']:
                raise ValueError(f'UU W24 pack differs from the selected source: {key}')
        else:
            converter.stage(key)


def approach():
    from BZ_transitions import FIELD, inspect_scene
    from sv_source import read_layered
    from W4_scene_write import parse

    source = FIELD + 'resident_event_/resident_map_change_0.trsog'
    _, body, _ = read_layered([source], limit=2 << 20)[source]
    if body is None:
        raise ValueError('The selected copy has no League approach markers')
    _, _, _, candidates = inspect_scene(source, parse(body))
    anchors = {r['name']: r['xyz'] for r in candidates}
    x, y, z = anchors['mp_poke_league']
    rx, _, rz = anchors['mp_poke_league_rooftop']
    yaw = math.atan2(x - rx, z - rz)
    # Reuse DK's ground-level offsets for the first five fights.
    return [([x + 4 * math.sin(yaw) + side * math.cos(yaw), y,
              z + 4 * math.cos(yaw) - side * math.sin(yaw)], yaw)
            for side in (-10, -6, -2, 2, 6)]


def entries(items, moves):
    import DK_league as dk
    import W6T_trainers as w

    if w.PROFILE != 'stock':
        raise ValueError('UU requires the original Violet parties')
    sv, za = w.read_sv(), w.read_za()
    if sv['edition'] != 'violet':
        raise ValueError('UU League placement is qualified only against Violet')
    forms = dk.planned(sv['identity'])
    admit, stock, _ = w.dlc_models()
    ctx = w.load_ctx(sv, za)
    ctx.update(w12_admit=forms.apply(admit), za_catalog_forms=stock, forms_only=True, w12_03b_models=forms.models)
    item_map, active, dependencies = dk.cv.inputs(items, moves)
    dev_names = {value: name for name, value in za['enums']['DevID'].items()}
    actors = []
    for index, (cast, site) in enumerate(zip(CAST, approach(), strict=True)):
        name, role, pack, substitute, party_size = cast
        xyz, yaw = site
        source = sv['trdata'][role]
        cls = w.za_class(substitute, None)
        actor = dk.variant(source, role, cls, ctx, za, sv, active, item_map, {})
        slug = name.lower()
        ids = {'trid': f'paldea_uu_{slug}', 'npc': f'npc_pld_uu_{slug}',
               'btl': f'btl_pld_uu_{slug}', 'flag': f'CROSSOVER_UU_{name.upper()}_WON'}
        actor['za_row']['trid'] = ids['trid']
        for slot in range(1, 7):
            member = actor['za_row'][f'poke{slot}']
            member['devId'] = dev_names.get(member['devId'], member['devId'])
        if len(actor['team']) != party_size or actor['za_row']['aiDouble']:
            raise ValueError(f'UU lost a source party slot or failed to select singles: {name}')
        actor.update(ids=ids, name=name, pack=pack, area=AREA, za_xyz=xyz, za_rot=[0.0, yaw, 0.0],
                     tile=w.tile_of(xyz[0], xyz[2]), spawner=f'spawner_pld_uul_{index:08d}',
                     court=f'bae_pld_uu_{index:04d}', name_label=source['trNameLabel'],
                     requires=[*BADGES, *(e['ids']['flag'] for e in actors)],
                     progress=CHAMPION if role == 'chairperson_01' else None, **{'class': cls})
        actors.append(actor)
    return sv['identity'], forms.receipt, dependencies, actors


def stage(root, packs, items, moves, *, check=False):
    import W6T_trainers as w

    if root.resolve().drive.upper() != 'D:' or root.name != STAGE:
        raise ValueError('Expected a fresh private D: League stage')
    identity, forms, dependencies, actors = entries(items, moves)
    assets = animated_assets(actors, packs)
    scenes, _ = w.scene_files(actors, AREA, namespace='uu')
    files = {**assets, **scenes}
    group = f'{AREA}_uu_npc'
    record = dict(stage=STAGE, sv_identity=identity, forms=forms, dependencies=dependencies,
                  area=AREA, link=f'../{AREA}/sub_scene/{group}_/{group}.trscn', entries=actors,
                  files={name: {'sha256': digest(body if isinstance(body, bytes) else body.read_bytes())}
                         for name, body in sorted(files.items())})
    record = json.loads(json.dumps(record))
    if check or root.exists():
        if json.loads((root / 'manifest.json').read_bytes()) != record:
            raise ValueError(f'UU League stage differs: {root}')
        for name, row in record['files'].items():
            if digest(long(root / 'romfs' / name).read_bytes()) != row['sha256']:
                raise ValueError(f'UU sealed member differs: {name}')
    else:
        pending = root.with_name(STAGE + '.pending')
        pending.mkdir(parents=True)
        for name, body in files.items():
            target = long(pending / 'romfs' / name)
            target.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(body, bytes):
                target.write_bytes(body)
            else:
                os.link(body, target)
        (pending / 'manifest.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
        pending.rename(root)
    print(f'{STAGE}: {len(actors)} battles, {sum(len(e["team"]) for e in actors)} party slots, {len(files)} resources')


def mount(packaged, roots, *, registry=None, qa_area=None):
    from SL_encounters import mount as mount_encounters

    stage_root, = roots
    if stage_root.name != STAGE:
        raise ValueError('Expected the selected UU League ingredient')
    mount_encounters(packaged, roots, registry=registry, qa_area=qa_area, namespace='uu')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('packs', 'stage', 'check'))
    parser.add_argument('--packs', required=True, type=Path)
    parser.add_argument('--output', type=Path, default=PRIVATE / 'chatgpt/UU/stock' / STAGE)
    parser.add_argument('--items', type=Path)
    parser.add_argument('--moves', type=Path)
    args = parser.parse_args()
    if args.action == 'packs':
        pack_stage(args.packs)
    else:
        if not args.items or not args.moves:
            parser.error('stage and check require --items and --moves')
        stage(args.output, args.packs, args.items, args.moves, check=args.action == 'check')


if __name__ == '__main__':
    main()
