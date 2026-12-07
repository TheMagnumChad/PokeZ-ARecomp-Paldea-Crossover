"""XR14: zoo twins for the material-class layers: XR_zoo.py's ring with other species (same court, same pans).
  XR_zoo_mat.py build ring|gloss|metal|glow     -> private/xr-zoo-gloss-01 | private/xr-zoo-metal-01
  XR_zoo_mat.py spec gloss|metal LABEL SEED [EXTRA_MANIFEST ...]
Encount rows are cloned from an existing row and given the species' devNo (as XR_zoo does for Scatterbug)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_zoo as Z  # noqa: E402

ROW = 'ect_bd_345_03_09'
SETS = {'ring': (lambda base: base[:1] + [('Chikorita', 152, 0, ROW)] + base[1:],
                 'xr-zoo-02 ring + stock Z-A Chikorita (Grass, pale, layer-tinted white albedo) next to Sprigatito, so '
                 'port and stock stand in the same light (lead XR15 colour question).'),
        'gloss': ([('Vibrava', 329), ('Flygon', 330), ('Tentacool', 72), ('Tentacruel', 73), ('Quaxly', 912),
                   ('Quaxwell', 913), ('Quaquaval', 914)],
                  'Class (b) translucent/gloss: Vibrava/Flygon wings (Transparent->IkCharacterTransparent, stock Thin '
                  'refraction + premultiplied alpha), Tentacool/Tentacruel FresnelEffect SV values, Quaxly line hair '
                  'FresnelBlend (stock template).'),
        'metal': ([('Magnemite', 81), ('Magneton', 82), ('Magnezone', 462), ('Pawniard', 624), ('Bisharp', 625),
                   ('Bronzor', 436), ('Bronzong', 437)],
                  'Class (c) metallic: layer 2 metallic from SV\'s own metallic map on Magnemite line, Pawniard, '
                  'Bisharp, Bronzor line (stock metal probe, stock metal-layer specular).'),
        'glow': ([('Miraidon', 999), ('Rabsca', 923), ('Rellor', 922)],
                 'Classes (e)/(d): Miraidon inner glow (SV InsideEmissionParallax, stock switch set), Rabsca iridescence '
                 '(SV Iridescence + stock enum switches); Rellor whole-body emission (FresnelEffect swap PROPOSAL, only '
                 'in the emis spec). Dev numbers = the W12 catalogue species ids (Miraidon 999 form 0 = pm1103_11_00).')}

if __name__ == '__main__':
    a = sys.argv[1:]
    sp, note = SETS[a[1]]
    Z.SPECIES = sp(Z.SPECIES) if callable(sp) else [(n, d, 0, ROW) for n, d in sp]
    Z.NOTES = note
    if a[0] == 'build':
        Z.build(f'xr-zoo-{a[1]}-01')
    else:
        Z.spec(a[2], f'xr-zoo-{a[1]}-01', a[3], a[4:])
