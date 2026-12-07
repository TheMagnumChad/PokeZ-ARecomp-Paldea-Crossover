"""VY: travel arms. The current teaser plans never see a signpost, a ruin arch or a waterfall, so these specs land the
player at the nearest fly-point landing from helper XG (private/xg-travel-all-05 runtime_arrival_xyz), then walk to
face the target with scripted stick inputs derived from the positions. Every spec is 85x4 (vy74-77 mounted) with only
the landing, the inputs after the travel menu, and the captures changed.
  vhn-85x5   Los Platos (East) Center (approved) -> signpost guideboard01_area01_1 (2432.49, 73.22, -1204.96), 96 m
  vhn-85x6   Poco Path Lighthouse                -> waterfall field_waterfall_00_00 (2582.3, 56.8, -1001.6), 82 m
  vhn-85x5r  Grasswither Shrine (NOT yet approved) -> ruin arch area01_plan_ruin01_arch_l02 (3004.6, 51.6, -872.3), 112 m
             (the ruin nearest Los Platos/Poco Path landings; Los Platos East is 466 m, the lighthouse 426 m away)
Inference (not measured on these landings):
  - The arrival camera looks along -z (JX_jm_cast_qa, NS_house convention), so STICK_UP = -z, STICK_RIGHT = +x.
  - The camera does not swing between legs. Legs are axis-aligned, with the target's axis last so the player ends facing it.
  - Walk speed 4.5 m/s (HR_followers measurement) at 60 input frames/s = 0.075 m per frame. Captures every ~150 frames
    along the walk show any under- or overshoot.
  - Arrival is complete by f8900, as in the teaser (travel confirm f3010; first court capture f8900). Walking starts at f9000.
Usage: VY_specs85x5.py   (refuses existing labels)
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from LEAD_clone_vh import VH, clone  # noqa: E402

M_PER_FRAME = 4.5 / 60
START = 9000
STOP_SHORT = 7.0          # metres short of the target, so it fills the frame ahead of the player
ARMS = {
    '85x5': ('Los Platos (East)', [2474.466, 59.51, -1119.175], 'signpost guideboard01_area01_1', [2432.49, 73.22, -1204.96], 'xz'),
    '85x6': ('Poco Path Lighthouse', [2581.325, 78.994, -920.010], 'waterfall field_waterfall_00_00', [2582.3, 56.8, -1001.6], 'xz'),
    '85x5r': ('Grasswither Shrine', [3112.610, 51.565, -902.920], 'ruin arch area01_plan_ruin01_arch_l02', [3004.6, 51.6, -872.3], 'zx'),
}


def legs(land, target, order):
    """Axis-aligned legs; the last leg is on the target's axis and stops STOP_SHORT before it."""
    d = {'x': target[0] - land[0], 'z': target[2] - land[2]}
    out = []
    for i, ax in enumerate(order):
        m = abs(d[ax]) - (STOP_SHORT if i == len(order) - 1 else 0)
        if m < 1.5:
            continue
        key = {('x', 1): 'STICK_RIGHT', ('x', -1): 'STICK_LEFT', ('z', 1): 'STICK_DOWN', ('z', -1): 'STICK_UP'}[ax, 1 if d[ax] > 0 else -1]
        out.append((key, round(m / M_PER_FRAME), round(m, 1)))
    return out


def plan_inputs(old, walk):
    keep = [k for k in old.split(',') if int(k.split(':')[0]) <= 3010]     # opening + travel menu, unchanged
    f, moves, caps = START, [], [8900]
    for key, n, _ in walk:
        moves.append(f'{f}:{key}:{n}')
        caps += list(range(f + 150, f + n, 150 if n < 1200 else 300))
        f += n + 30
    caps += [f + 30, f + 120]
    return ','.join(keep + moves), sorted(set(caps))[:18], f + 300


def make(dst, purpose_extra=''):
    if (VH / f'vhn-{dst}-spec.json').exists():
        raise SystemExit(f'vhn-{dst} exists; refusing')
    where, land, what, target, order = ARMS[dst]
    walk = legs(land, target, order)
    desc = ' then '.join(f'{k} {n} frames ({m} m)' for k, n, m in walk)
    purpose = (f'VY vhn-{dst}: 85x4 travel arm. Land at {where} {land} (XG xg-travel-all-05), walk to face the {what} '
               f'{target}: {desc}, from f{START}. Expect the {what} ahead of the player in the last two captures, built by '
               f'vy74-77 (no collision on signposts: the player may pass through). Inference: arrival camera looks -z, '
               f'4.5 m/s walk, camera does not swing.{purpose_extra}')
    out = clone('85x4', dst, purpose)
    s = json.loads(Path(out).read_text()); pp = Path(s['command'][-1]); plan = json.loads(pp.read_text())
    plan['w6c_ingredient']['travel_position'] = land
    plan['input'], plan['capture_frames'], plan['stop_frame'] = plan_inputs(plan['input'], walk)
    pp.write_text(json.dumps(plan))
    return out, desc, plan['capture_frames'], plan['stop_frame']


if __name__ == '__main__':
    for d, extra in (('85x5', ''), ('85x6', ''),
                     ('85x5r', ' HOLD: the Grasswither Shrine landing is not approved yet (XG audit: terrain collider p1c0601_terrain0043).')):
        print(make(d, extra))
