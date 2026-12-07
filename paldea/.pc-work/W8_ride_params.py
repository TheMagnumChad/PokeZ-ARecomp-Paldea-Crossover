"""W8: build the Z-A "ride kinesis" FieldPlayer profile from Violet's FieldRide data (private, data-only).

Z-A's FieldPlayer parameter file (world/ik_data/field/playables/field_player/data.bin) is SV's player
parameter set (same schema tables, same values). Violet's ride actor reads FieldRide
(world/data/field/playables/field_ride/data.bin), whose kinesis tables have the same types. This tool:

  1. decodes both with their own .bfbs schemas (W8_bfbs),
  2. maps every FieldRide scalar whose table/field also exists in Z-A FieldPlayer (GroundKinesis,
     AerialKinesis, Gravity, Move, Ground, Input, Floatation, SlideDrop*, Sliding*, Squat*, FlightKinesis ...)
     onto the Z-A file, patching values in place (fields absent from the Z-A data stay at Z-A's value and
     are reported: patching in place keeps every flatbuffer offset valid),
  3. writes the patched file as a private mod layer
        D:/Games/Paldea/pc-agent-20261114/private/riding/stage/za-ride-kinesis/romfs/world/ik_data/field/playables/field_player/data.bin
     plus profile.json: every mapped value (foot vs ride), the unmapped ride-only tables (Dash, Jump, Glide,
     GlideKinesis, SwimKinesis, Climb, Unique...) for the later host-side mode controller, and sha256s.

The layer makes the on-foot Z-A player move with Koraidon/Miraidon ground/air kinesis (the "ride feel" test).
It is not the mount itself. Never package the output; it is game data.

usage: W8_ride_params.py [--self-test]
"""
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W8_bfbs import read_schema, decode

X = Path(r'D:\Games\Paldea\pc-agent-20261114\private\riding\extract')
ZA_BFBS = X / 'za/ride/world__ik_data__field__playables__field_player__data.bfbs'
ZA_BIN = X / 'za/ride/world__ik_data__field__playables__field_player__data.bin'
RIDE_BFBS = X / 'violet/ride/world__data__field__playables__field_ride__data.bfbs'
RIDE_BIN = X / 'violet/ride/world__data__field__playables__field_ride__data.bin'
LAYER = Path(r'D:\Games\Paldea\pc-agent-20261114\private\riding\stage\za-ride-kinesis')
TARGET = 'world/ik_data/field/playables/field_player/data.bin'
# Tables that describe the player's own body, not locomotion: never take the ride's values.
KEEP_FOOT = ('Facial.', 'Unique.', 'Selfie.', 'Totter.', 'Ladder.')


def flat(obj, prefix=''):
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.startswith('__'):
                continue
            out.update(flat(v, f'{prefix}{k}.' if isinstance(v, (dict, list)) else prefix + k)
                       if isinstance(v, (dict, list)) else {prefix + k: v})
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.update(flat(v, f'{prefix[:-1]}[{i}].'))
    return out


def build(za_schema, za_bin, ride_schema, ride_bin):
    za_pos = {}
    za = flat(decode(za_schema, za_bin, positions=za_pos)['FieldPlayer'])
    za_pos = {k.split('.', 0)[0]: v for k, v in za_pos.items()}
    ride = flat(decode(ride_schema, ride_bin)[ride_schema['root_table']])
    out = bytearray(za_bin)
    patched, unpatchable, same = {}, {}, 0
    for key, value in sorted(ride.items()):
        if key.startswith(KEEP_FOOT) or key not in za:
            continue
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            continue
        if za[key] == value:
            same += 1
            continue
        if key in za_pos:
            at, fmt = za_pos[key]
            struct.pack_into('<' + fmt, out, at, value)
            patched[key] = {'foot': za[key], 'ride': value}
        else:
            unpatchable[key] = {'foot_default': za[key], 'ride': value}
    ride_only = sorted({k.split('.')[0] for k in ride if k not in za})
    return bytes(out), {'patched': patched, 'unpatchable_absent_in_za_data': unpatchable, 'unchanged': same,
                        'ride_only_tables': ride_only,
                        'ride_only_values': {k: v for k, v in ride.items() if k.split('.')[0] in ride_only}}


def main():
    za_schema = read_schema(ZA_BFBS.read_bytes())
    ride_schema = read_schema(RIDE_BFBS.read_bytes())
    za_bin = ZA_BIN.read_bytes()
    data, report = build(za_schema, za_bin, ride_schema, RIDE_BIN.read_bytes())
    # Re-decode the result: it must still parse and carry the ride values.
    check = flat(decode(za_schema, data)['FieldPlayer'])
    for k, v in report['patched'].items():
        assert abs(check[k] - v['ride']) < 1e-4, k
    dest = LAYER / 'romfs' / TARGET
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    report.update({'layer': str(LAYER), 'target': TARGET, 'source_za_sha256': hashlib.sha256(za_bin).hexdigest(),
                   'output_sha256': hashlib.sha256(data).hexdigest(), 'size': len(data)})
    (LAYER / 'profile.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps({'patched': len(report['patched']), 'unpatchable': len(report['unpatchable_absent_in_za_data']),
                      'unchanged': report['unchanged'], 'ride_only_tables': report['ride_only_tables'],
                      'output': str(dest), 'sha256': report['output_sha256']}, indent=1))


def self_test():
    za_schema = read_schema(ZA_BFBS.read_bytes())
    ride_schema = read_schema(RIDE_BFBS.read_bytes())
    za_bin = ZA_BIN.read_bytes()
    data, report = build(za_schema, za_bin, ride_schema, za_bin and RIDE_BIN.read_bytes())
    assert len(data) == len(za_bin)
    assert 'GroundKinesis.SecondSpeedMax' in report['patched']
    assert not any(k.startswith(KEEP_FOOT) for k in report['patched'])
    same, _ = build(za_schema, za_bin, za_schema, za_bin)
    assert same == za_bin
    print('self-test ok')


if __name__ == '__main__':
    self_test() if '--self-test' in sys.argv else main()
