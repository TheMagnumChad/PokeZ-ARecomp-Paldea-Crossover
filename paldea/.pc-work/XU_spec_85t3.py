"""XU: vhn-85t3 = vhn-85t2 (VY's vy67 template visuals, route tiles) + the ground-truth colliders, tested together:
xu-terrain-col-02/03/04 (route tiles 04_01..05_03 to 2 cm walkable), xu-template-col-02 (lighthouse + the two
non-city Pokemon Centers, part scenes p1_cwr0501/0402/0503 that reference the col layers' refined blocks: mount after
them), xu-npc-heights-05 ek5 part (no battle area: the runner writes its own). On this stack every col layer's ground
scene equals XU_col_rebase.py's rebase (no scenes-only layer needed). Usage: XU_spec_85t3.py (refuses an existing label)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from LEAD_clone_vh import VH, clone  # noqa: E402

if __name__ == '__main__':
    if (VH / 'vhn-85t3-spec.json').exists():
        raise SystemExit('exists; refusing')
    print(clone('85t2', '85t3', 'XU vhn-85t3: vhn-85t2 + xu-terrain-col-02/03/04 + xu-template-col-02 + xu-npc-heights-05 '
                '(ek5 part, no battle area). Same captures as 85t2. Right when: the lighthouse and the Poco Path Pokemon '
                'Center look as in 85t2 (visual) and nothing walks or stands through them; feet on the visible ground '
                'on the route; Nemona on the court paint after the battle. The collider-vs-visual alignment of the '
                'restored structures is settled statically (placement matrix = VY\'s to 2e-4, template inner transforms '
                'identity), so frames only need to show no character inside a wall.',
                add=['xu-terrain-col-02/xu-terrain-col-02.json', 'xu-terrain-col-03/xu-terrain-col-03.json',
                     'xu-terrain-col-04/xu-terrain-col-04.json', 'xu-template-col-02/xu-template-col-02.json',
                     'xu-npc-heights-05/ek5@c87b927395/xu-npc-heights-05-ek5.json']))
