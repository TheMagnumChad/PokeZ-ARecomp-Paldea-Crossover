"""VY: checker table v4 = v3 + vy72-02 (vy72 + stock fountain audio) + vy73 (rebuilds bk0402 on top of vy71's when built). Usage as v2."""
import sys
import VY_layer_collide3  # noqa: F401  (registers v2/v3 entries)
import VY_layer_collide as C
C.BUILT_ON.setdefault('vy72-ambient-fx-poco-02', set()).update({'vy64-far-always', 'vy5-overlay'})
C.BUILT_ON.setdefault('vy73-ambient-fx-towns-01', set()).update({'vy71-mesagoza-templates'})
if __name__ == '__main__':
    sys.exit(1 if any([C.check(a) for a in sys.argv[1:]]) else 0)
