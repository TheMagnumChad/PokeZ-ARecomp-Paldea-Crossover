"""VT12: Compass "better gliding" as data for the W8 ride host (za_ride_mount.c glide stamina pool).

Compass's field_ride/data.bin is outside compass-delta-02 (W9_flat decoder limit). W8's own decoder (W8_bfbs, as
W8_ride_params.py) reads it with the stock Violet schema. Compass changes exactly (Violet 4.0 -> Compass 2.1.1.1):
  Glide.StaminaMax 40 -> 999, Glide.StaminaCost 2 -> 0.1  (practically unlimited glide)
  Effect.DashRadialBlur / SwimRadialBlur intensity curves zeroed (no screen blur; the port renders no SV blur: n/a)
Outputs, private/vt12-glide-compass-01/ (no game file is copied):
  glide-delta.json   field-level delta {path: {set, base}} + base_file_sha256 of the player's Violet member and the
                     schema sha, so an install applies it to the player's own copy (same rule as compass-delta-02)
  profile.json       twin of private/riding/stage/za-ride-kinesis/profile.json with the Compass Glide values
                     (za_ride_mount.py reads PROFILE -> W8_RIDE_GLIDE_STAMINA; point it here for a Compass host)
  defines.txt        the resulting '#define W8_RIDE_GLIDE_STAMINA ...' line (stock line beside it)
  VT12_glide_compass.py diff | stage | check
"""
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/vt12-glide-compass-01')
M = 'world/data/field/playables/field_ride/data'


def decode_pair():
    from W8_bfbs import read_schema, decode
    from W8_ride_params import flat
    import W13_compass_delta as W
    base = W.read_base([M + '.bin', M + '.bfbs'])
    oracle, _, _ = W.open_oracle()
    with oracle:
        cb = oracle.read('romfs/' + M + '.bin')
    sch = read_schema(base[M + '.bfbs'])
    a = flat(decode(sch, base[M + '.bin'])[sch['root_table']])
    b = flat(decode(sch, cb)[sch['root_table']])
    return base, a, b


def stamina(values):
    import za_ride_mount as Z
    return ', '.join(Z.f32(float(values[k])) for k in ('Glide.StaminaMax', 'Glide.StaminaCost', 'Glide.StaminaGain'))


def build():
    import za_ride_mount as Z
    base, a, b = decode_pair()
    ops = {k: {'set': b.get(k), 'base': a.get(k)} for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}
    prof = json.loads(Z.PROFILE.read_text(encoding='utf-8'))
    rov = prof['ride_only_values']
    for k in ops:
        if k in rov:
            assert rov[k] == ops[k]['base'], f'W8 profile is not the stock Violet value for {k}'
    twin = json.loads(json.dumps(prof))
    twin['ride_only_values'].update({k: v['set'] for k, v in ops.items() if k in rov})
    twin['compass'] = {'source': 'Compass 2.1.1.1 field_ride/data.bin (W8_bfbs decode)', 'changed': sorted(ops)}
    delta = {'member': M + '.bin', 'schema': M + '.bfbs',
             'base_file_sha256': sha256(base[M + '.bin']).hexdigest(),
             'schema_sha256': sha256(base[M + '.bfbs']).hexdigest(), 'decoder': 'W8_bfbs + W8_ride_params.flat',
             'ops': ops}
    lines = (f'stock:   #define W8_RIDE_GLIDE_STAMINA {stamina(rov)}\n'
             f'compass: #define W8_RIDE_GLIDE_STAMINA {stamina(twin["ride_only_values"])}\n')
    return {'glide-delta.json': json.dumps(delta, indent=1).encode(),
            'profile.json': json.dumps(twin, indent=1).encode(), 'defines.txt': lines.encode()}, ops


if __name__ == '__main__':
    cmd = (sys.argv[1:2] or [''])[0]
    if cmd not in ('diff', 'stage', 'check'):
        raise SystemExit(__doc__)
    files, ops = build()
    if cmd == 'stage':
        if OUT.exists():
            raise FileExistsError(OUT)
        OUT.mkdir(parents=True)
        for n, raw in files.items():
            (OUT / n).write_bytes(raw)
        (OUT / 'manifest.json').write_text(json.dumps({'kind': 'vt12_glide_compass', 'files': {
            n: {'bytes': len(r), 'sha256': sha256(r).hexdigest()} for n, r in files.items()}}, indent=1), encoding='utf-8')
    if cmd == 'check':
        same = all((OUT / n).read_bytes() == r for n, r in files.items())
        print('check: rebuild equals stage' if same else 'check: STAGE DIFFERS')
    for k, v in ops.items():
        print(k, v['base'], '->', v['set'])
    print(files['defines.txt'].decode().strip())
