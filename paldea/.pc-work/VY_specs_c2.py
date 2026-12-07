"""VY: terrain proof runs rebased on host za-mh-75 + pc6g (clones of VQ's vhn-90p: base vhn-g-fc7562ebc9, render thread ON).
  85c2 = 90p + vy17 opaque cliffs + vy13 env + vy54/vy56 tile ground (vy27/vy32 soft blend, one mesh per pair, 8-bit colour)
         + vy28 sea floor + vy48 Mesagoza once + vy33 LOD + vy58 (vy53 placeholders + vy55 dedupe, vy17/vy31 re-applied)
  86c2 = same, but vy30 ocean vertex colour instead of vy28, + vy29 court paint + vy31 glass
Captures add 8900 (seaward: far sea one tile out, horizon landmass), 9500/10200 (horizon), 15700 (sawtooth behind Nemona).
"""
import json
from pathlib import Path

from LEAD_clone_vh import clone

BASE = ['vy17-opaque/vy17-opaque.json', 'vy13-overlay/vq-vy13-variants.json|env', 'vy54-ground-tile/vy54-ground-tile.json',
        'vy56-ground-c8/vy56-ground-c8.json']
TAIL = ['vy48-mesagoza-once/vy48-mesagoza-once.json', 'vy33-lod/vy33-lod.json', 'vy58-mat-compose/vy58-mat-compose.json']
SPECS = [('85c2', BASE + ['vy28-sea/vy28-sea.json'] + TAIL,
          'f15700: one soft grass/sand fade behind Nemona, no teeth; f08900: sea blue-teal to the horizon over the floor, '
          'no grey slab/pale strip, stacks in coloured water; f09500/f10200: horizon landmass as before (not targeted: '
          'report what it is); cliffs brown/opaque, lighting as vy13'),
         ('86c2', BASE + ['vy30-ocean/vy30-ocean.json', 'vy29-court/vy29-court.json', 'vy31-glass/vy31-glass.json'] + TAIL,
          'as 85c2 for the ground; f08900: sea tinted by vertex G=0 (no floor), no line at the tile edge; court paint '
          'crisp (f12400/f15700 lower right); stained glass not glowing')]
FRAMES = [8900, 9500, 10200, 15700]

if __name__ == '__main__':
    for lab, *_ in SPECS:
        assert not Path(f'D:/Games/Paldea/temp/vh/vhn-{lab}-spec.json').exists(), lab
    for lab, add, exp in SPECS:
        spec = clone('90p', lab, f'VY {lab}: terrain proof on za-mh-75 + pc6g (render thread on). Expect: {exp}.', add=add)
        s = json.loads(Path(spec).read_text())
        for plan in {s['command'][-1], s['command'][-1].replace('/snap-fc7562ebc9/', '/')}:
            p = Path(plan)
            if p.exists():
                d = json.loads(p.read_text())
                d['capture_frames'] = sorted(set(d.get('capture_frames', [])) | set(FRAMES))
                p.write_text(json.dumps(d))
        print(spec)
