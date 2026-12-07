"""VZ round 5: effect locators for the W18 custom models, which have no SV locator of their own.

Donor per stem (W18-CUSTOM-POKEMON.json base_stem, W18_custom.py builds each guest on that SV base folder and its
skeleton): SV's own locator of the base model, through VZ_locators.to_za. Nodes parented to the model root or
`origin` are scaled by custom/base mesh height (trmdl MaxBound.Y), bone-parented ones are kept (same skeleton).
Rushing Currents (pm0881) has its own all-fours model with three cannons but no cannon bones (Avalugg skeleton), so
its attack/ranged/front nodes come from its own mesh (upper cannon pair, bottom cannon), see CANNONS.
Writes into VZ_OUT (default private/w12-locators-01) and its manifest; then run `VZ_locators.py --check`.
Usage (Tera Python): VZ_w18_locators.py
"""
import hashlib
import json
import os
import sys
from pathlib import Path

os.environ.setdefault('VZ_OUT', 'D:/Games/Paldea/pc-agent-20261114/private/w12-locators-01')
sys.path.insert(0, str(Path(__file__).resolve().parent))
import VZ_locators as V  # noqa: E402
from W9_archive import Game  # noqa: E402
from sv_source import fixture_or_selected  # noqa: E402

SV_DIRS = (Path('D:/Games/Paldea/pc-agent-20261114/private/w18-paradox-fakemon/sv-base/pokemon/data'),
           Path('D:/Games/Paldea/pc-agent-20261114/private/w12/sv-root/pokemon/data'))
# stem: (SV base stem, locator numbers the W12 catalog names)
DONORS = {'pm0881_00_00': ('pm0751_00_00', ('00000', '10000')),   # Rushing Currents, base Avalugg
          'pm0882_00_00': ('pm0003_00_00', ('00000',)),          # Gnawing Vines, base Venusaur
          # pm0883_00_00 (Restless Sparks) excluded: its stem is stock Marshadow's (802) folder
          'pm1802_00_00': ('pm0003_00_00', ('00000',)),          # Gnawing Vines after WR's folder move (w18-wr-folders-01)
          'pm1803_00_00': ('pm0026_00_00', ('00000', '10000')),   # Restless Sparks after WR's folder move
          'pm0143_00_31': ('pm0143_00_00', ('00000',)),          # Mosslax
          'pm0235_00_31': ('pm0235_00_00', ('00000',)),          # Decorator Smeargle
          'pm0330_51_00': ('pm0330_00_00', ('00000', '20000'))}   # Mega Flygon
# pm0881 cannon tips measured from its own mesh (bind pose, model units): upper pair centre, bottom cannon
CANNONS = {'eff_rangeattack02': (0.0, 2.12, 2.31), 'eff_rangeattack01': (0.0, 0.65, 2.95),
           'eff_attack01': (0.0, 0.9, 3.0), 'eff_attack03': (0.0, 0.9, 3.0), 'eff_front01': (0.0, 0.9, 2.9),
           'eff_frontunder01': (0.0, 0.0, 3.0), 'eff_mouth02': (0.0, 0.65, 2.95)}


def mesh_h(trmdl):
    return V.decode_kind(trmdl.read_bytes(), 'trmdl')['Bounds']['MaxBound']['Y']


def sv_dir(stem):
    return next(d / stem[:6] / stem for d in SV_DIRS if (d / stem[:6] / stem).is_dir())


def main(stems=None):
    rel_of = lambda s, n: f'ik_pokemon/data/{s[:6]}/{s}/locators/{s}_{n}_eff.trskl'
    manifest_path = V.OUT / f'{V.OUT.name}.json'
    manifest = json.loads(manifest_path.read_text())
    with Game('sv', source=fixture_or_selected()) as g:
        for stem, (base, nums) in DONORS.items():
            if stems and stem not in stems:
                continue
            have = V.bones(stem)
            scale = mesh_h(V.W12 / f'ik_pokemon/data/{stem[:6]}/{stem}/{stem}.trmdl') / mesh_h(sv_dir(base) / f'{base}.trmdl')
            for num in nums:
                src_path = next((p for p in (f'pokemon/data/{base[:6]}/{base}/locators/{base}_{n}_eff.trskl' for n in (num, '00000'))
                                 if g.owners([p]).get(p)), None)
                assert src_path, (stem, num)
                src = g.read(src_path)
                doc = V.to_za(V.decode(src), have)
                for n in doc['TransformNodes']:
                    t = n['Transform_']['Translate']
                    if stem == 'pm0881_00_00' and n['Name'] in CANNONS:
                        n['ParentNodeName'] = 'origin'
                        t.update(zip('XYZ', CANNONS[n['Name']]))
                    elif n['ParentNodeName'] in ('', 'origin'):
                        t.update({k: t[k] * scale for k in 'XYZ'})
                data = V.encode(doc)
                back = V.decode(data)['TransformNodes']
                assert [n['Name'] for n in back] == list(V.ZA_NODES), stem
                assert all(n['ParentNodeName'] in have or n['ParentNodeName'] == '' for n in back), stem
                dest = V.OUT / 'romfs' / rel_of(stem, num)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                manifest['files'][rel_of(stem, num)] = {
                    'src': src_path, 'src_sha256': hashlib.sha256(src).hexdigest(),
                    'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
                    'how': f'VZ_w18_locators.py: W18 donor {base}, origin nodes x{scale:.3f}' +
                           (', cannon nodes from own mesh' if stem == 'pm0881_00_00' else '')}
                if rel_of(stem, num) in manifest.get('no_sv_locator', []):
                    manifest['no_sv_locator'].remove(rel_of(stem, num))
                print(stem, num, 'from', src_path.rsplit('/', 1)[-1], f'scale {scale:.3f}', 'lockon y',
                      round(back[-1]['Transform_']['Translate']['Y'], 3))
    manifest_path.write_text(json.dumps(manifest, indent=1))


if __name__ == '__main__':
    main()
