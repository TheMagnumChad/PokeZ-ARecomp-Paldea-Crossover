"""VY round 85: terrain fixes on the 82t teaser (73t4 + vy17-opaque + vy24-seabed + vy23-boxuv + vy13 env).
  85a blend: vy23-boxuv -> vy27-blend (same box-UV geometry; sand twin 31 merged into 59 + weights blurred 1.5 m)
  85b sea  : vy24-seabed -> vy28-sea (floor 1 m under the open sea, shallow teal -> deep blue, ocean-plane coverage only)
  85c both
"""
from LEAD_clone_vh import clone

BLEND = ('vy23-boxuv', 'vy27-blend/vy27-blend.json')
SEA = ('vy24-seabed', 'vy28-sea/vy28-sea.json')
F15700 = ('frame_15700: the grass/sand line behind Nemona is one soft ~3-4 m wavy fade, no straight-edged teeth or '
          'triangular sand patches in the grass')
F15700_SAME = 'frame_15700: ground as 82t (teeth unchanged: this spec does not touch the ground)'
F8900 = ('frame_08900: past the near teal band the sea stays blue-teal and darkens toward the horizon; no grey slab, no pale '
         'strip; the stacks stand in blue water')
F8900_SAME = 'frame_08900: sea as 82t (grey slab: this spec does not touch the sea)'
SPECS = [('85a', 'blend fix', [BLEND], F15700, F8900_SAME),
         ('85b', 'sea fix', [SEA], F15700_SAME, F8900),
         ('85c', 'blend + sea fixes', [BLEND, SEA], F15700, F8900)]

if __name__ == '__main__':
    from pathlib import Path
    for lab, *_ in SPECS:      # never overwrite another agent's label (84a was VQ's)
        assert not Path(f'D:/Games/Paldea/temp/vh/vhn-{lab}-spec.json').exists(), lab
    for lab, what, fixes, a, b in SPECS:
        print(clone('82t', lab, f'VY {lab}: 82t + {what}. Expect {a}. Expect {b}. Cliffs/lighting as 82t.',
                    drop=[d for d, _ in fixes], add=[x for _, x in fixes]))
