"""Audit raw door geometry and independent SV transition positions without mounting."""
import csv
from math import hypot
from pathlib import Path
import struct

import DU_interiors as d
import VY_templates as vy
import W4T_fbw as mesh
import XU_ground as xu

TMP = Path('D:/Games/Paldea/temp')
OUT = TMP / 'xb'
MATERIAL = 'objects_un_t02house01_door01'


def geometry():
    path = next(p for p in d.scene_hashes() if p.endswith('/town_t02_field_streaming_m_0.trscn'))
    for i, node in enumerate(d.parsed(path)['objects']):
        name = d.towns.root_name(node)
        if not name.startswith('ins_clod_far000_objects_un_t02house'):
            continue
        xyz, yaw = d.pose(path, (i,))
        assert yaw == 0
        mdl, = vy.models(node)
        trmsh = mdl.removesuffix('.trmdl') + '.trmsh'
        schema = mesh.read_trmsh(d.source.resolve([trmsh])[trmsh][1])
        buf = trmsh.rsplit('/', 1)[0] + '/' + schema['bufferFilePath']
        buffers = mesh.read_trmbf(d.source.resolve([buf])[buf][1])
        for shape, bank in zip(schema['meshes'], buffers, strict=True):
            for count, offset, material, declaration in shape['parts']:
                if material != MATERIAL:
                    continue
                index, = bank['index']
                vertex, = bank['vertex']
                decl = shape['decl'][declaration]
                stride = decl[-1][1]
                assert decl[0] == (0, 1, 0, 51, 0) and shape['IndexType'] == 1
                ids = set(struct.unpack_from(f'<{count}H', index, offset * 2))
                points = {tuple(a + b for a, b in zip(xyz, struct.unpack_from('<3f', vertex, j * stride)))
                          for j in ids}
                # Keep nearby door surfaces together despite split vertices at material seams.
                while points:
                    component = [min(points)]
                    points.remove(component[0])
                    for x, y, z in component:
                        nearby = {p for p in points if hypot(x - p[0], z - p[2]) < 1.6}
                        component.extend(sorted(nearby))
                        points -= nearby
                    mins = tuple(min(p[k] for p in component) for k in range(3))
                    maxs = tuple(max(p[k] for p in component) for k in range(3))
                    center = ((mins[0] + maxs[0]) / 2, mins[1], (mins[2] + maxs[2]) / 2)
                    yield name, center, mins, maxs


def output():
    spawns = list(csv.DictReader((TMP / 'xt/city2-t02.tsv').open(encoding='utf-8-sig'), delimiter='\t'))
    with (OUT / 'los-platos-geometry-xb5.tsv').open('x', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream, delimiter='\t')
        writer.writerow(['candidate', 'source_placement', 'door_mesh_bottom_center', 'bounds_min', 'bounds_max',
                         'XU_height_at_mesh_center', 'XU_status', 'nearest_XT_spawn_xz_m', 'confidence'])
        for i, (name, xyz, lo, hi) in enumerate(geometry(), 1):
            x, y, z = xyz
            ground, status = xu.snap(x, z, y)
            distance = min(hypot(x - float(row['x']), z - float(row['z'])) for row in spawns)
            writer.writerow([f'visual-{i:02}', name, xyz, lo, hi, ground, status, round(distance, 2),
                             'Visual material geometry only; room ID, outside normal and footprint clearance unproven'])


if __name__ == '__main__':
    output()
