"""XU: VY_layer_collide2 + XU's reviewed supersedes (VY's files unchanged). Each col layer's ground scenes are the
winning scene of the stack minus the replaced chunks (proved per stack by `XU_col_rebase.py --check`: identical on
85c2/86c2/85g2/85t2/90xt3/91xs1); xu-template-col-02's part scenes extend the col layers' (same refined blocks).
Usage: XU_layer_collide.py SPEC.json [...]"""
import sys
import VY_layer_collide2  # noqa: F401  (registers VY's reviewed entries, does not run without __main__)
import VY_layer_collide as C

C.BUILT_ON.update({
    'xu-terrain-col-02': {'vy-overlay', 'vy48-mesagoza-once'},
    'xu-terrain-col-03': {'vy-overlay', 'vy48-mesagoza-once'},
    'xu-terrain-col-04': {'vy-overlay', 'vy48-mesagoza-once'},
    'xu-template-col-01': {'xu-terrain-col-02'},
    'xu-template-col-02': {'xu-terrain-col-02', 'xu-terrain-col-03', 'xu-terrain-col-04'},
    'xu-world-col-03': {'xu-terrain-col-02', 'xu-terrain-col-03', 'xu-terrain-col-04'},   # part scenes extend the col layers'
})

if __name__ == '__main__':
    sys.exit(1 if any([C.check(a) for a in sys.argv[1:]]) else 0)
