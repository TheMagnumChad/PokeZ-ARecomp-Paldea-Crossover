"""W9T6: Tera visual asset manifest from the player's SV copy and the stock Z-A data (static; private D: only).

Reads (all private, read-only):
  * Violet members extracted by `W8_extract.py violet w9t6-crown <paths>` (crown particles, jewel_mNN materials, the
    ob1230_jewel object) under private/riding/extract/violet/w9t6-crown;
  * W9's Tera particle staging (W9_tera_stage.py: private/w9/W9-tera-stage-01.json + overlay paldea-tera-effects);
  * W9's Violet Tera file index (W9-violet-tera-files-01.json) for SV's sequence timelines;
  * Z-A battle HUD archives extracted by `W8_extract.py za w9t6-ui ui/data/btl_app/...arc`;
  * the Z-A pack-name list (private/claude2/W4V-packnames-za.txt) for the Mega sequence family.
Writes private/w9/tera/w9t6/w9t6-visual-assets-01.json:
  crowns    type -> SV crown particle, its staged Z-A wrapper (te<NN>_<k>), byte equality with the staged copy;
  tint      type -> SV jewel_mNN EmissionColor / EmissionIntensity / JewelBaseColorBrightness (the per-type tint);
  ob1230    what the object really is (Terapagos's crystal piece, pm1130_11 textures), bones;
  sequence  Z-A Mega full/short demo family <-> SV Tera full/short timelines (W9T6_visual.md section 3);
  hud       pane census: player plate (no type pane), move panel type icon panes and texture, gauge.
Also prints the C table W9T_tera6.c embeds (W9T_build6.py checks it against this manifest).
No game, no lock, no compiler. Usage: W9T6_assets.py [write|check|table]
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import os

PRIVATE = Path(os.environ.get('W21_PRIVATE_ROOT', 'D:/Games/Paldea/pc-agent-20261114/private'))
UI_DIR = PRIVATE / 'riding/extract/za/w9t6-ui'
STAGE = PRIVATE / 'w9/W9-tera-stage-01.json'
OVERLAY = PRIVATE / 'w9/staging/paldea-tera-effects/overlay/mods/paldea-tera-effects/romfs'
ZA_PACKS = PRIVATE / 'claude2/W4V-packnames-za.txt'
OUT = PRIVATE / 'w9/tera/w9t6/w9t6-visual-assets-01.json'
TYPES = list(range(18)) + [99]
ZA_NAMES = ['Normal', 'Kakutou', 'Hikou', 'Doku', 'Jimen', 'Iwa', 'Mushi', 'Ghost', 'Hagane', 'Honoo', 'Mizu', 'Kusa',
            'Denki', 'Esper', 'Koori', 'Dragon', 'Aku', 'Fairy']


def require(ok, message):
    if not ok:
        raise ValueError(message)


def h(data):
    return sha256(data).hexdigest()


def crowns(read):
    mapping = json.loads(STAGE.read_text(encoding='utf-8'))['mapping']
    out = {}
    for t in TYPES:
        path = f'effect/battle_ej/ej_transform_end{t:02d}/ej_transform_end{t:02d}_crown.ptcl'
        body = read(path)
        row = [m for m in mapping if m['violet_path'] == path]
        require(len(row) == 1, f'{path}: not staged exactly once by W9')
        short = row[0]['short']
        staged = (OVERLAY / row[0]['za_ptcl']).read_bytes()
        wrapper = OVERLAY / f'world/ik_obj_template/effect/battle/tera/{short}_/{short}_0.trsot'
        require(staged == body and wrapper.is_file(), f'{short}: staged copy differs or wrapper missing')
        sections = {tag: body.count(tag.encode()) for tag in ('G3PR', 'PRMA', 'BNTX', 'EMTR', 'ESTA')}
        require(sections['G3PR'] == 1 and sections['EMTR'] >= 1, f'{short}: crown geometry section missing')
        out[str(t)] = {'sv_path': path, 'sha256': h(body), 'bytes': len(body), 'za_short': short,
                       'za_ptcl': row[0]['za_ptcl'], 'za_object': wrapper.relative_to(OVERLAY).as_posix(),
                       'sections': sections}
    return out


def tint(read):
    import W4T_mtr as M

    out = {}
    for t in TYPES:
        material = M.read(read(f'effect/materials/jewel_m{t:02d}/jewel_m{t:02d}.trmtr'))['Materials'][0]
        floats = {p['Name']: p['Value'] for p in material.get('FloatParams') or []}
        vecs = {p['Name']: p['Value'] for p in material.get('Vec4fParams') or []}
        out[str(t)] = {'shaders': [s['Name'] for s in material['Shader']],
                       'emission_color': [round(v, 4) for v in vecs['EmissionColor'][:3]],
                       'emission_intensity': floats.get('EmissionIntensity'),
                       'jewel_base_color_brightness': floats.get('JewelBaseColorBrightness'),
                       'fresnel_color': [round(v, 4) for v in vecs.get('EmissionFresnelColor', [0, 0, 0])[:3]]}
    return out


def ob1230(read):
    import W4T_mtr as M

    material = M.read(read('chara/model_ob/ob1230_jewel/ob1230_00.trmtr'))['Materials']
    textures = sorted({t['File'] for m in material for t in m['Textures']})
    bones = sorted(set(re.findall(rb'[A-Za-z_][A-Za-z0-9_]{2,}', read('chara/model_ob/ob1230_jewel/ob1230_00.trskl'))) - {b'trskl'})
    owner = sorted({re.match(r'(pm\d{4}_\d\d)', f).group(1) for f in textures if re.match(r'pm\d{4}_\d\d', f)})
    return {'materials': [(m['Name'], m['Shader'][0]['Name']) for m in material], 'textures': textures,
            'texture_owner': owner, 'bones': [b.decode() for b in bones],
            'reading': 'not the generic Tera crown: a jewel object textured from pm1130_11 (Violet folder of '
                       'Terapagos, Terastal form) with a loc_attach bone. The per-type crowns are the '
                       'ej_transform_endNN_crown particles (G3PR primitive geometry), which Z-A plays as is.'}


def sequence_index(source):
    return source.workspace(PRIVATE / 'w9') / f'W9-{source.edition}-tera-files-01.json'


def sequence(index):
    rows = json.loads(index.read_text(encoding='utf-8'))
    rows = rows['files'] if isinstance(rows, dict) else rows
    paths = sorted(r['path'] for r in rows if r.get('path'))
    za = [p for p in ZA_PACKS.read_text().split() if 'm_shinka' in p or 'm_short' in p]
    pick = lambda pattern: [p for p in paths if re.search(pattern, p)]  # noqa: E731
    return {
        'za_mega_full': {'timelines': sorted({re.sub(r'\.trpak$', '', p) for p in za if 'm_shinka' in p})[:40],
                         'gate': '0x3aac64 cut-in branch when 0x5f7f84(actor) && 0x95b578(); key mons_megaevo_N '
                                 '(0x29eefc -> 0x33e510), then 0x3abaf8 and CommandMegaEvolution 0x3ab6f0'},
        'za_mega_short': {'timeline_types': ['m_short_pc', 'm_short_poke', 'm_short_grow', 'm_short_npc'],
                          'gate': '0x3aac64 non-cut-in path: 0x1fafe0(actor) false -> presentation 0x3ab2f0'},
        'sv_tera_full': {'timelines': pick(r'^demo/ej/ej_transform0[1-4]/.*\.trtml$'),
                         'cameras': pick(r'^demo/ej/ej_transform01/.*\.trcma$'),
                         'orb': pick(r'ob0228_takaraball'),
                         'particles_start': len(pick(r'ej_transform_start.*\.ptcl$')),
                         'note': 'ej_transform01 = player orb charge + throw (ride_ground/ride_water camera '
                                 'variants); 02-04 trainer variants; _mask/_trtl/_lastmask = Ogerpon/Terapagos'},
        'sv_tera_short': {'timelines': pick(r'^effect/battle_ej/ej_transform_(end|mask_end|trtl_end)/.*\.trtml$'),
                          'particles_end': len(pick(r'ej_transform_end\d\d/.*\.ptcl$')),
                          'note': 'crystallization + crown on the field, no orb'},
        'rule': 'Z-A full Mega cut-in -> SV full Tera (ej_transform01 + end); Z-A short Mega -> SV short Tera '
                '(ej_transform_end: crystals form, crown appears). User decision 2026-11-30.',
    }


def sarc(data):
    require(data[:4] == b'SARC', 'not a SARC')
    header = struct.unpack_from('<H', data, 4)[0]
    start = struct.unpack_from('<I', data, 0xc)[0]
    count = struct.unpack_from('<H', data, header + 6)[0]
    names_at = header + 12 + 16 * count + 8
    out = {}
    for i in range(count):
        _, attr, s, e = struct.unpack_from('<IIII', data, header + 12 + 16 * i)
        o = names_at + (attr & 0xffff) * 4
        out[data[o:data.index(b'\0', o)].decode()] = data[start + s:start + e]
    return out


def panes(layout):
    at, count = struct.unpack_from('<H', layout, 6)[0], struct.unpack_from('<H', layout, 0x10)[0]
    names, textures = [], []
    for _ in range(count):
        magic, size = layout[at:at + 4], struct.unpack_from('<I', layout, at + 4)[0]
        if magic in (b'pan1', b'pic1', b'txt1', b'prt1'):
            names.append(f'{magic[:3].decode()}:{layout[at + 0xc:at + 0x24].split(bytes(1))[0].decode()}')
        elif magic == b'txl1':
            n = struct.unpack_from('<H', layout, at + 8)[0]
            for k in range(n):
                o = at + 12 + struct.unpack_from('<I', layout, at + 12 + 4 * k)[0]
                textures.append(layout[o:layout.index(b'\0', o)].decode())
        at += size
    return names, textures


def hud():
    out = {}
    for arc, layout in (('btl_app_pokeplate_00', 'btl_app_pokeplate_00'), ('btl_app_waza_00', 'btl_app_waza_parts_00'),
                        ('btl_app_gauge_00', 'btl_app_gauge_00')):
        files = sarc((UI_DIR / f'ui__data__btl_app__{arc}.arc').read_bytes())
        names, textures = panes(files[f'blyt/{layout}.bflyt'])
        out[layout] = {'panes': [n for n in names if n.startswith(('pic', 'prt', 'txt'))], 'textures': textures,
                       'type_animations': sorted(k for k in files if k.endswith('_type.bflan'))}
    plate = out['btl_app_pokeplate_00']['panes']
    require(not any('type' in p for p in plate), 'the player plate gained a type pane')
    require({'pic:P_type_icon_00', 'pic:P_type_icon_01'} <= set(out['btl_app_waza_parts_00']['panes']) and
            'btl_icon_type_00^s' in out['btl_app_waza_parts_00']['textures'], 'move panel type icon panes moved')
    out['reading'] = ('No per-Pokemon type pane on the player plate (btl_app_pokeplate_00: icon, item, buff, level, '
                      'name, HP, sick, status parts). The move panels draw the type icon with P_type_icon_00/01 from '
                      'btl_icon_type_00 selected by the btl_app_waza_parts_0N_type animation. A Tera icon needs a '
                      'layout overlay (a part reusing that texture + _type animation on the plate) and a native '
                      'frame-select site: specified, not implemented.')
    return out


def manifest(read, index):
    return {'schema': 'w9t6-visual-assets-01', 'crowns': crowns(read), 'tint': tint(read), 'ob1230': ob1230(read),
            'sequence': sequence(index), 'hud': hud(),
            'za_material_hooks': {
                'IkCharacter': 'EnableAuraEffect option; Aura{ColorScale,ColorScrollSpeed,NoiseScale,NoiseScrollSpeed,'
                               'Intensity,RimPower} floats; AuraColorMap/AuraNoiseMap textures',
                'runtime': 'EnableAuraEffect per instance 0xb12e10; aura params + maps 0xbdbbc0 (via 0x183cb40); '
                           'float params by name 0x183ca88 (closure 0x2b027dc zeroes them); Jewel* params exist in '
                           'the Z-A material name tables (0x3eeb258..0x3eec830)'},
            'fallback_only': ['body crystal refraction: SV jewel_mNN uses PokemonEffect/PokemonEffectClearCoat '
                              '(no Z-A program); the tint rides IkCharacter emission/aura instead']}


def c_table(m):
    rows = []
    for t in TYPES:
        crown, tint_row = m['crowns'][str(t)], m['tint'][str(t)]
        r, g, b = tint_row['emission_color']
        rows.append(f'    {{{t}, "{crown["za_short"]}", {r:g}f, {g:g}f, {b:g}f}},')
    return '\n'.join(rows)


def main():
    import argparse
    from sv_source import fixture_or_selected
    from W9_archive import Game
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('write', 'check', 'table'), nargs='?', default='check')
    parser.add_argument('--edition', choices=('scarlet', 'violet'))
    parser.add_argument('--compass', action='store_true', help='Use stock Tera presentation')
    args = parser.parse_args()
    source = fixture_or_selected()
    require(args.edition in (None, source.edition), 'Selected BX edition differs from requested edition')
    index = sequence_index(source)
    with Game('sv', source=source) as game:
        m = manifest(game.read_required, index)
    arg = args.action
    if arg == 'table':
        print(c_table(m))
        return 0
    body = json.dumps(m, indent=1, ensure_ascii=False)
    if arg == 'write':
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(body, encoding='utf-8')
    else:
        require(OUT.is_file() and json.loads(OUT.read_text(encoding='utf-8')) == json.loads(body),
                'manifest differs from the sources: run write')
    print(json.dumps({'manifest': str(OUT), 'sha256': h(body.encode()), 'crowns': len(m['crowns']),
                      'tints': len(m['tint']), 'ob1230_owner': m['ob1230']['texture_owner'],
                      'sv_full_timelines': len(m['sequence']['sv_tera_full']['timelines']),
                      'sv_short_timelines': len(m['sequence']['sv_tera_short']['timelines']),
                      'check': 'ok'}, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
