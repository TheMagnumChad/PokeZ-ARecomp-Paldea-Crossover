"""W4V (Claude child, W4 visuals): slot-job and run specs for the visual layers (JSON only, no game).

Groups:
  ground  4 one-tile ground-colour bisect runs (after the W4V_ground --stage slot job)
  wrld    Paldea with layers lod,water,clod,detail: Poco shoreline at day, a lake, horizon with clods,
          the Poco path junction again (grass clutter / cliffs / colour), all after the dawn reload
  dlc     Kitakami horizon (clods + Oni Mountain water) and the Terarium sea entry
  grass   Poco meadow close-up on p1_wrlv with the grass layer (W4V_grass)
  grassdlc Kitakami field (Mossui) and Terarium close-ups on p1_dk1v / p1_db2v
Start points are computed from the heightfield and Violet's water (all grounded above the water surface).
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W4V_layers as L

BOOT = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10'
D = 9000                      # after the stock dawn reload of save lumiose-open-01 (W4_streamed_world.DAY_AFTER)
QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')


def view_control(walk=True):
    """8 x 45 deg yaw in daylight (no pitch: the default camera frames the horizon), then a short walk out and back."""
    keys = BOOT + ''.join(f',{D + k * 360}:RSTICK_RIGHT:90' for k in range(8))
    caps = [2780, 4220, D - 200, *(D + 150 + k * 360 for k in range(8))]
    stop = D + 3000
    if walk:
        keys += f',{D + 2950}:STICK_UP:420,{D + 3500}:RSTICK_RIGHT:360,{D + 3950}:STICK_UP:420'
        caps += [D + 3150, D + 3400, D + 3900, D + 4150, D + 4400]
        stop = D + 4600
    assert len(caps) <= 18 and stop <= 17200 and max(caps) < stop
    return keys, caps, stop


# ------------------------------------------------------------------ start points (Paldea)

def heights_at(tile):
    from W4_area_import import read_tile, tile_origin
    from W4_lod import heights
    info, words = read_tile(tile)
    ox, oz = (float(v) for v in tile_origin(tile, info['row_bounds_x'], info.get('bounds_z')))
    return heights(words, info['width']), ox, oz, (info['width'] - 1) / 500.0


def shore_point(tile='05_01', sea=27.0, near=(2750.0, -750.0)):
    """Dry, flat beach texel 1.5-5 units above the sea, 8-25 units from the waterline, nearest `near`."""
    import numpy as np
    h, ox, oz, s = heights_at(tile)
    wet = h < sea
    dist = np.full(h.shape, np.inf)                                  # distance to water by 8-neighbour dilation
    dist[wet] = 0
    front = wet.copy()
    for step in range(1, 32):
        grown = front.copy()
        grown[1:] |= front[:-1]; grown[:-1] |= front[1:]; grown[:, 1:] |= front[:, :-1]; grown[:, :-1] |= front[:, 1:]
        new = grown & ~front
        dist[new] = step / s
        front = grown
    gy, gx = np.gradient(h, 1 / s)
    slope = np.hypot(gx, gy)
    ok = (h > sea + 1.5) & (h < sea + 5) & (dist > 8) & (dist < 25) & (slope < 0.2)
    r, c = np.nonzero(ok)
    x, z = ox + c / s, oz + r / s
    k = int(np.argmin((x - near[0]) ** 2 + (z - near[1]) ** 2))
    return (round(float(x[k]), 2), round(float(h[r[k], c[k]]) + 1.5, 3), round(float(z[k]), 2))


def lake_point():
    """A dry point 10-20 units outside the largest Paldea lake (Violet lake01/lake02 surfaces)."""
    import numpy as np
    from collections import defaultdict
    import W4V_water as Wt
    split = Wt.split_by_tile('p1_wrld')
    area = defaultdict(float)
    cent = defaultdict(lambda: np.zeros(3))
    for tile, groups in split.items():
        if tile == 'ocean':
            continue
        for (si, hi, mat), tris in groups.items():
            if 'lake' not in mat:
                continue
            shape = Wt.mesh(Wt.sources('p1_wrld')[si]['model'])['shapes'][hi]
            px = Wt.pos_col(shape)
            for t in tris:
                p = np.array([v[px:px + 3] for v in t])
                a = 0.5 * np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0]))
                area[tile] += a
                cent[tile] += a * p.mean(0)
    tile = max(area, key=area.get)
    c = cent[tile] / area[tile]
    h, ox, oz, s = heights_at(tile)
    surface = c[1]
    for ang in np.linspace(0, 2 * np.pi, 16, endpoint=False):
        for r in range(5, 250, 2):
            x, z = c[0] + r * np.cos(ang), c[2] + r * np.sin(ang)
            cc, rr = int(round((x - ox) * s)), int(round((z - oz) * s))
            if not (0 <= cc < h.shape[1] and 0 <= rr < h.shape[0]):
                break
            if h[rr, cc] > surface + 0.5:
                x2, z2 = c[0] + (r + 15) * np.cos(ang), c[2] + (r + 15) * np.sin(ang)
                c2, r2 = int(round((x2 - ox) * s)), int(round((z2 - oz) * s))
                if 0 <= c2 < h.shape[1] and 0 <= r2 < h.shape[0] and h[r2, c2] > surface + 0.5:
                    return tile, (round(float(x2), 2), round(float(h[r2, c2]) + 1.5, 3), round(float(z2), 2)), round(float(surface), 2)
                break
    raise ValueError('no dry lake shore found')


# ------------------------------------------------------------------ writers

def run_spec(label, purpose, area, pos, keys, caps, stop, timeout):
    if len(label) > 32 or (QA / label).exists():
        raise ValueError(f'QA label too long or used: {label}')
    control = {'label': label, 'stop_frame': stop, 'capture_frames': caps, 'input': keys, 'trace_reads': True,
               'supplied_save_seed': 'lumiose-open-01', 'w4_area_ingredient': {'area': area, 'travel_position': list(pos)}}
    plan = HERE / f'unified-za-{label}.json'
    spec = HERE / f'unified-za-{label}-spec.json'
    plan.write_text(json.dumps(control, indent=2) + '\n')
    spec.write_text(json.dumps({'label': f'paldea-unified-za-{label}', 'purpose': purpose, 'cwd': HERE.as_posix(),
                                'timeout_seconds': timeout,
                                'command': [L.PY, '-B', (HERE / 'run_w4_lead_qa.py').as_posix(), plan.as_posix()]},
                               indent=2) + '\n')
    return spec.name


def slot_spec(label, purpose, args, timeout=3600):
    spec = HERE / f'unified-za-{label}-spec.json'
    spec.write_text(json.dumps({'label': f'paldea-unified-za-{label}', 'purpose': purpose, 'cwd': HERE.as_posix(),
                                'timeout_seconds': timeout,
                                'command': [L.PY, '-B', *[(HERE / a).as_posix() if a.endswith('.py') else a for a in args]]},
                               indent=2) + '\n')
    return spec.name


def write(groups=('wrld',), ground_variants=None):
    """Run specs. Layered runs mount the COMPOSED areas (p1_wrlv / p1_dlv1 / p1_dlv2, W4V_layers.compose); the
    sealed base areas are never modified. Labels are fresh (round b, 2026-11-30)."""
    out = []
    if 'ground' in groups:
        import W4V_ground as G
        from W4_streamed_world import ground_point, POCO_GROUND
        pos = ground_point(*POCO_GROUND)
        keys = BOOT + f',{D}:RSTICK_RIGHT:90,{D + 400}:RSTICK_RIGHT:90,{D + 800}:STICK_UP:120'
        caps = [2780, 4220, D - 200, D + 60, D + 300, D + 700, D + 1100, D + 1400]
        want = set(ground_variants if ground_variants is not None else G.ROUND2)
        for area, label, variant, why in G.VARIANTS:
            if variant not in want:
                continue
            out.append(run_spec(label, f'W4V ground-colour bisect round 2 at the Poco junction {pos}: {why}. Compare f{D + 60} '
                                'with w4v-gnd-ctl-a01 f9060 (same spot and camera): report the lit grass RGB and the shadowed '
                                "slope RGB (grey: does grey stay grey? za_alb: is Z-A's own ground albedo also teal here?)",
                                area, pos, keys, caps, D + 1600, 1200))
    if 'wrld' in groups:
        area = L.COMPOSED['p1_wrld']
        keys, caps, stop = view_control(True)
        shore = shore_point()
        out.append(run_spec('w4v-poco-shore-b01', f'Paldea composed {area} (p1_wrld + W4V lod/water/clod/detail/wmat; p1_wrld '
                            f'itself untouched): Poco beach {shore} (1.5-5 above the sea at y 27, 8-25 from the waterline) in '
                            'daylight: SV sea surface (turquoise, depth-faded shallows, white surf, waves), no dry seabed, no '
                            'tile seams on the water; then walk out and back (wade / swim / stop / walk on it?)', area,
                            shore, keys, caps, stop, 1800))
        tile, lake, surf = lake_point()
        out.append(run_spec('w4v-lake-b01', f'Paldea composed {area}: shore of the largest Violet lake (tile {tile}, surface y '
                            f'{surf}) at {lake}: lake water with Violet colour/fog, shore blend, river flow; then walk toward it',
                            area, lake, keys, caps, stop, 1800))
        k2, c2, s2 = view_control(False)
        man = json.loads((L.STAGING / area / 'overlay' / 'overlay-manifest.json').read_text())
        hz = man['horizon_start'][:3]
        out.append(run_spec('w4v-hzn-clod-b01', f'Paldea composed {area}: highest land point {hz}, 8 x 45 deg yaw after dawn: '
                            'LOD ground to the horizon at its real place (world-space LOD), SV clod cliffs/towns/Mesagoza '
                            'silhouettes, sea to the horizon, no stacked/misplaced tiles', area, hz, k2, c2, s2, 1500))
        from W4_streamed_world import ground_point, POCO_GROUND
        pos = ground_point(*POCO_GROUND)
        out.append(run_spec('w4v-poco-ground-b01', f'Paldea composed {area}: Poco path junction {pos} (same spot as '
                            'w4-ws-ground-a01): SV grass sets/flowers/rocks, SV cliff meshes instead of the faceted heightfield '
                            'step, distant hills present; compare colour with ws-ground-a01 f9600/f10700', area, pos, keys,
                            caps, stop, 1800))
    if 'dlc' in groups:
        keys, caps, stop = view_control(True)
        views = [('p1_dlc1', 'w4v-k1-mossui-b01', (1068.91, 104.224, -415.31),
                  'same spot as w4d-k1-mossui-a01 (opaque brown-red river at f9870): river/paddy water now Z-A Water '
                  'category (wmat): clear and reflective, not brown; also report the dark striped cliff faces'),
                 ('p1_dlc1', 'w4v-k1-pool-b01', (982.93, 450.008, -1026.37),
                  'same spot as w4d-k1-hzn-a01 (Crystal Pool): pool water colour after wmat; SV clods to the horizon; '
                  'report the flat untextured bright-green grass patches'),
                 ('p1_dlc2', 'w4v-b2-plaza-b01', (1122.45, 180.992, -895.65),
                  'same spot as w4d-b2-plaza-a01: Terarium water after wmat, clods; report the diagonal stripe '
                  'artefacts on the rock slopes')]
        for base, label, pos, what in views:
            area = L.COMPOSED[base]
            out.append(run_spec(label, f'{area} (composed {base} + W4V clod/wmat; {base} untouched): {what}; 8 x 45 deg yaw '
                                'after dawn, then a short walk out and back', area, pos, keys, caps, stop, 1800))
    if 'grass' in groups:
        from W4_streamed_world import ground_point
        area = L.COMPOSED['p1_wrld']
        keys, caps, stop = view_control(True)
        pos = ground_point(*GRASS_POCO)
        out.append(run_spec('w4v-grass-poco-a01', f'Paldea composed {area} (p1_wrld + W4V lod/water/clod/detail/wmat/grass; '
                            f'p1_wrld untouched): densest meadow next to the Poco path, tile 05_02, at {pos}. SV procedural '
                            'ground grass from the tile detailmaps (W4V_grass, Z-A Standard grass rows): pass = a knee-high '
                            'green grass carpet (blades, not flat ground) with scattered yellow/pink/white flowers around '
                            'the player, ending at paths/rock, appearing smoothly within ~40-70 units (no popping wall), '
                            'blades visible from every yaw (no culled half), no floating or buried tufts on slopes, '
                            'frame rate holds while walking; compare with the static preview '
                            'private/claude2/w4v/grass/prev_p1_wrld_2554_1023_0.png and the bare-ground look of '
                            'w4v-poco-ground-b01', area, pos, keys, caps, stop, 1800))
    if 'grassdlc' in groups:
        keys, caps, stop = view_control(True)
        area = L.COMPOSED['p1_dk1b']
        out.append(run_spec('w4v-grass-kk-a01', f'Kitakami composed {area} (p1_dk1b + W4V grass; p1_dk1b untouched): '
                            f'W4D clear Mossui start {GRASS_KITAKAMI}, dense field 19 units NW. Pass = tall Kitakami grass '
                            'verges along the dirt road (stopping at the road edge), rice paddies, amapola, no grass on '
                            'the road; same checks as w4v-grass-poco-a01; preview '
                            'private/claude2/w4v/grass/prev_p1_dk1b_1045_420_300.png', area, GRASS_KITAKAMI, keys, caps,
                            stop, 1800))
        area = L.COMPOSED['p1_db2b']
        out.append(run_spec('w4v-grass-bb-a01', f'Terarium composed {area} (p1_db2b + W4V grass): W4D clear Central Plaza '
                            f'start {GRASS_TERARIUM}, looking out over the Savanna/Coastal grass (tiles 22_01/23_01, the '
                            'densest Terarium grass). Pass = Terarium grass and flowers on the biome ground, none on the '
                            'plaza floor; same checks as w4v-grass-poco-a01', area, GRASS_TERARIUM, keys, caps, stop, 1800))
    return out


GRASS_POCO = (2554.7, -1023.4)                    # densest grass cell nearest the Poco junction (W4V_grass census)
GRASS_KITAKAMI = (1052.58, 114.905, -426.87)      # W4D_fixes clear Mossui start
GRASS_TERARIUM = (1136.61, 177.269, -909.77)      # W4D_fixes clear Central Plaza start


def write_grass_slot_specs():
    """Grass layer slot jobs (fresh labels). wrld after w4v-wrld-st02; dlc after W4D k1b-st01 and b2b-st01."""
    return [slot_spec('w4v-grass-st01', "W4V static staging (no game, no compiler; HEAVY D: writes ~1.6 GB, resumable per "
                      "tile; RAM < 2 GB per watched child): SV procedural ground grass for Paldea from the 100 tiles' "
                      'detailmaps (~25M tufts in ~4.5k 62.5-unit cells, each its own small streamed part loaded within '
                      '40 units of the cell), Violet grass models with Z-A Standard grass rows, composed with the already '
                      'staged lod/water/clod/detail/wmat into p1_wrlv (p1_wrld only read). lod/clod/water are kept, detail '
                      'resumes; run after w4v-wrld-st02 (if that has not run, this does its work too; rerun on timeout, '
                      'it resumes). Writes w4v-grass-poco-a01 only if compose succeeds.',
                      ['W4V_layers.py', '--stage-apply', 'p1_wrld', 'lod,water,clod,detail,wmat,grass', 'grass'], 3600),
            slot_spec('w4v-grass-dlc-st01', 'W4V static staging (no game, no compiler; D: writes ~360 MB): SV procedural '
                      'ground grass for Kitakami and the Terarium (5.8M tufts), composed into NEW areas p1_dk1v / p1_db2v '
                      '(W4D versioned stages p1_dk1b / p1_db2b only read; run after unified-za-w4d-k1b-st01 and '
                      '-b2b-st01). Writes w4v-grass-kk-a01 and w4v-grass-bb-a01 only if compose succeeds.',
                      ['W4V_layers.py', '--stage-apply', 'p1_dk1b,p1_db2b', 'grass', 'grassdlc'], 3600)]


def write_slot_specs():
    """Round b slot jobs (fresh labels). Order: restore -> wrld -> dlc; ground any time."""
    out = [slot_spec('w4v-restore-st01', 'W4V repair (static, no game/compiler; D: writes <= ~40 MB): undo the 2026-11-30 '
                     'w4v-wrld-st01 in-place apply on the sealed p1_wrld stage. Puts back the 448 overlay files whose bytes '
                     'no longer match the unchanged overlay manifest (300 LOD files + 74 block/root scenes x2) from the '
                     'pristine snapshot w4-staging/p1_wrld/w4v/_base (matched by SHA-256), deletes the stray layer files '
                     'the apply added, and verifies all 89,236 manifest rows. Run FIRST, before any p1_wrld mount (W6C, BD, '
                     'BJ, W4). Hashes ~all p1_wrld files: allow ~10-20 min.',
                     ['W4V_layers.py', '--restore', 'p1_wrld'], 2400),
           slot_spec('w4v-gnd-st02', 'W4V static staging (no game, no compiler; D: writes ~2 x 60 MB): ground-colour bisect '
                     'round 2. Stages tile 05_01 as one-tile areas p1_vgb1 (all ground albedos neutral grey, size bug '
                     'fixed) and p1_vge1 (every layer albedo = Z-A stock ground albedo), then writes run specs '
                     'w4v-gnd-grey-b01 / w4v-gnd-zaalb-b01 (1200 s each) for the variants that staged.',
                     ['W4V_ground.py', '--stage'], 1800),
           slot_spec('w4v-wrld-st02', 'W4V static staging (no game, no compiler; HEAVY D: writes, resumable): visual layers '
                     'for Paldea, composed into a NEW staged area p1_wrlv (p1_wrld is only read and SHA-checked; run '
                     'w4v-restore-st01 first). lod/clod kept from st01; water rebuilt (empty-tile crash fixed); detail '
                     'resumes (04_03 empty scenes skipped); wmat patches raw Water rows. Unchanged p1_wrld files are '
                     'hard-linked into p1_wrlv (same D: volume; ~89k links, small). Writes w4v-poco-shore-b01, '
                     'w4v-lake-b01, w4v-hzn-clod-b01, w4v-poco-ground-b01 only if compose succeeds.',
                     ['W4V_layers.py', '--stage-apply', 'p1_wrld', 'lod,water,clod,detail,wmat', 'wrld'], 3600),
           slot_spec('w4v-dlc-st02', 'W4V static staging (no game, no compiler; D: writes ~100-250 MB): SV clods for '
                     'Kitakami and the Terarium + the wmat water-material fix (opaque brown-red DLC water), composed into '
                     'NEW staged areas p1_dlv1 / p1_dlv2 (p1_dlc1/p1_dlc2 only read). Writes w4v-k1-mossui-b01, '
                     'w4v-k1-pool-b01, w4v-b2-plaza-b01 only if compose succeeds.',
                     ['W4V_layers.py', '--stage-apply', 'p1_dlc1,p1_dlc2', 'clod,wmat', 'dlc'], 2400)]
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--slots']:
        print('\n'.join(write_slot_specs()))
    elif a[:1] == ['--grass-slots']:
        print('\n'.join(write_grass_slot_specs()))
    else:
        print('\n'.join(write(tuple(a) or ('wrld',))))
