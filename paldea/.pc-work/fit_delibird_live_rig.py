"""Seat the cuff in the native hand's bind pose and skin it as one assembly."""
import json

import numpy as np


def weight_for(data, ids):
    return (np.isin(data['joints'], ids)*data['weights']).sum(axis=1)/65535


def smoothstep(values):
    t = np.clip(values, 0, 1)
    return t*t*(3-2*t)


def surface_under(data, x, z):
    p = data['position'][data['indices'].reshape(-1, 3)].astype(float)
    a, b, c = p.transpose(1, 0, 2)
    ab, ac = b-a, c-a
    divisor = ab[:, 0]*ac[:, 2] - ab[:, 2]*ac[:, 0]
    usable = abs(divisor) > 1e-8
    s, t = np.full(len(a), -1.), np.full(len(a), -1.)
    s[usable] = ((x-a[:, 0])*ac[:, 2]-(z-a[:, 2])*ac[:, 0])[usable]/divisor[usable]
    t[usable] = (ab[:, 0]*(z-a[:, 2])-ab[:, 2]*(x-a[:, 0]))[usable]/divisor[usable]
    match = (s >= -1e-5) & (t >= -1e-5) & (s+t <= 1+1e-5)
    assert match.any(), 'The carrying hand must cross the cuff attachment ray'
    heights = a[:, 1] + ab[:, 1]*s + ac[:, 1]*t
    return float(heights[match].min())


def blend_bone(data, amount, bone):
    index = np.flatnonzero(amount > 0)
    rows = data['joints'][index]
    weights = data['weights'][index].astype(np.float64)/65535
    weights *= 1-amount[index, None]
    rows = np.column_stack((rows, np.full(len(index), bone, np.uint8)))
    weights = np.column_stack((weights, amount[index]))
    weights[:, 4] += (weights[:, :4]*(rows[:, :4] == bone)).sum(axis=1)
    weights[:, :4] *= rows[:, :4] != bone
    order = np.argsort(-weights, axis=1, kind='stable')[:, :4]
    weights = np.take_along_axis(weights, order, axis=1)
    weights /= weights.sum(axis=1, keepdims=True)
    scaled = np.rint(weights*65535).astype('<u2')
    scaled[:, 0] = 65535-scaled[:, 1:].sum(axis=1)
    data['weights'][index] = scaled
    data['joints'][index] = np.take_along_axis(rows, order, axis=1)
    assert np.all(data['weights'].sum(axis=1) == 65535)


def export_fitted(source, destination, rig_meta, grip_report):
    skin = {row['name']: row['skin_id'] for row in rig_meta['bones']}
    hand, jaw = skin['left_hand'], skin['jaw']
    assert (hand, jaw) == (84, 68)
    old_grip = np.array(grip_report['native_sack_restore']['fixed_flipper_grip_world'])
    old_grip = old_grip[[0, 2, 1]] * (1, 1, -1)
    destination.mkdir()
    export = json.loads((source/'meshes.json').read_text())
    distances = []
    for lod in export['lods']:
        data = {m['name']: dict(np.load(source/m['file'])) for m in lod['meshes']}
        face, = [d for name, d in data.items() if '_face_mesh' in name]
        arm, = [d for name, d in data.items() if '_body_mesh' in name]
        sack, = [d for name, d in data.items() if '_tail_mesh' in name]

        # Raise the outer edge of the lower beak without pinning the jaw shut.
        influence = weight_for(face, [jaw])
        beak = face['position']
        tip = smoothstep((beak[:, 2]-.182)/.059)
        beak[:, 1] += .012*tip*influence
        beak[:, 2] -= .007*tip*influence

        p = arm['position']
        carrying_side = weight_for(arm, [skin[name] for name in ('left_arm_01', 'left_arm_02', 'left_hand')])
        p[:, 0] += .105*np.maximum(p[:, 0]-.19, 0)*carrying_side
        x, z = .426, 0.
        target_grip = np.array([x, surface_under(arm, x, z)-.001, z])

        row, = [m for m in lod['meshes'] if '_tail_mesh' in m['name']]
        p = sack['position']
        follow = smoothstep((p[:, 2]+.155)/.195)
        # The ornaments sit on the same gathered cuff, including the external cord.
        for part in row['parts']:
            if part['material'] in ('mega_ribbon', 'mega_gold', 'mega_ink'):
                ids = sack['indices'][part['start']:part['start']+part['count']]
                follow[ids] = 1
        contact = np.linalg.norm(p-old_grip, axis=1) < .033
        follow[contact] = 1
        p += (target_grip-old_grip)*follow[:, None]
        # The enlarged load follows the torso as a unit. Only the neck follows the grip.
        base = smoothstep((.19-p[:, 1])/.15)*(1-follow)
        p[:, 1] += .042*base
        load_bone = skin['waist']
        sack['joints'].fill(load_bone)
        sack['weights'].fill(0)
        sack['weights'][:, 0] = 65535
        blend_bone(sack, follow, hand)
        assert np.all(weight_for(sack, [hand])[follow == 1] == 1)
        assert np.all(follow[p[:, 2] < -.2] == 0)
        assert np.all(weight_for(sack, [load_bone])[p[:, 2] < -.2] == 1)
        min_load_y = float(p[p[:, 2] < -.2, 1].min())
        assert .005 < min_load_y < .04
        distances.append(dict(lod=lod['lod'], grip_target_m=target_grip.tolist(),
                              grip_clearance_m=.001, load_min_bind_y_m=min_load_y, load_bone='waist',
                              rigid_hand_vertices=int(np.sum(follow == 1))))
        for mesh in lod['meshes']:
            np.savez(destination/mesh['file'], **data[mesh['name']])
    export['live_hand_attachment'] = distances
    (destination/'meshes.json').write_text(json.dumps(export, indent=2)+'\n')
    return export
