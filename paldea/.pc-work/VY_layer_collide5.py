"""VY: checker table v5 = v4 + the -02 revisions (same build-on rules as their originals): vy58-mat-compose-02
(missing bindings restored), vy74-signposts-route-02 / vy76-plan-ruins-route-02 (VY_part_build: model closure +
colliders), vy76-03 / vy64-02 (VY_ref_complete: SV *_col.trcol added), vy62-mat-route-02 (VY_mat_fix). Usage as v2."""
import sys
import VY_layer_collide4  # noqa: F401  (registers v2..v4 entries)
import VY_layer_collide as C
for new, old in (('vy58-mat-compose-02', 'vy58-mat-compose'), ('vy74-signposts-route-02', 'vy74-signposts-route'),
                 ('vy76-plan-ruins-route-02', 'vy76-plan-ruins-route'), ('vy76-plan-ruins-route-03', 'vy76-plan-ruins-route'),
                 ('vy62-mat-route-02', 'vy62-mat-route'), ('vy64-far-always-02', 'vy64-far-always'),
                 ('vy66-shadow-detail-02', 'vy66-shadow-detail'), ('vy58-mat-compose-03', 'vy58-mat-compose'),
                 ('vy46-budget-02', 'vy46-budget'), ('vy87-ground-pairfix', 'vy85-ground-store-tile'), ('vy87-ground-pairfix-02', 'vy85-ground-store-tile'), ('vy88-ground-pinwheel', 'vy85-ground-store-tile')):
    C.BUILT_ON.setdefault(new, set()).update(C.BUILT_ON.get(old, set()))
    for k, v in list(C.BUILT_ON.items()):
        if old in v:
            v.add(new)
C.BUILT_ON.setdefault('vy89-sea-resident', set()).update({'vy84-sea-hfog', 'vy28-sea'})   # built on their files (VY_sea_resident.py)
C.BUILT_ON.setdefault('vy90-res-col-vwr', set()).update({'vy5-overlay', 'vy-overlay', 'vy11-res-col'})   # VY_res_vwr.py: vy11 col + p1_vwr resident
C.BUILT_ON.setdefault('vy88-ground-pinwheel-03', set()).update(C.BUILT_ON.get('vy85-ground-store-tile', set()))
for _v in C.BUILT_ON.values():
    if 'vy85-ground-store-tile' in _v: _v.add('vy88-ground-pinwheel-03')
if __name__ == '__main__':
    sys.exit(1 if any([C.check(a) for a in sys.argv[1:]]) else 0)
