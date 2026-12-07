"""Static fixture check (--check), or the lead's private Wild Zone 1 replay (plan argument)."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys

from W9_flat import Buf, Schema
import za_w12_for_w17 as species

V2 = species.SOURCE.parents[2] / 'w16/overlay-v2'
V2_SHA = 'a23f43aa8e5808bed7879a6bc1826af0e4f6e29e71e5021dfafbe4800d4f6d2f'
W12_SHA = '90fd765b72f1f8592b75f01d5f7b385feb32339d9d4441b54286bcc6d9cbc6dd'
ENCOUNTER = Path('world/ik_data/field/pokemon/encount_data/encount_data/encount_data_array.bin')
SPAWNER = Path('world/ik_data/field/pokemon_spawner/pokemon_spawner_data/pokemon_spawner_data_array.bin')
TARGETS = (54, 161, 243)  # two changed Gentle donors and W16's hand-selected fleeing legendary
MOD = 'bl-a0102-check'


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f'Fixture input changed: {path}')
    return raw


def fixture():
    root = species.SOURCE.parents[1] / 'za-root'
    original = checked(root / ENCOUNTER, '4e080206c5f88707a1c01c2e3aa78d75ab362f3138e38c8677b2e90583446b49')
    schema = Schema(checked((root / ENCOUNTER).with_suffix('.bfbs'),
                            '18409f98653154a9664f557539194862f2e7ee2db1e121bc7ca4328be241f62c'))
    # The pinned schema has values[0] -> root[0] -> EncountData (ID 0, dev 1, form 5, Alpha chance 11).
    buf = Buf(original)
    body = bytearray(original)
    decoded = schema.decode(original, enum_names=False)
    counts = Counter()
    index = 0
    for group, group_data in zip(schema._tables(buf, buf.root(), 0), decoded['values'], strict=True):
        for row, expected in zip(schema._tables(buf, group, 0), group_data['root'], strict=True):
            if 'a0102' not in expected['id']:
                continue
            target = TARGETS[index % len(TARGETS)]
            index += 1
            counts[target] += 1
            struct.pack_into('<i', body, row.field_at(1), target)
            if row.field_at(5) is not None:
                struct.pack_into('<i', body, row.field_at(5), 0)
            if row.field_at(11) is not None:
                struct.pack_into('<f', body, row.field_at(11), 0)
            expected.update(devNo=target, formNo=0, oyabunProbability=0.0)
    if index != 130 or schema.decode(body, enum_names=False) != decoded:
        raise ValueError('Stock-zone encounter patch failed schema readback')
    timer = checked(species.SOURCE.parent / 'w12-spawn-probe-zone/romfs' / SPAWNER,
                    '2b842a3342ac02f20ca947ace6786a41f8a044b3eb73a99977de7385e75ab554')
    return {ENCOUNTER: body, SPAWNER: timer}, counts


def inputs():
    checked(species.SOURCE / 'overlay-manifest.json', W12_SHA)
    checked(V2 / 'overlay-manifest.json', V2_SHA)
    os.environ['W16_OVERLAY'] = str(V2)
    import W16_mount
    if W16_mount.OVERLAY != V2:
        raise ValueError('W16 mount did not resolve to v2')
    return W16_mount


def mount(value, data):
    if value != 'a0102-v2':
        raise ValueError('Expected a0102-v2')
    behavior = inputs()
    files, counts = fixture()
    model = species.mount(data)
    _, report = behavior.mount(data)
    target = Path(data) / 'mods' / MOD
    target.mkdir(exist_ok=False)
    (target / 'mod.json').write_text(json.dumps({'name': MOD, 'version': '1.0', 'author': 'BL'}), encoding='utf8')
    for path, raw in files.items():
        out = target / 'romfs' / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(raw)
    return dict(mode=MOD, w16_manifest=V2_SHA, w12_manifest=W12_SHA, model_files=model['files'],
                behavior=report, encounter_counts=counts)


if __name__ == '__main__':
    if sys.argv[1:] == ['--check']:
        files, counts = fixture()
        print(json.dumps(dict(w16=inputs().verify()['files'], encounter_counts=counts,
                              fixture_sha256={p.name: sha256(b).hexdigest() for p, b in files.items()})))
    else:
        import run_unified_za_qa as qa
        qa.LAYERS['bl_zone_ingredient'] = 'BL_zone_qa'
        raise SystemExit(qa.main(sys.argv[1]))
