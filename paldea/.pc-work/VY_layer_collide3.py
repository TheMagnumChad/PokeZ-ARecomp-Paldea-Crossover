"""VY: checker table v3 = v2 + vy71/vy72 (both rebuild an always-loaded bk on top of vy64 / vy5 res). Usage as v2."""
import sys
import VY_layer_collide2  # noqa: F401  (registers v2 entries)
import VY_layer_collide as C
C.BUILT_ON.setdefault('vy72-ambient-fx-poco', set()).update({'vy64-far-always', 'vy5-overlay'})
C.BUILT_ON.setdefault('vy71-mesagoza-templates', set()).update({'vy64-far-always', 'vy5-overlay'})
if __name__ == '__main__':
    sys.exit(1 if any([C.check(a) for a in sys.argv[1:]]) else 0)
