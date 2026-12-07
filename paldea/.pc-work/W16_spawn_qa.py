"""W16 spawn reaction check: 4 SV species with 4 different Z-A temperaments repop in Wild Zone 1 (a0102).

Static fixture check (--check), or the lead's private replay (plan argument). The Paldea spawner (W5R/W5SV) is not
proven to create yet (W5R slot 53 has not fired), so this reuses the proven Wild Zone 1 repop pattern of
w12-spawn-zone-01 (Flittle spawned on the cab road) and BL's bl-v2z1: the 130 a0102 encounter rows are rewritten to
the four targets below and the a0102 spawners get W12's 20 s cool time, so the repop after the resident is caught
draws only these species. Creation, catch and alpha stay Z-A's.

Targets (all SV species that Z-A lacks, ported by W12 -02, behaviour from Violet's own wild AI via W16):
  921-0 Lokix        Warlike   (State_usually, Warlike, WildTeam; 15 m sight)     -> notices and attacks
  920-0 Nymble       Cowardice (sv_escape rule: Violet's reaction is an escape; 9 m sensing) -> flees
  915-0 Lechonk      Gentle4   (calm, ignores the player until close)             -> stays calm
  287-0 Slakoth      Torpor1   (dull/sleepy)                                      -> barely reacts
Every a0102 row that stores oyabunProbability (the stock alpha-capable rows) becomes an alpha Lokix row (100), so an
alpha Lokix can be compared with the normal Lokix rows.

Mounts: W12 -02 (pinned 27f5822a..., under the legacy name, W17_w12_02.mount_w12), W16 v3 spawn overlay (pinned,
layered on v2), test-only mod w16-spawn-a0102 (encounter + spawner tables). Writes nothing outside the QA data dir.
"""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from W9_flat import Buf, Schema  # noqa: E402

PRIVATE = Path(r'D:\Games\Paldea\pc-agent-20261114\private')
W12 = PRIVATE / 'w12'
V3 = PRIVATE / 'w16/overlay-v3-spawn'
V3_SHA = 'cc503b311735a5042fb61af23d0db8c2590253915015c77d72c54e80f246b8d2'
V3_TABLE_SHA = 'd230cf0c6927461cc9d571ba1bb4c07d1783c69016ab381abda0639c0a978a48'
ENCOUNTER = Path('world/ik_data/field/pokemon/encount_data/encount_data/encount_data_array.bin')
SPAWNER = Path('world/ik_data/field/pokemon_spawner/pokemon_spawner_data/pokemon_spawner_data_array.bin')
ENCOUNTER_SHA = '4e080206c5f88707a1c01c2e3aa78d75ab362f3138e38c8677b2e90583446b49'
ENCOUNTER_SCHEMA_SHA = '18409f98653154a9664f557539194862f2e7ee2db1e121bc7ca4328be241f62c'
SPAWNER_SHA = '2b842a3342ac02f20ca947ace6786a41f8a044b3eb73a99977de7385e75ab554'  # w12-spawn-probe-zone, 20 s
TARGETS = ((921, 'Warlike'), (920, 'Cowardice'), (915, 'Gentle'), (287, 'Torpor'))
ALPHA_DEV = 921
MOD = 'w16-spawn-a0102'
VALUE = 'a0102-4temper'


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f'Fixture input changed: {path}')
    return raw


def behaviour():
    """The four targets' W16 v3 rows; each must hold the expected temperament and differ from the others."""
    if sha256((V3 / 'W16-behavior-table.json').read_bytes()).hexdigest() != V3_TABLE_SHA:
        raise ValueError('W16 v3 table is not the pinned one')
    table = json.loads((V3 / 'W16-behavior-table.json').read_text(encoding='utf-8'))['table']
    rows = {}
    for dev, temper in TARGETS:
        e = table[f'{dev}-0']
        if e['temperament'] != temper or e['source'] in ('za_native', 'category'):
            raise ValueError(f'{dev}-0 is not an SV-derived {temper} record')
        rows[dev] = {'temperament': temper, 'tags': e['record']['aiTags'], 'source': e['source'],
                     'rule': e.get('rule'), 'analog': e['analog'],
                     'sight': e['record']['reaction'].get('viewingRange'), 'homerange': e['record']['homerange']}
    return rows


def fixture():
    root = W12 / 'za-root'
    original = checked(root / ENCOUNTER, ENCOUNTER_SHA)
    schema = Schema(checked((root / ENCOUNTER).with_suffix('.bfbs'), ENCOUNTER_SCHEMA_SHA))
    # Pinned schema: values[0] -> root[0] -> EncountData (id 0, devNo 1, formNo 5, oyabunProbability 11).
    buf = Buf(original)
    body = bytearray(original)
    decoded = schema.decode(original, enum_names=False)
    counts, alpha = Counter(), Counter()
    index = 0
    for group, group_data in zip(schema._tables(buf, buf.root(), 0), decoded['values'], strict=True):
        for row, expected in zip(schema._tables(buf, group, 0), group_data['root'], strict=True):
            if 'a0102' not in expected['id']:
                continue
            # Rows that store oyabunProbability (the others omit it, default 0) become alpha Lokix rows;
            # the rest cycle through the four targets, so normal Lokix rows remain for comparison.
            make_alpha = row.field_at(11) is not None
            dev = ALPHA_DEV if make_alpha else TARGETS[index % len(TARGETS)][0]
            index += not make_alpha
            counts[dev] += 1
            struct.pack_into('<i', body, row.field_at(1), dev)
            if row.field_at(5) is not None:
                struct.pack_into('<i', body, row.field_at(5), 0)
            prob = 0.0
            if row.field_at(11) is not None:
                prob = 100.0 if make_alpha else 0.0
                struct.pack_into('<f', body, row.field_at(11), prob)
                alpha[dev] += make_alpha
            expected.update(devNo=dev, formNo=0, oyabunProbability=prob)
    if sum(counts.values()) != 130 or schema.decode(body, enum_names=False) != decoded:
        raise ValueError('a0102 encounter patch failed schema readback')
    if not alpha[ALPHA_DEV]:
        raise ValueError('no alpha Lokix row could be written')
    timer = checked(W12 / 'mods/w12-spawn-probe-zone/romfs' / SPAWNER, SPAWNER_SHA)
    return {ENCOUNTER: bytes(body), SPAWNER: timer}, counts, alpha


def w16_mount():
    if sha256((V3 / 'overlay-manifest.json').read_bytes()).hexdigest() != V3_SHA:
        raise ValueError('W16 v3 overlay is not the pinned seal')
    os.environ['W16_OVERLAY'] = str(V3)
    import W16_mount
    if Path(W16_mount.OVERLAY) != V3:
        raise ValueError('W16 mount did not resolve to v3')
    return W16_mount


def mount(value, data):
    if value != VALUE:
        raise ValueError('Expected ' + VALUE)
    rows = behaviour()
    files, counts, alpha = fixture()
    behavior = w16_mount()
    import W17_w12_02
    model = W17_w12_02.mount_w12(data)
    _, report = behavior.mount(data)
    target = Path(data) / 'mods' / MOD
    target.mkdir(parents=True, exist_ok=False)
    (target / 'mod.json').write_text(json.dumps({'name': MOD, 'version': '1.0', 'author': 'W16'}), encoding='utf-8')
    for path, raw in files.items():
        out = target / 'romfs' / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(raw)
    return dict(mode=MOD, w16_manifest=V3_SHA, w12=model, behavior=report, targets=rows,
                encounter_counts=dict(counts), alpha_rows=dict(alpha))


def check():
    rows = behaviour()
    files, counts, alpha = fixture()
    mod = w16_mount()
    import W17_w12_02
    manifest, digest = W17_w12_02.checked_manifest()
    print(json.dumps(dict(targets=rows, encounter_counts=dict(counts), alpha_rows=dict(alpha),
                          w16=mod.verify()['files'], w12_02=digest,
                          fixture_sha256={p.name: sha256(b).hexdigest() for p, b in files.items()}), indent=1))


if __name__ == '__main__':
    if sys.argv[1:] == ['--check']:
        check()
    else:
        import run_unified_za_qa as qa
        qa.LAYERS['w16_spawn_ingredient'] = 'W16_spawn_qa'
        raise SystemExit(qa.main(sys.argv[1]))
