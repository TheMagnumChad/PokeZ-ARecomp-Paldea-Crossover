"""XU: vhn-91xs1 = vhn-90h (teaser on za-mh-75) + xu-terrain-col-02 (after vy-overlay: replaces VY's p1_g0401/0501
ground scenes) + xu-stance-ground-02 (Nemona's court-centre pose 27.405 -> 27.49 in the ek5 spawner scene, transform
rows and the battle area; 90h's overlay battle area has the same sha as ground-02's source). heights-03 is NOT used:
its ek5 part carries the store battle area, which would override the runner's own. Usage: XU_spec_stance_combo.py"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from LEAD_clone_vh import VH, clone  # noqa: E402

if __name__ == '__main__':
    dst = '91xs1'
    if (VH / f'vhn-{dst}-spec.json').exists():
        raise SystemExit('exists; refusing')
    print(clone('90h', dst, 'XU vhn-91xs1: vhn-90h + xu-terrain-col-02 (court tiles 04_01/05_01 colliders within 2 cm on '
                'walkable ground) + xu-stance-ground-02 (Nemona spawn/battle position on the court paint 27.49, was the '
                'sand 27.405 = 8.5 cm under). Same captures as 90h. Right when: after the battle (f16000+) her soles sit on '
                'the paint, shoes whole; the player on the court unchanged; walking on the grass/sand slopes: feet on the '
                'visible ground. If her heels still lift with the soles on the paint, that half is foot IK (see 87xs1).',
                add=['xu-terrain-col-02/xu-terrain-col-02.json', 'xu-stance-ground-02/xu-stance-ground-02.json']))
