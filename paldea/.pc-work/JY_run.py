"""JY layer, runner and first-beat specs for the staged SV arcs on -tf21 and release areas (JY_stage.py stages).

  JY_run.py --specs                    (re)write JY_<label>{,-spec}.json and D:/Games/Paldea/temp/jy-ready.txt
  JY_run.py <control.json> --dry-check static: stage SHAs, prerequisite stages, mod clashes, mounted path lengths
  JY_run.py <control.json>             run (lead slot only: hidden, muted, private save copy)

value['arc']: ek (level min | props), gc, gd, gf, gg. No arc uses p1_wrld: the first beats start in p1_ekhm, p1_az0b,
p1_dlc1, p1_dlc2 and p1_acad. The release world p1_wrlv enters only through the later-beat door layer ce-wrlv-az."""
import json
import os
import shutil
import sys
from pathlib import Path

os.environ.setdefault('W6_TALK', 'tf21')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import JY_stage as S  # noqa: E402

E, w, ce = S.E, S.w, S.ce
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
READY = Path('D:/Games/Paldea/temp/jy-ready.txt')
GC_LANDING = (2207.94, 9.212, -2890.41)
KEY = 'jy_ingredient'


def boot():
    from W6C_run import BOOT as b
    return b


def talk_close(t):
    from W6C_run import talk_close as f
    return f(t)


# ------------------------------------------------------------------------------------------------- stage access
def stage_of(value):
    if value['arc'] == 'ek' and value.get('tf22'):
        return 'ek6-tf22'
    if value['arc'] in ('gd', 'gf') and value.get('tf22'):
        return value['arc'] + '1-tf22'
    return {'ek': 'ek6-tf21', 'gd': 'gd1-tf21', 'gf': 'gf1-tf21', 'gg': 'gg1-tf21'}.get(value['arc'])


def gc_stage(value):
    import GC_stage as G

    suffix = 'tf22' if value.get('tf22') else 'tf21'
    G.STAGE = w.SV_SOURCE.workspace(w.PRIVATE / f'gc1-{suffix}{G.SUFFIX}')
    G.OVERLAY = G.STAGE / 'overlay'
    G.ROMFS = G.OVERLAY / 'mods' / G.MOD / 'romfs'
    return G


def point_stage(name):
    """Point EK5_stage at a JY stage (EK5_run reads these module globals)."""
    E.STAGE = S.ROOT / (name + S.SUFFIX)
    E.OVERLAY = E.STAGE / 'overlay'
    E.ROMFS = E.OVERLAY / 'mods' / E.MOD / 'romfs'


def check_value(value):
    arcs = {'ek': ('min', 'props'), 'gc': (None,), 'gd': (None,), 'gf': (None,), 'gg': (None,)}
    if value.get('arc') not in arcs or value.get('level') not in arcs[value['arc']]:
        raise ValueError(f'Unexpected JY control {value!r}')
    pos = value.get('travel_position')
    if not (isinstance(pos, list) and len(pos) == 3 and all(isinstance(v, (int, float)) for v in pos)):
        raise ValueError('travel_position must be three numbers')


def area_of(value):
    if value['arc'] in ('gd', 'gf') and value.get('tf22'):
        return S.ARCS[stage_of(value)]['area']
    return {'gc': 'p1_az0b', 'gd': 'p1_dlc1', 'gf': 'p1_dlc2', 'gg': 'p1_acad'}.get(value['arc'])


def prerequisites(value):
    """(name, present, how to create it)."""
    import W4_area_mount
    out = []
    area = area_of(value)
    if value['arc'] == 'gc':
        G = gc_stage(value)
        out.append((G.STAGE.name + ' stage', (G.OVERLAY / 'overlay-manifest.json').is_file(),
                    'GC_stage.py --stage --' + G.STAGE.name.rsplit('-', 1)[-1]))
    if value['arc'] in ('gc', 'gd', 'gf'):
        how = 'W4Z_w4z-az-st01-spec.json (lead slot)' if area == 'p1_az0b' else '(sealed W4D stage)'
        out.append((f'W4 {area} stage', (W4_area_mount.STAGING / area / 'overlay/overlay-manifest.json').is_file(), how))
    if value['arc'] == 'gg':
        out.append(('CE doors-02', (ce.BASE / 'manifest.json').is_file(), '(sealed)'))
        out.append(('academy assets', S.ce.ACADEMY_FILES.is_dir(), 'academy-jump-gare-01 QA data'))
    return out


def jy_manifest(value):
    name = stage_of(value)
    return S.verify(name) if name else None


# ------------------------------------------------------------------------------------------------- mounting helpers
def holders(data, path):
    return [m for m in (Path(data) / 'mods').iterdir() if E.long_path(m / 'romfs' / path).exists()]


def link_root(data, area, links):
    """Append the container links to the one mounted copy of the area root (never through a hard link)."""
    from EA_area_zero_rooms import replace_private
    for path in ce.aliases(ce.root_path(area)):
        found = holders(data, path)
        if len(found) != 1:
            raise ValueError(f'{path}: expected one mounted holder, found {[m.name for m in found]}')
        target = Path(E.long_path(found[0] / 'romfs' / path))
        body = target.read_bytes()
        for link in links:
            body = E.link(body, link)
        replace_private(target, body)


def copy_mod(data, name, manifest):
    mod = manifest['mod']
    dst = Path(data) / 'mods' / mod
    if dst.exists():
        raise ValueError(f'{mod} already mounted')
    others = list((Path(data) / 'mods').iterdir())
    root = S.ROOT / (name + S.SUFFIX) / 'overlay' / 'mods' / mod / 'romfs'
    for rel in manifest['files']:
        if hit := [m.name for m in others if E.long_path(m / 'romfs' / rel).exists()]:
            raise ValueError(f'{rel} is also replaced by {hit}')
        target = Path(E.long_path(dst / 'romfs' / rel))
        os.makedirs(target.parent, exist_ok=True)
        shutil.copyfile(E.long_path(root / rel), target)
    shutil.copyfile(S.ROOT / (name + S.SUFFIX) / 'overlay' / 'mods' / mod / 'mod.json', dst / 'mod.json')


def mount_area(value, data):
    import FY_layer
    return FY_layer.mount({'area': area_of(value), 'travel_position': value['travel_position']}, data)


def mount_gg(value, data):
    """p1_acad hall only: CE doors-02's hall root, its materialized door leaf, the registry and the hall assets."""
    import W4_scene_write
    from EA_area_zero_rooms import replace_private
    from za_w4_area_layer import route
    data = Path(data)
    manifest, files = ce.checked_stage(ce.BASE)
    keep = {k: v for k, v in files.items() if (f'/{ce.ACADEMY}' in k or k == manifest['registry_file'])
            and k.startswith('mods/')}
    leaf = ce.MOD + ce.leaf_path(ce.ACADEMY)
    objects = W4_scene_write.parse(files[leaf])['objects']
    body = ce.materialize(manifest['doors'][ce.ACADEMY], objects, {ce.STORY['common_0215']}, {'academy'})
    for path in ce.aliases(ce.leaf_path(ce.ACADEMY)):
        keep[ce.MOD + path] = body
    for row in manifest['academy_assets']:
        source = ce.verified(ce.ACADEMY_FILES / row['path'], row)
        target = Path(E.long_path(data / (ce.MOD + row['target'])))
        os.makedirs(target.parent, exist_ok=True)
        target.write_bytes(source)
    for rel, body in {**keep, **{ce.MOD + p: b for p, b in route(ce.ACADEMY, value['travel_position']).items()}}.items():
        target = Path(E.long_path(data / rel))
        os.makedirs(target.parent, exist_ok=True)
        with open(target, 'wb') as stream:
            stream.write(body)
    return {'area': ce.ACADEMY, 'members': len(keep), 'assets': len(manifest['academy_assets'])}


def mount(value, data):
    check_value(value)
    arc, name = value['arc'], stage_of(value)
    if missing := [f'{n} ({how})' for n, ok, how in prerequisites(value) if not ok]:
        raise ValueError(f'JY prerequisites not staged: {missing}')
    if arc == 'ek':
        import EK5_run as B
        point_stage(name)
        out = B.mount({'w6c': 'ek5', 'trainers': 'stand-in', 'travel_position': value['travel_position']}, data)
        if value['level'] == 'props':
            src = (w.PRIVATE / 'ek5-tf21/overlay/mods/ek5/romfs')
            for member in ce.aliases(ce.root_path(E.HOUSE)):
                body = S.house_level(E.long_path(src / member).read_bytes(), 'props')
                target = Path(E.long_path(Path(data) / 'mods' / E.MOD / 'romfs' / member))
                target.unlink()
                target.write_bytes(body)
        return dict(out, jy='ek', level=value['level'])
    if arc == 'gc':
        G = gc_stage(value)
        import W16_mount
        import za_w12_for_w17
        state = mount_area(value, data)
        za_w12_for_w17.mount(data)
        W16_mount.mount(data)
        manifest = G.verify()
        copy_mod(data, G.STAGE.name, manifest, {rel: G.ROMFS / rel for rel in manifest['files']}) \
            if False else _copy_gc(data, G, manifest)
        link_root(data, G.FIELD, manifest['root_links'][G.FIELD])
        return dict(state, jy='gc', files=len(manifest['files']))
    if arc in ('gd', 'gf'):
        state = mount_area(value, data)
        manifest = jy_manifest(value)
        copy_mod(data, name, manifest)
        link_root(data, manifest['area'], manifest['root_links'][manifest['area']])
        return dict(state, jy=arc, files=len(manifest['files']))
    state = mount_gg(value, data)
    manifest = jy_manifest(value)
    copy_mod(data, name, manifest)
    link_root(data, 'p1_acad', manifest['root_links']['p1_acad'])
    return dict(state, jy='gg', files=len(manifest['files']))


def _copy_gc(data, G, manifest):
    dst = Path(data) / 'mods' / G.MOD
    if dst.exists():
        raise ValueError('gc mod already mounted')
    others = list((Path(data) / 'mods').iterdir())
    for rel in manifest['files']:
        if hit := [m.name for m in others if E.long_path(m / 'romfs' / rel).exists()]:
            raise ValueError(f'{rel} is also replaced by {hit}')
        target = Path(E.long_path(dst / 'romfs' / rel))
        os.makedirs(target.parent, exist_ok=True)
        shutil.copyfile(E.long_path(G.ROMFS / rel), target)
    shutil.copyfile(G.OVERLAY / 'mods' / G.MOD / 'mod.json', dst / 'mod.json')


def dry_check(value):
    check_value(value)
    arc, name = value['arc'], stage_of(value)
    out = {'arc': arc, 'level': value.get('level'),
           'missing': [f'{n} <- {how}' for n, ok, how in prerequisites(value) if not ok]}
    label = Path(sys.argv[1]).stem
    root = ce.PRIVATE / 'unified-za-qa' / label / 'data' / 'mods'
    if arc == 'gc':
        G = gc_stage(value)
        manifest = G.verify()
        out.update(stage=G.STAGE.name, files=len(manifest['files']),
                   longest=max(len(str(root / G.MOD / 'romfs' / r)) for r in manifest['files']))
    else:
        manifest = jy_manifest(value)
        out.update(stage=name, files=len(manifest['files']),
                   longest=max(len(str(root / manifest['mod'] / 'romfs' / r)) for r in manifest['files']))
    if arc == 'ek':
        import EK5_run as B
        point_stage(name)
        out['ek5'] = B.dry_check({'w6c': 'ek5', 'trainers': 'stand-in', 'travel_position': value['travel_position']})
    if arc == 'gg':
        m, _ = ce.checked_stage(ce.BASE)
        out['hall'] = {'door': m['doors'][ce.ACADEMY][0]['arrival_xyz'], 'assets': len(m['academy_assets'])}
        out['longest'] = max(out['longest'], max(len(str(root.parent / (ce.MOD + r['target'])))
                                                 for r in m['academy_assets']))
    if out['longest'] >= 260:
        raise ValueError(f'mounted path too long: {out["longest"]}')
    return out


# ------------------------------------------------------------------------------------------------- plan
SPECS = {
    'jy-ek-a01': dict(arc='ek', level='min', travel=(10.625, 4.30, -4.5), stop=10150,
                      caps=[4220, 8900, 9260, 9380, 9500, 9620, 9740, 9900, 10100],
                      purpose='JY EK first beat on ek6-tf21 (reduced house: shell + terrain + NPC container, no props, '
                              'animations or doors link, stock room lights; jn-ek5-sh shows the shell alone loads). Taxi '
                              'boot into p1_ekhm upstairs; f9200 Mom (three SV lines, QA warp downstairs). Readout: f8900 '
                              'bedroom renders (else the hang is in the container, the NPC tables or the registry row); '
                              'f9260-9620 Mom talk lines; f9900/10100 downstairs after the warp. Stop at the first beat '
                              'that fails. Next rung: jy-ek-b01 (adds props and animations).'),
    'jy-ek-b01': dict(arc='ek', level='props', travel=(10.625, 4.30, -4.5), stop=10150,
                      caps=[4220, 8900, 9260, 9380, 9500, 9620, 9740, 9900, 10100],
                      purpose='JY EK bisect rung two: jy-ek-a01 plus the TV and time-transition props and every original '
                              'AnimationComponent (still no doors link). Run only if jy-ek-a01 renders; a stall here puts '
                              'the hang in the props or animations, a pass leaves the doors link.'),
    'jy-gc-a01': dict(arc='gc', level=None, travel=GC_LANDING, stop=10900,
                      caps=[4220, 9000, 9260, 9500, 9700, 9900, 10100, 10300, 10600, 10850],
                      purpose='JY GC first beat on gc1-tf21, no p1_wrld: boot straight into the Zero Gate landing in '
                              'p1_az0b (W4Z stage, BC5), talk to the Zero Gate NPC: two SV lines, sets PLD_GC_ENTRY, talk '
                              'again for the repeat line. HELD until the W4Z p1_az0b stage exists (W4Z_w4z-az-st01-spec). '
                              'Rooms (p1_ei11-14, p1_ei21) are not mounted: DU-imported rooms still need the p1_ekhm hang '
                              'cause resolved.'),
    'jy-gd-a01': dict(arc='gd', level=None, travel=(1016.15, 100.226, -340.82), stop=11000, dlc=True,
                      caps=[4220, 8800, 9260, 9380, 9500, 9620, 9900, 10200, 10500, 10900],
                      purpose='JY GD first beat (new gd1-tf21): SV bus-stop arrival in p1_dlc1 (Kitakami), Carmine/Kieran '
                              'lines from sdc01_0050 (stand-in model, no battle), sets FSYS_YMAP_SCENARIO_SDC01_0050. Pass: '
                              'visible Kitakami ground, then the five SV lines in order, then the repeat line on a second '
                              'talk.'),
    'jy-gf-a01': dict(arc='gf', level=None, travel=(1577.3, 151.557, -439.75), stop=11000, dlc=True,
                      caps=[4220, 8800, 9260, 9380, 9500, 9620, 9900, 10200, 10500, 10900],
                      purpose='JY GF first beat (new gf1-tf21): SV Terarium entry in p1_dlc2, Director Cyrano lines from '
                              'sdc02_0010 (stand-in model), sets FSYS_YMAP_SCENARIO_SDC02_0010. Pass: visible Terarium '
                              'ground, the three lines, then the repeat line.'),
    'jy-gg-a01': dict(arc='gg', level=None, travel=(0.0103, 0.00098, 6.33586), stop=10800, dlc=False,
                      caps=[4220, 9000, 9260, 9380, 9500, 9620, 9900, 10200, 10500, 10750],
                      purpose='JY GG first beat (new gg1-tf21): p1_acad hall (CE doors-02 hall only, no p1_wrld), tournament '
                              'desk NPC with authored English text, Enter/Not yet menu; Enter sets PLD_GG_ENROLLED. Pass: '
                              'hall renders, prompt and menu visible, enrollment line.'),
}


def inputs(label, p):
    keys = [boot()]
    if p.get('dlc'):
        keys += [f'{t}:A:10' for t in range(5550, 8351, 400)]            # tutorial dismissals (GD/GF plans)
    keys += talk_close(9200)
    keys += [f'{t}:A:8' for t in range(9740, 10700, 100)]
    return ','.join(keys)


def control(label):
    p = SPECS[label]
    caps = p['caps']
    if len(caps) > 18 or caps != sorted(set(caps)) or max(caps) >= p['stop'] - 1:
        raise ValueError('capture plan')
    return {'label': label, 'stop_frame': p['stop'], 'capture_frames': caps, 'input': inputs(label, p),
            'trace_reads': True, 'supplied_save_seed': 'lumiose-open-01',
            KEY: {'arc': p['arc'], 'level': p['level'], 'travel_position': list(p['travel'])}}


def specs():
    lines = ['JY first-beat specs (hidden, muted, private save copy, ordinary lock). Order and prerequisites:']
    for i, label in enumerate(SPECS, 1):
        path, spec = HERE / f'JY_{label}.json', HERE / f'JY_{label}-spec.json'
        path.write_text(json.dumps(control(label), indent=2) + '\n')
        env = {'PYTHONIOENCODING': 'utf-8', 'W6_TALK': 'tf21'}
        if SPECS[label].get('dlc'):
            env.update(W4T_IDX='keep', W4T_CLIFF_LOD='pin', W4T_CLIFF_FADE='min', W4T_CLOD_SHADOW='off', FT_BC='on')
        spec.write_text(json.dumps({
            'label': f'paldea-{label}', 'purpose': SPECS[label]['purpose'], 'cwd': HERE.as_posix(),
            'timeout_seconds': 2400, 'command': [PY, '-B', (HERE / 'JY_run.py').as_posix(), path.as_posix()],
            'env': env}, indent=2) + '\n')
        value = control(label)[KEY]
        need = [f'{n}: {"staged" if ok else "NOT STAGED, " + how}' for n, ok, how in prerequisites(value)]
        lines.append(f'{i}. {spec.as_posix()}  [{"; ".join(need) or "no extra prerequisites"}]')
    READY.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return lines


if __name__ == '__main__':
    if sys.argv[1:] == ['--specs']:
        print('\n'.join(specs()))
        raise SystemExit(0)
    path = Path(sys.argv[1])
    plan = json.loads(path.read_bytes())
    if sys.argv[2:] == ['--dry-check']:
        print(json.dumps(dry_check(plan[KEY])))
        raise SystemExit(0)
    import run_unified_za_qa as qa
    qa.LAYERS[KEY] = 'JY_run'
    raise SystemExit(qa.main(path))
