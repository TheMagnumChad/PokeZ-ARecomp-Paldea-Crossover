"""XN round 39: proof route for xn-hour3-cortondo-02 (receptionist inside the Cortondo gym room). New file; a twin of
XB_replay_round2's xb-cort-gym-a01 (same candidate layers, doorway start and inputs), whose per-run overlay also
writes this layer's p1_dg01 files: room root patched from the candidate group's root (the one this run loads), the
NPC tables built on the run's effective tables (candidate group first, then the proven build), the xnc1 bank and the
W24 tr0920 pack. The gym stack is not part of this route: the receptionist here is the layer's own actor/talk.
    XN_cort_gym_replay.py --check CONTROL   static: XB composition check + this overlay built in memory
    XN_cort_gym_replay.py CONTROL           lead slot (VP_TEST_HOST za-mh-69, as XB)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import XB_replay_round2 as XB  # noqa: E402
import XN_hour3_cortondo2 as Y  # noqa: E402

XB_OVERLAY = XB.overlay


def readers():
    import VX_candidates as C
    import VX_shared_build as VX
    group = XB.group(XB.LAYERS) / 'romfs'
    lazy = C.LazyProven(json.loads((VX.ROOT / 'current.json').read_text(encoding='utf-8')))

    def base(rel):
        if (group / rel).is_file():
            return (group / rel).read_bytes()
        hit = lazy.get(rel)
        if hit is None:
            import W6C_build as w
            return (w.ZA / rel).read_bytes()
        return Path(hit[1]).read_bytes()
    return base, (lambda rel: (group / rel).read_bytes())


def layer_files():
    base, root = readers()
    out = Y.files(base, root)
    out.update({rel: p.read_bytes() for rel, p in Y.pack_files().items()})
    return out


def overlay(value, romfs):
    value = XB_OVERLAY(value, romfs)
    for rel, body in layer_files().items():
        dest = Path(romfs) / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as stream:
            stream.write(body)
    return value


def setup(path):
    plan = XB.ce.read_json(path)
    XB.ROOMS.setdefault(plan['label'], ('a_t03_g01', 'p1_dg01'))
    XB.SOURCE, XB.ROOM = XB.ROOMS[plan['label']]
    XB.overlay = overlay
    return plan


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--check'] and len(a) == 2:
        plan = setup(Path(a[1]))
        XB.check(plan)
        out = layer_files()
        print(json.dumps({'xb_check': 'passed', 'layer_files': len(out), 'room': XB.ROOM,
                          'root_patched': sum(r.endswith('p1_dg01.trscn') or r.endswith('p1_dg01_0.trscn') for r in out)}))
    elif len(a) == 1:
        setup(Path(a[0]))
        raise SystemExit(XB.run(Path(a[0])))
    else:
        raise SystemExit(__doc__)
