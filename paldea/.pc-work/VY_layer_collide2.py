"""VY: VY_layer_collide with the reviewed XN / memory-profile entries added (VY_layer_collide.py itself unchanged).
xn-glint-01 over xn-hair-01 is a REAL loss and stays flagged. Usage: VY_layer_collide2.py SPEC.json [...]"""
import sys
import VY_layer_collide as C

C.BUILT_ON.update({
    'xn-chars-all-01': {'vy16-pg-02'}, 'xn-chars-all-02': {'vy16-pg-02'}, 'xn-chars-all-03': {'vy16-pg-02'},
    'xn-haircard-a': {'xn-chars-all-01', 'xn-chars-all-03'}, 'xn-haircard-b': {'xn-chars-all-01', 'xn-chars-all-03'},
    'xn-hair-01': {'xn-face-04'}, 'xn-eyes-pg02': {'vy16-pg-02'},
    'vy26-lift': {'wh-overlay'},                      # a full memory profile replacing another (intended)
})
for later, earlier in [('vy62-mat-route', {'vy17-opaque', 'vy31-glass', 'vy53-placeholder', 'vy55-tex-dedupe', 'vy50-shadow-proxy', 'vy58-mat-compose'}),
                       ('vy61-lod-route', {'vy33-lod'}), ('vy64-far-always', {'vy5-overlay'}),
                       ('vy66-shadow-detail', {'vy58-mat-compose', 'vy62-mat-route', 'vy53-placeholder', 'vy55-tex-dedupe', 'vy50-shadow-proxy'})]:
    C.BUILT_ON.setdefault(later, set()).update(earlier)

if __name__ == '__main__':
    sys.exit(1 if any([C.check(a) for a in sys.argv[1:]]) else 0)
