"""VT12: Compass taxi landing spots for the existing BB map-travel layer (private/chatgpt/BB/map-travel-01).

Compass's taxi change is data in world/data/ui/map_icon_data/ui_map_icon_data_array: `skyFlyPointOffset` of 25 PC_*
(Pokémon Center) rows, i.e. where the Flying Taxi sets the player down next to each Center. BB_stage.destinations()
already computes every POKECEN landing as icon position + skyFlyPointOffset, grounded on W4 terrain. This script runs
BB_stage UNCHANGED on the stock inputs (proof: the rebuilt host/travel.json and full/witness jump tables equal the
sealed BB stage byte for byte), then again with only the icon table swapped for the Compass-applied one (same schema),
and stages the files that differ. BB's own stage is not touched.

  VT12_taxi_compass.py diff      rows whose landing moves (stock -> compass), proof line; writes nothing
  VT12_taxi_compass.py stage     write private/vt12-taxi-compass-01 (host/travel.json + full|witness jump tables)
Mount: the Compass profile replaces those files of map-travel-01 (same paths); stock keeps BB's files.
"""
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = PRIV / 'vt12-taxi-compass-01'
APPLIED = PRIV / 'w13/compass-applied/violet-fixture/romfs'


def files_for(B, icons, src):
    source, english, (_, cursors, *_rest) = src
    rows, withheld = B.destinations(source[B.FLY], icons, cursors, english)
    world = json.loads(B.WORLD.read_bytes())
    boot = B.w4.route(B.AREA, world['start_position'])
    stock, reflection = B.native.jump.original()
    out = {'host/travel.json': B.encoded({'area': B.AREA, 'points': rows, 'withheld': withheld,
                                          'qa_spots': B.QA_SPOTS})}
    for mode, coll in (('full', rows), ('witness', [next(r for r in rows if r['id'] == k) for k in B.QA_SPOTS])):
        out[f'{mode}/romfs/{B.native.jump.PATH}'] = B.append_jump(boot[B.native.jump.PATH], stock, reflection, coll)
    return out, rows, withheld


def run(write):
    import BB_stage as B
    from W9_flat import Schema
    src = B.inputs()
    payloads = src[0]
    stem = B.STEMS[0]
    stock_icons = src[2][0]
    comp_icons = Schema(payloads[stem + '.bfbs']).decode((APPLIED / (stem + '.bin')).read_bytes())['values']
    s_files, s_rows, s_wh = files_for(B, stock_icons, src)
    sealed = {p: (B.OUT / p).read_bytes() for p in s_files}
    proof = {p: s_files[p] == sealed[p] for p in s_files}
    assert all(proof.values()), f'BB rebuild differs from the sealed stage: {proof}'
    c_files, c_rows, c_wh = files_for(B, comp_icons, src)
    sr, cr = {r['id']: r for r in s_rows}, {r['id']: r for r in c_rows}
    moved = {k: {'name': cr[k]['name'], 'stock': sr[k]['native_xyz'], 'compass': cr[k]['native_xyz']}
             for k in sr.keys() & cr.keys() if sr[k]['native_xyz'] != cr[k]['native_xyz']}
    icon_changed = sorted(a['ID'] for a, b in zip(stock_icons, comp_icons) if a != b)
    report = {'proof_stock_equals_sealed_BB': proof, 'icon_rows_changed': icon_changed,
              'landings_moved': moved, 'points': {'stock': len(s_rows), 'compass': len(c_rows)},
              'withheld': {'stock': len(s_wh), 'compass': len(c_wh)},
              'newly_withheld': sorted({r.get('id') for r in c_wh} - {r.get('id') for r in s_wh} - {None}),
              'changed_files': sorted(p for p in c_files if c_files[p] != s_files[p])}
    if write:
        if OUT.exists():
            raise FileExistsError(f'{OUT} exists')
        OUT.mkdir(parents=True)
        man = {'kind': 'vt12_taxi_compass', 'base_stage': str(B.OUT), 'compass_member': str(APPLIED / (stem + '.bin')),
               'compass_member_sha256': sha256((APPLIED / (stem + '.bin')).read_bytes()).hexdigest(),
               'files': {}, 'report': report}
        for p in report['changed_files']:
            (OUT / p).parent.mkdir(parents=True, exist_ok=True)
            (OUT / p).write_bytes(c_files[p])
            man['files'][p] = {'bytes': len(c_files[p]), 'sha256': sha256(c_files[p]).hexdigest(),
                               'replaces_sha256': sha256(sealed[p]).hexdigest()}
        (OUT / 'manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    return report


if __name__ == '__main__':
    cmd = (sys.argv[1:2] or [''])[0]
    if cmd not in ('diff', 'stage'):
        raise SystemExit(__doc__)
    r = run(cmd == 'stage')
    print(json.dumps({**r, 'landings_moved': dict(list(r['landings_moved'].items())[:4]),
                      'n_moved': len(r['landings_moved'])}, indent=1))
