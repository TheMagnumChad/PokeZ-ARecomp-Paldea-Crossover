"""Lead replay entry point and read-only outcome checks for the private DK stage."""
import argparse
import json
import os
import struct
from pathlib import Path

import DK_league as dk
from DK_league import B, cl, cv, trigger, w


def verify(profile, expected, release=dk):
    stage = release.STAGES / profile
    raw = (stage / 'manifest.json').read_bytes()
    m = json.loads(raw)
    if w.sha(raw) != expected or m['stage'] != release.RELEASE or m['profile'] != profile:
        raise ValueError('League stage identity changed')
    for k, digest in m['files'].items():
        cl.checked(stage / 'romfs' / k, digest)
    return stage, m


def release_for(value):
    if 'league_stage' not in value:
        return dk
    import DW_league as dw
    if value['league_stage'] != dw.RELEASE:
        raise ValueError('Unknown League stage')
    return dw


def add_dependencies(data, m):
    _, moves, digest = cl.overlay(cv.MOVES)
    item_manifest = (cl.W19 / 'manifest.json').read_bytes()
    if digest != m['dependencies']['moves03'] or w.sha(item_manifest) != m['dependencies']['w19']:
        raise ValueError('W20 or W19 release differs from the converted teams')
    items = json.loads(item_manifest)
    # TrainerData specifies the four moves; keep W12's expanded species/learnset table.
    sources = [(k, cv.MOVES / v['relative_file'], v) for k, v in moves.items() if k != 'avalon/data/personal_array.bin']
    sources.extend((k.split('/romfs/', 1)[1], cl.W19 / k, v)
                   for k, v in items['files'].items() if '/romfs/' in k)
    mods = data / 'mods'
    existing = list(mods.iterdir())
    dst = mods / 'dk-league-dependencies'
    dst.mkdir()
    (dst / 'mod.json').write_bytes(cl.json_bytes(dict(name=dst.name, version='1', author='DK')))
    for key, src, entry in sources:
        digest = w.sha(cl.checked(src, entry))
        owners = [mod / 'romfs' / key for mod in [*existing, dst] if (mod / 'romfs' / key).is_file()]
        if owners:
            if any(w.sha(f.read_bytes()) != digest for f in owners):
                raise ValueError(f'Conflicting native dependency: {key}')
            continue
        target = dst / 'romfs' / key
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(src, target)


def mount(value, data):
    data = Path(data).resolve(strict=True)
    profile = value['league_profile']
    if (profile != w.PROFILE or data != w.PRIVATE / 'unified-za-qa' / value['qa_label'] / 'data'
            or value['link_readonly_w4_assets'] is not True):
        raise ValueError('Expected a private DK QA copy with linked world assets')
    release = release_for(value)
    stage, m = verify(profile, value['league_sha256'], release)
    if w.sha((w.OVERLAY/'overlay-manifest.json').read_bytes()) != m['base_sha256'] or value['w6t'] != m['base_stage']:
        raise ValueError('League and mounted W6T baseline differ')
    base = w.mount(value, data)
    # The tf4 Katy path exceeds MAX_PATH for the transform table and several spawner scenes.
    romfs = Path('\\\\?\\' + str(data / 'mods' / m['base_mod'] / 'romfs'))
    option, starter = value.get('option', 1), value.get('nemona_team', 'kusa')
    for k, entry in m['files'].items():
        target = romfs / k
        if entry['before']:
            if target.stat().st_nlink != 1 or w.sha(target.read_bytes()) != entry['before']:
                raise ValueError(f'Expected a private copy of the W6T base: {k}')
        elif target.exists():
            raise ValueError(f'Unexpected existing League file: {k}')
        raw = cl.checked(stage / 'romfs' / k, entry)
        if k == B.MAP_TRIGGER and release is not dk:
            gate = value.get('gym_test_gate', 'production')
            if option == 1 and starter == 'kusa' and gate == 'production':
                raw = (stage / 'production-trigger.bin').read_bytes()
                if w.sha(raw) != m['production_trigger']:
                    raise ValueError('DW production trigger changed')
            else:
                rows = release.talks(m['actors'], profile, gate, option, starter)
                raw = B.build_map_talk(rows, base=target.read_bytes())
        elif k in (B.MAP_TRIGGER, B.L['talk']) and (option != 1 or starter != 'kusa'):
            old = target.read_bytes()
            talks = []
            for i, actor in enumerate(m['actors']):
                key = dk.selected_id(actor['role'], profile, option, starter)
                talks.append(dk.admission(i, actor['role'], actor['variants'][key]['ids']['btl']))
            raw = (B.build_map_talk(talks, base=old) if k == B.MAP_TRIGGER else
                   trigger.append(old, talks, before=trigger.wildcard_talk_index(old)))
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('wb' if entry['before'] else 'xb') as out:
            out.write(raw)
    if release is not dk:
        release.mount_world(stage, m, data)
        import DW_platforms
        DW_platforms.mount(data, m, value['platform_sha256'])
    add_dependencies(data, m)
    return dict(mode='dk-league', w6t=base, profile=profile, option=option, nemona_team=starter)


def outcome(raw, contract, actor):
    import za_native_hotel_save_location_token as records
    from AS_run_w18_mega import BAG_KEY, BAG_WIDTH, MONEY_KEY

    def payload(key, width):
        layout = (*contract[:2], key)
        _, headers = records.headers(raw, layout, include_party=True, minimum_party_width=width)
        h = headers[key]
        if h.width != width:
            raise ValueError(f'Native save block width changed: {key:x}')
        return records.small_payload(raw, key, h, contract[0])
    def flag(key, name):
        return any(h == w.fnv1a64(name) and on == 1
                   for h,on in struct.iter_unpack('<QB7x', payload(key, 0x8000)))
    item = actor['reward']['za']
    return dict(win=flag(0x58505c5e, dk.role_ids(actor['role'])['flag']),
                badge=flag(0xed6f46e7, 'FSYS_YMAP_SCENARIO_GYM_CLEAR_MUSHI'),
                tm=struct.unpack_from('<I', payload(BAG_KEY, BAG_WIDTH), item*16+4)[0],
                money=struct.unpack('<I', payload(MONEY_KEY, 4))[0])


def run(path):
    from hashlib import sha256
    import run_unified_za_qa as qa
    from AS_run_w18_mega import QA, SAVE_MAIN, read_source
    from BO_check import SAVE_AUTH, contract, staged_main_path

    plan = json.loads(Path(path).read_bytes())
    # W6F: a W24 -sv control wraps this ingredient ({'base_key', 'base_layer', 'base', 'sv'}); the outcome check
    # is the same, so the -sv spec runs through this runner too.
    sv = plan.get('w24_sv_ingredient')
    value = sv['base'] if sv else plan['w6t_ingredient']
    if sv and (sv['base_key'], sv['base_layer']) != ('w6t_ingredient', 'DK_run'):
        raise ValueError('Expected a W24 -sv wrapper of the DK layer')
    if value['qa_label'] != plan['label'] or plan['supplied_save_seed'] != 'lumiose-open-01':
        raise ValueError('Expected the DK private seed and matching stage label')
    _, m = verify(value['league_profile'], value['league_sha256'], release_for(value))
    actor = m['actors'][0]
    original = read_source()
    layout = contract()
    with staged_main_path().open('rb') as exe:
        ro_start = struct.unpack_from('<I', exe.read(256), 0x24)[0]
    with (w.PRIVATE/'w9/za/main.rodata.bin').open('rb') as ro:
        ro.seek(SAVE_AUTH - ro_start)
        salt = ro.read(128)
    def authentic(raw):
        return len(salt) == 128 and sha256(salt[:64]+raw[:-32]+salt[64:]).digest() == raw[-32:]
    if not authentic(original):
        raise ValueError('Private reference save authentication failed')
    before = outcome(original, layout, actor)
    if before['win'] or before['badge'] or before['tm']:
        raise ValueError('Expected a fresh Katy encounter and empty TM slot')
    qa.LAYERS['w6t_ingredient'] = 'DK_run'
    if sv:
        qa.LAYERS['w24_sv_ingredient'] = 'W24_sv_layer'
    result = qa.main(path)
    if result:
        return result
    root = QA / plan['label']
    saved = (root / SAVE_MAIN).read_bytes()
    if not authentic(saved):
        raise ValueError('Post-battle private save authentication failed')
    after = outcome(saved, layout, actor)
    evidence = dict(actor=actor['role'], before=before, after=after, save_sha256=w.sha(saved))
    (root / 'DK-outcome.json').write_bytes(cl.json_bytes(evidence))
    return int(not (after['win'] and after['badge'] and after['tm']==1 and after['money'] > before['money']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--stock', action='store_true')
    parser.add_argument('--compass', action='store_true')
    parser.add_argument('--doubles', choices=('skip','singles'))
    parser.add_argument('--w12', choices=('03b',))
    parser.add_argument('--tf7', action='store_true')
    parser.add_argument('--tf20', action='store_true')
    parser.add_argument('--tf21', action='store_true')
    parser.add_argument('--tf22', action='store_true')
    parser.add_argument('--run', type=Path, required=True)
    raise SystemExit(run(parser.parse_args().run))
