"""W24 '-sv' wrapper layer for run_unified_za_qa: mount the sealed base stage through its own layer, then copy the
W24 -sv delta (W24_sv_overlay) into the same mod folder (asset + placement tables replaced, template table and
converted SV character packs added).

value = {'base_key': '<base ingredient key, e.g. w6t_ingredient>', 'base_layer': '<its layer module>',
         'base': {<the base ingredient>},
         'sv': '<sv stage name under private/w24/sv-stages>'}
A -sv control is the base control with its ingredient wrapped this way and a fresh label."""
import json
import os
import shutil
import sys
from hashlib import sha256
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W24_sv_overlay as O  # noqa: E402


def _long(p):
    return '\\\\?\\' + str(Path(p).resolve())


def verify(value):
    name = value['sv']
    m = json.loads((O.OUT / name / 'sv-manifest.json').read_text(encoding='utf-8'))
    r = O.check(name)
    if r['mismatched'] or not r['base_unchanged']:
        raise ValueError(f'W24 -sv stage {name} does not match its manifest or its base changed: {r}')
    return m


def idle_actors(value, manifest):
    from QQ_idle import CAST_LINES

    actors = {npc: key for npc, key in manifest['npcs'].items() if key.split('-', 1)[0] in CAST_LINES}
    actors.update(manifest.get('sv_idle_sources', {}))
    overrides = value.get('sv_idle_sources', {})
    if not (actors.keys() | overrides.keys()) <= manifest['npcs'].keys():
        raise ValueError('SV idle source overrides must name W24 placements')
    return dict(actors, **overrides)


def mount(value, data):
    import run_unified_za_qa as qa
    m = verify(value)
    base_layer = import_module(value['base_layer'])
    if value['base_layer'] in ('CH_services', 'CV_raids'):
        # W6F: these layers pin the QA folder to their own replay label; under -sv the run has a fresh label.
        base_state = base_layer.mount(value['base'], data, label=Path(data).resolve().parent.name)
    else:
        base_state = base_layer.mount(value['base'], data)
    place_rel = O.PLACEMENT + '.bin'
    want = m['base_tables_sha256']['placement']
    mods = [d for d in (Path(data) / 'mods').iterdir() if (d / 'romfs' / place_rel).exists()
            and sha256((d / 'romfs' / place_rel).read_bytes()).hexdigest() == want]
    if len(mods) != 1:
        raise ValueError(f'expected one mounted mod with the base placement table, found {[d.name for d in mods]}')
    dst = mods[0] / 'romfs'
    asset_rel = O.ASSET + '.bin'
    if m['base_tables_sha256']['asset'] and sha256((dst / asset_rel).read_bytes()).hexdigest() !=             m['base_tables_sha256']['asset']:
        raise ValueError('mounted base asset table is not the one the -sv stage was built on')
    if not m['base_tables_sha256']['asset'] and any((d / 'romfs' / asset_rel).exists()
                                                    for d in (Path(data) / 'mods').iterdir()):
        raise ValueError('base used the stock asset table but a mounted mod replaces it')
    tables = {O.ASSET + '.bin', O.PLACEMENT + '.bin', O.OBJTEMP + '.bin'}
    linked = 0
    for rel in m['files']:
        os.makedirs(os.path.dirname(_long(dst / rel)), exist_ok=True)
        src, tgt = O.OUT / value['sv'] / 'romfs' / rel, _long(dst / rel)
        if rel in tables:                       # replaced members: private copies
            if os.path.exists(tgt):
                os.remove(tgt)
            shutil.copyfile(src, tgt)
            continue
        try:                                    # read-only character packs: hard links (no D: growth)
            os.link(_long(src), tgt)
            linked += 1
        except OSError:
            shutil.copyfile(src, tgt)
    result = {'mode': 'w24-sv', 'base': base_state, 'sv_files': len(m['files']), 'hard_linked': linked,
              'mod': mods[0].name, 'npcs': len(m['npcs'])}
    if value.get('sv_idle'):
        from QQ_idle import apply
        import W6C_build as w

        def lower(rel):
            path = dst / rel
            return path.read_bytes() if path.is_file() else None

        actors = idle_actors(value, m)
        files = {rel: lower(rel) for rel in (asset_rel, place_rel)}
        for rel, body in apply(w, files, actors, lower).items():
            path = dst / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            pending = path.with_name(path.name + '.qq-idle')
            pending.write_bytes(body)
            pending.replace(path)
        result['sv_idle_npcs'] = len(actors)
    return result


def dry_check(value):
    m = verify(value)
    report = {'sv': value['sv'], 'files': len(m['files']), 'npcs': len(m['npcs']), 'unconverted': len(m['unconverted'])}
    if value.get('sv_idle'):
        report['sv_idle_npcs'] = len(idle_actors(value, m))
    return report
