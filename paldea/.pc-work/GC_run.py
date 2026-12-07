"""GC layer, runner and spec for the Area Zero arc (private/gc1, GC_stage.py).

  GC_run.py --specs                   (re)write GC_gc-a01{,-spec}.json and D:/Games/Paldea/temp/gc-ready.txt
  GC_run.py <control.json> --dry-check static: stage SHAs, prerequisites, mod clashes, BC5 selector, path lengths
  GC_run.py <control.json>             run (lead slot only: hidden, muted, private save copy)

Layer: CE doors-02 + W4Z p1_az0b + EA doors-04 (nine rooms), travel back to the Zero Gate exterior in p1_wrld,
W12 + W16, the gc mod, the gc NPC/court containers linked into the private room roots, BC5 on p1_wrld and p1_az0b.
value['trainers']: 'stand-in', or 'sv' (professor party; refused unless the W12P revision packs all six).
value['qa_warp']: use the variant whose Zero Gate talk warps to the station 1 approach."""
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import GC_stage as G  # noqa: E402
import FT_light  # noqa: E402

PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
LABEL = 'gc-a01'
READY = Path('D:/Games/Paldea/temp/gc-ready.txt')
BC_AREAS = ('p1_wrld', G.FIELD)


def prerequisites():
    """(name, present, spec that creates it)."""
    import CE_transitions as ce
    import EA_area_zero_rooms as ea
    import W4_area_mount
    w4z = W4_area_mount.STAGING / G.FIELD / 'overlay' / 'overlay-manifest.json'
    return [('CE doors-02', (ce.BASE / 'manifest.json').is_file(), '(sealed)'),
            ('W4Z p1_az0b stage', w4z.is_file(), 'W4Z_w4z-az-st01-spec.json'),
            ('EA doors-04', (ea.BASE / 'manifest.json').is_file(), 'EA_ea-rooms-st01-spec.json')]


def packed(manifest, revision=None):
    import W6L_party_legal as legal
    try:
        return {tuple(x) for x in manifest['trainers']['packed_needs']} <= legal.w12p_packed(revision)
    except (OSError, KeyError):
        return False


def sources(value, manifest):
    """{romfs member: source path} for the chosen variants."""
    out = {rel: G.ROMFS / rel for rel in manifest['files']}
    chosen = (['qa'] if value['qa_warp'] else []) + (['sv'] if value['trainers'] == 'sv' else [])
    if len(chosen) > 1:
        raise ValueError('The QA warp and the SV party variants replace the same member; use one')
    for name in manifest['variants']:
        _, kind, rel = name.split('/', 2)
        if kind in chosen:
            out[rel] = G.OVERLAY / name
    return out


def check_value(value):
    if value.get('label') != LABEL or value.get('trainers') not in ('stand-in', 'sv') \
            or type(value.get('qa_warp')) is not bool:
        raise ValueError(f'Unexpected GC control {value!r}')


def bc5(body):
    import BC5_sky as profile
    for area in BC_AREAS:
        if FT_light.enabled(area):
            body = profile.registry_with_light(body, area)
    return body


def dry_check(value):
    import CE_transitions as ce
    import EK5_run
    check_value(value)
    manifest = G.verify()
    needs = prerequisites()
    da, generated = ce.checked_stage(ce.BASE)
    members = EK5_run.base_members()
    # CE.mount writes only its 'mods/' members (its 'w7/' flag table is an install input, not mounted).
    members |= {p.split('/romfs/', 1)[1] for p in generated if p.startswith('mods/')}
    if clash := sorted(set(manifest['files']) & members):
        raise ValueError(f'members replaced by two mods: {clash[:3]}')
    registry = da['registry_file']
    selected = bc5(generated[registry]) != generated[registry]
    root = ce.PRIVATE / 'unified-za-qa' / LABEL / 'data' / 'mods' / G.MOD / 'romfs'
    longest = max(len(str(root / rel)) for rel in manifest['files'])
    if longest >= 260:
        raise ValueError(f'mounted path too long: {longest}')
    out = {'stage': 'gc1', 'edition': manifest['edition'], 'files': len(manifest['files']), 'clash': 0,
           'bc5_selector': selected, 'longest_gc_path': longest,
           'missing': [f'{n} <- {s}' for n, ok, s in needs if not ok]}
    if value['trainers'] == 'sv':
        out['w12p_party'] = 'packed' if packed(manifest, value.get('w12p')) else 'HELD: party not packed'
    return out


def mount(value, data):
    check_value(value)
    data = Path(data).resolve(strict=True)
    if data.parent.name != LABEL:
        raise ValueError('GC mounts only into its own QA directory')
    manifest = G.verify()
    if missing := [f'{n} ({s})' for n, ok, s in prerequisites() if not ok]:
        raise ValueError(f'GC prerequisites not staged: {missing}')
    if value['trainers'] == 'sv' and not packed(manifest, value.get('w12p')):
        raise ValueError('The W12P revision does not pack the professor party')

    import CE_transitions as ce
    import EA_area_zero_rooms as ea
    import W16_mount
    import za_w12_for_w17
    from za_w4_area_layer import route

    # EA's mount is bound to its own label and ends at the station 1 approach; reuse it, then send travel back.
    ea.LABEL = LABEL
    report = ea.du.checked_files(ea.BASE)
    ea.mount({'stage': ea.BASE.name, 'area': ea.FIELD,
              'travel_position': report['exterior_support']['replay']}, data)
    da = ea.inherited()[0]
    for logical, body in route(ce.WORLD, da['zero_gate_start']).items():
        ea.replace_private(data / ce.MOD / logical, body)
    za_w12_for_w17.mount(data)
    W16_mount.mount(data)

    dst = data / 'mods' / G.MOD
    if dst.exists():
        raise ValueError('gc mod already mounted')
    others = list((data / 'mods').iterdir())
    for rel, source in sources(value, manifest).items():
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
            ea.replace_private(target, body)                   # never write through a hard link

    registry = data / report['registry']
    body = registry.read_bytes()
    lit = bc5(body)
    if lit != body:
        import BC5_sky as profile
        romfs = next(p for p in registry.parents if p.name == 'romfs')
        target = romfs / profile.LIGHT_PATH
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(profile.inputs())
        ea.replace_private(registry, lit)
    return {'mode': 'gc', 'trainers': value['trainers'], 'qa_warp': value['qa_warp'], 'files': len(manifest['files']),
            'linked_areas': sorted(manifest['root_links']), 'bc5': lit != body}


# ------------------------------------------------------------------------------------------------- plan
STOP = 15800
CAPTURES = [4220, 9000, 9600, 10250, 10700, 11700, 12290, 12440, 12540, 13050, 13390, 14000, 14480, 14660, 14800,
            15000, 15250, 15750]
INPUT = ','.join([
    '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10',
    '9200:STICK_DOWN:65,9250:A:12,9280:A:12',                      # DA: p1_wrld door -> p1_cezg
    '10300:STICK_UP:295,10555:A:10,10580:A:10,10610:A:10,10650:A:10',  # DA: cezg door -> p1_az0b landing
    '12300:STICK_UP:6,12350:A:8,12470:A:8,12560:A:8,12650:A:8',    # Zero Gate talk, two lines, QA warp
    '13400:STICK_DOWN:16,13410:A:10,13435:A:10',                   # EA: station 1 door
    '14500:STICK_UP:6,14550:A:8,14700:A:8',                        # lock button menu, "Press it"
    '14850:A:8,14950:A:8,15150:A:8,15400:B:8,15500:B:8',           # lines, talk again, close
])
PURPOSE = (
    'GC Area Zero arc, first leg (gc1 stage). NEEDS W4Z_w4z-az-st01 then EA_ea-rooms-st01 first. Boot at the Zero Gate '
    'exterior (p1_wrld) -> f9200 door into the p1_cezg stub -> f10300 walk to its door -> p1_az0b landing -> f12300 '
    'Zero Gate talk (two SV lines, sets PLD_GC_ENTRY, QA warp to the station 1 approach) -> f13400 station 1 door '
    'into p1_ei11 -> f14500 lock terminal: SV prompt and two options -> "Press it" sets seal 1 -> "Three of four '
    'locks are still active." -> talk again: same line, no menu. BC5 lighting on p1_wrld/p1_az0b. Readout: f11700 '
    'Area Zero ground; f12440 first line; f13050 station 1 approach; f14000/14480 station room; f14660 menu; f14800 '
    'result line; f15250 repeat line without menu. Stop at the first beat that fails; later frames mean nothing. '
    'The DA walk and the post-warp camera have not been run natively.')


def control():
    if len(CAPTURES) > 18 or CAPTURES != sorted(set(CAPTURES)) or max(CAPTURES) >= STOP - 1:
        raise ValueError('capture plan')
    return {'label': LABEL, 'stop_frame': STOP, 'capture_frames': CAPTURES, 'input': INPUT, 'trace_reads': True,
            'supplied_save_seed': 'lumiose-open-01',
            'gc_ingredient': {'label': LABEL, 'trainers': 'stand-in', 'qa_warp': True}}


def specs():
    path, spec = HERE / f'GC_{LABEL}.json', HERE / f'GC_{LABEL}-spec.json'
    path.write_text(json.dumps(control(), indent=2) + '\n')
    spec.write_text(json.dumps({
        'label': f'paldea-unified-za-{LABEL}', 'purpose': PURPOSE, 'cwd': HERE.as_posix(), 'timeout_seconds': 3600,
        'command': [PY, '-B', (HERE / 'GC_run.py').as_posix(), path.as_posix()],
        'env': {'PYTHONIOENCODING': 'utf-8'}}, indent=2) + '\n')
    lines = ['GC Area Zero arc, lead slot (hidden, muted, private save copy, ordinary lock). Run in this order:']
    for i, (name, ok, source) in enumerate(prerequisites()[1:], 1):
        lines.append(f'{i}. {(HERE / source).as_posix()}  [{name}: {"staged" if ok else "NOT STAGED"}]')
    lines.append(f'3. {spec.as_posix()}  [gc1 stage written; run only after 1 and 2]')
    READY.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return [spec.name, path.name, str(READY)]


if __name__ == '__main__':
    if sys.argv[1:] == ['--specs']:
        print('\n'.join(specs()))
        raise SystemExit(0)
    path = Path(sys.argv[1])
    plan = json.loads(path.read_bytes())
    if sys.argv[2:] == ['--dry-check']:
        print(json.dumps(dry_check(plan['gc_ingredient'])))
        raise SystemExit(0)
    import run_unified_za_qa as qa
    qa.LAYERS['gc_ingredient'] = 'GC_run'
    raise SystemExit(qa.main(path))
