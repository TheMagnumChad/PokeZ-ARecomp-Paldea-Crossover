"""Check Synchro attack telemetry from an in-memory log."""
from math import dist, hypot
import re


def body_samples(log):
    number = r'(-?\d+\.\d+)'
    xyz = ','.join([number] * 3)
    samples = {}
    for frame, role, handle, *coords in re.findall(
            rf'^\[synchro-body\] f(\d+) (controlled|trainer|slot) handle=([0-9a-f]+) p={xyz} m={xyz}$',
            log, re.M):
        values = tuple(float(value) for value in coords)
        if dist(values[:3], values[3:]) > 0.01:
            continue
        samples.setdefault(int(frame), {})[role] = (handle, values[3:])
    return {frame: row for frame, row in samples.items()
            if row.keys() == {'controlled', 'slot', 'trainer'} and row['controlled'] == row['slot']}


def sample_at(samples, frame, lookback=12):
    return samples.get(max((value for value in samples if frame - lookback <= value <= frame), default=-1), {})


def check_imported_attack(log, case, dash):
    hits = [(int(frame), int(points)) for frame, points in re.findall(
        r'^\[synchro-preview\] f(\d+) wild damage=(\d+)\b', log, re.M)]
    if not any(3670 < frame < 3810 and points > 1 for frame, points in hits):
        raise ValueError(f'Expected an imported move to connect in {case}.')
    if dash:
        accepted = re.findall(r'^\[dash-accepted\] f(\d+) xyz=(-?[\d.]+),-?[\d.]+,(-?[\d.]+)$', log, re.M)
        if not any(3670 < int(frame) < 3730 and hypot(float(dx), float(dz)) > 0.5 for frame, dx, dz in accepted):
            raise ValueError(f'Expected forward dash displacement in {case}.')
    if case == '906l':
        row = sample_at(body_samples(log), 3670)
        if not row or dist(row['trainer'][1], row['controlled'][1]) < 80:
            raise ValueError('Expected the imported ranged move to start far from the trainer.')
