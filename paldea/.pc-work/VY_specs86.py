"""VY round 86 (cloned from vhn-85c = 82t + vy27-blend + vy28-sea):
  86a: + vy29-court (court paint redrawn crisp at 4096) + vy31-glass (stained glass 4.0 -> 0.5 emission)
  86b: vy28-sea floor removed + vy30-ocean (G = 0 on every sea01_water01 vertex): tests the no-tint cause directly
  86c: 86a + 86b together
"""
from pathlib import Path

from LEAD_clone_vh import clone

COURT, GLASS, OCEAN = 'vy29-court/vy29-court.json', 'vy31-glass/vy31-glass.json', 'vy30-ocean/vy30-ocean.json'
C = ('court (frame_12400, 12700, 15700 lower right): paint lines and the centre pattern have sharp smooth edges, no '
     'steps or soft halos, at the same places and colours; cliff-top house stained glass (12400 top) no longer glows')
O = ('sea (frame_08900, 12700 behind the player): water past the old teal band stays teal/blue to the horizon with no '
     'line where the tile water ends; stacks stand in coloured water. If it shows the sky/pale again, G is not the '
     'cause (85c floor route stays)')
SAME_C, SAME_O = 'court/glass as 85c', 'sea as 82f (no floor): pale past the tile water'
SPECS = [('86a', [], [COURT, GLASS], f'{C}; sea as 85c'),
         ('86b', ['vy28-sea'], [OCEAN], f'{O}; {SAME_C}'),
         ('86c', ['vy28-sea'], [COURT, GLASS, OCEAN], f'{C}; {O}')]

if __name__ == '__main__':
    for lab, *_ in SPECS:
        assert not Path(f'D:/Games/Paldea/temp/vh/vhn-{lab}-spec.json').exists(), lab
    for lab, drop, add, exp in SPECS:
        print(clone('85c', lab, f'VY {lab}: 85c {"- " + ", ".join(drop) + " " if drop else ""}+ {", ".join(a.split("/")[0] for a in add)}. '
                    f'Expect: {exp}. Ground blend as 85c.', drop=drop, add=add))
