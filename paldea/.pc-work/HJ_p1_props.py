"""HJ P1: convert the SV picnic props (table + tablecloths, basket, chairs, lantern, cooking set, shower head)
into a Z-A romfs layer on D:.

SV and Z-A share the Trinity model formats (trmdl/trmsh/trmbf/trmtr/trskl/bntx), so the conversion is the same
one DU_interiors/W4 use for SV furniture: a literal-path closure from each seed .trmdl in the player's Violet copy
(W4_area_import.closure), written under p1-stage/romfs at its SV path, plus a shader audit of every .trmtr
against the stock Z-A shader libraries (AL_town_stall.shader_library). A material whose shader label is absent
from Z-A is reported as `foreign_shader` and the layer is refused (`--allow-foreign` only for diagnosis).
Then run FO_refcheck.py --root <p1-stage>/romfs for the unresolved-reference check (must be 0).

Static only: no game launch, no lock, nothing outside D:/Games/Paldea/pc-agent-20261114/private/HJ.
Prints counts only.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

STAGE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\HJ\p1-stage')
ROMFS = STAGE / 'romfs'
REPORT = STAGE / 'reports' / 'props.json'
M = 'field_graphic/common_model/'

# Seed models per prop role. Names come from violet-pack-names.tsv (first member of each pack) and the
# HO probe (base table is SV's own misspelling `pi_tabel01`; its two cloth variants are 01_01 / 01_02).
ROLES = {
    'table': [M + 'pi_tabel01/pi_tabel01.trmdl'],
    'tablecloth': [M + 'pi_tabel01/pi_tabel01_01_01.trmdl', M + 'pi_tabel01/pi_tabel01_01_02.trmdl',
                   M + 'pi_table01_dlc2/pi_table01_01_03_dlc2.trmdl'],
    'basket': [M + 'pi_basket01/pi_basket01.trmdl', M + 'pi_basket02/pi_basket02.trmdl'],
    'chairs': [M + 'pi_chair01/pi_chair01.trmdl', M + 'pi_chair01_dlc1/pi_chair01_dlc1_01_02.trmdl',
               M + 'pi_chair01_dlc2/pi_chair01_dlc2_01_01.trmdl'],
    'lantern': [M + 'pi_lantern01/pi_lantern01.trmdl'],
    'cooking_set': [M + 'pi_wooddish01/pi_wooddish01.trmdl', M + 'pi_dish02/pi_dish02.trmdl',
                    *[M + f'pi_cup0{n}/pi_cup0{n}_0{v}.trmdl' for n in range(1, 6) for v in (1, 2)]],
    'wash': [M + 'pi_showerhead01/pi_showerhead01.trmdl'],
}
# Shader labels with Z-A evidence beyond the three packed libraries' token scan: W4Z_area_zero.SHADERS
# ('ships' rows) and W4T_terrain_material.md (stock Z-A BGLayer rows: sky, prism).
KNOWN_ZA = {'Standard', 'Shadow', 'Transparent', 'BGLayerDepthFade', 'DepthFade', 'BGLayer', 'Unlit', 'Water',
            'Tree', 'Imposter', 'Decal'}
# Light rigs used by the scene (copied at their SV paths when present).
LIGHTS = ['env/fel/fel_picnic/fel_picnic.trlgt', 'env/fel/fel_picnic_point/fel_picnic_point.trlgt',
          'env/fel/fel_pi_lantern/fel_pi_lantern.trlgt']


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--allow-foreign', action='store_true')
    ap.add_argument('--no-shader-audit', action='store_true')
    a = ap.parse_args(argv)
    from W4_area_import import closure, resolve
    seeds = [p for v in ROLES.values() for p in v]
    # Drop guessed cup variants that do not exist; every other seed must resolve.
    present = {p for p, (_, body, _) in resolve(seeds + LIGHTS).items() if body is not None}
    required = [p for p in seeds if 'pi_cup0' not in p]
    if set(required) - present:
        raise SystemExit(json.dumps({'missing_seed': sorted(set(required) - present)}))
    seeds = [p for p in seeds if p in present]
    resolved, unresolved = closure(sorted(seeds))
    files = {p: body for p, (_, body) in resolved.items()}
    files.update({p: body for p, (_, body, _) in resolve([l for l in LIGHTS if l in present]).items() if body})
    shaders = Counter()
    if not a.no_shader_audit:
        from AL_town_stall import material_shaders, shader_library
        per = {p: Counter(material_shaders(b)) for p, b in files.items() if p.endswith('.trmtr')}
        for c in per.values():
            shaders.update(c)
        lib = shader_library(set(shaders))['checked']
        stock = Counter()
        for row in lib.values():
            stock.update(row.get('material_shader_labels', {}))
            stock.update({k: v for k, v in row.get('case_insensitive_exact_token_counts', {}).items() if v})
        foreign = sorted(s for s in shaders if s and s not in stock and s not in KNOWN_ZA)
    else:
        foreign = []
    if foreign and not a.allow_foreign:
        raise SystemExit(json.dumps({'foreign_shader': foreign}))
    for p, body in files.items():
        dest = ROMFS / p
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)
    roles = {r: [p for p in v if p in present] for r, v in ROLES.items()}
    report = dict(task='HJ', phase='P1', private=True, packaged=False, roles=roles,
                  files=len(files), unresolved=unresolved, shaders=dict(shaders), foreign_shader=foreign,
                  by_ext=dict(Counter(Path(p).suffix for p in files)),
                  sha256={p: sha256(b).hexdigest() for p, b in sorted(files.items())})
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps(dict(seeds=len(seeds), files=len(files), unresolved=len(unresolved),
                          shaders=dict(shaders), foreign=foreign, by_ext=report['by_ext'])))


if __name__ == '__main__':
    main(sys.argv[1:])
