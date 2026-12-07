"""Lead-only CJ replay, based on the sealed W12 whole-area Wild Zone probe."""

import json
from pathlib import Path
import re
import struct
import sys

import CJ_cries as cries
import W17_w12_02 as w12
from W16_flatwalk import Walk
import run_unified_za_qa as qa
import run_w12_spawn_zone_qa as zone


PROBE_SPECIES = {832, 915, 954}
FORMAT_ENTRY = 0x7002867D38
WWISE_POST_ID_ENTRY = 0x700042B6C0
POST_ACCEPTED_ENTRY = 0x70006C7C84
TRACE = re.compile(r'^\[x0\] f(\d+) ([0-9a-f]+) x0 ([0-9a-f]+) lr ([0-9a-f]+)')


def probe():
    files, count = zone.fixture()
    key = next(k for k in files if k.endswith('/encount_data_array.bin'))
    report = json.loads(files['probe-report.json'])
    raw = bytearray(files[key])
    walk = Walk(raw)
    targets = {r['id']: int(r['to']) for r in report}
    seen = set()

    def vector(table):
        at = walk.ref(table + walk.vtable(table)[1][0])
        return (walk.ref(at + 4 + 4 * i) for i in range(walk.u32(at)))

    for group in vector(walk.u32(0)):
        for table in vector(group):
            offsets = walk.vtable(table)[1]
            if not offsets[0]:
                continue
            name = walk.is_string(walk.ref(table + offsets[0]))
            if name not in targets:
                continue
            at = table + offsets[1]
            dev = struct.unpack_from('<H', raw, at)[0]
            cries.require(dev == targets[name] and name not in seen, 'Unexpected Wild Zone encounter row')
            seen.add(name)
            if dev == 926:
                struct.pack_into('<H', raw, at, 954)
    cries.require(seen == set(targets) and len(seen) == count, 'Unexpected Wild Zone coverage')
    for row in report:
        if row['to'] == '926':
            row['to'] = '954'
    cries.require({int(r['to']) for r in report} == PROBE_SPECIES, 'Wrong CJ encounter species')
    files[key] = raw
    files['probe-report.json'] = json.dumps(report, indent=1).encode()
    return files, count


def mount(value, data):
    cries.require(value == 'a0102-cries', 'Expected CJ Wild Zone probe')
    banks, mapping = cries.assemble()
    files, count = probe()
    report = w12.mount_w12(data)
    behavior = zone.behavior.mount('full', data)
    # Replace a replay hard link by renaming a new file over it. The sealed inode stays intact.
    for name, payload in banks.items():
        file = Path(data) / 'mods' / w12.MOUNT_AS / 'romfs' / name
        replacement = file.with_suffix('.cj.tmp')
        with replacement.open('xb') as stream:
            stream.write(payload)
        replacement.replace(file)
    target = Path(data) / 'mods' / zone.SOURCE.name
    target.mkdir(exist_ok=False)
    for name, body in files.items():
        output = target / name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(body)
    evidence = {'banks': {name: {'sha256': cries.digest(body), 'size': len(body)} for name, body in banks.items()},
                'encounter_rows': count,
                'expected': {str(r['target']): sorted({r['short_id'], cries.event_id(r['donor'])})
                             for r in mapping['species'] if r['target'] in PROBE_SPECIES}}
    (Path(data).parent / 'cj-cry-input.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    return {'w12': report, 'behavior': behavior, **evidence}


def readback(out):
    input_info = json.loads((out / 'cj-cry-input.json').read_bytes())
    banks = {key.casefold(): row for key, row in input_info['banks'].items()}
    ranges = {key: [] for key in banks}
    with (out / 'romfs-reads.log').open(encoding='utf-8', errors='replace') as stream:
        for line in stream:
            fields = line.split()
            name = fields[0].casefold().lstrip('/') if fields else ''
            if len(fields) == 5 and name in ranges:
                start, count = (int(field, 16) for field in fields[1:3])
                ranges[name].append((start, start + count))
    for name, spans in ranges.items():
        covered = 0
        for start, end in sorted(spans):
            if start > covered:
                break
            covered = max(covered, end)
        banks[name].update(read_ranges=len(spans), prefix_read_bytes=covered,
                           whole_candidate_bank_read=covered >= banks[name]['size'])
    expected = {eid: int(species) for species, ids in input_info['expected'].items() for eid in ids}
    formatted = {species: [] for species in sorted(set(expected.values()))}
    submitted = {species: [] for species in formatted}
    accepts = []
    with (out / 'game.log').open(encoding='utf-8', errors='replace') as stream:
        for line in stream:
            if hit := TRACE.match(line):
                frame = int(hit[1])
                address, x0, caller = (int(v, 16) for v in hit.groups()[1:])
                species = x0 & 0xffff
                if address == FORMAT_ENTRY and species in formatted:
                    formatted[species].append(frame)
                if address == WWISE_POST_ID_ENTRY and (eid := x0 & 0xffffffff) in expected:
                    submitted[expected[eid]].append((frame, eid))
                if address == POST_ACCEPTED_ENTRY and caller == 0x70006C7A08:
                    accepts.append(frame)
    return {**input_info,
            'cry_name_formatter_frames': {k: sorted(set(v)) for k, v in formatted.items()},
            'wwise_post_short_id_frames': {k: sorted(set(v)) for k, v in submitted.items()},
            'nonzero_audio_post_frames': sorted(set(accepts))}


def main(argv):
    if argv == ['--check']:
        _, count = probe()
        print(json.dumps({'encounter_rows': count, 'probe_species': sorted(PROBE_SPECIES)}))
        return 0
    control_path = Path(argv[0])
    control = json.loads(control_path.read_bytes())
    qa.LAYERS['cj_cry_ingredient'] = '__main__'
    result = qa.main(control_path)
    out = qa.P / 'private/unified-za-qa' / control['label']
    if not all((out / name).is_file() for name in ('cj-cry-input.json', 'romfs-reads.log', 'game.log')):
        return 1
    evidence = readback(out)
    (out / 'cj-cry-result.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(evidence))
    # Read coverage plus an exact Wwise submission is the muted test's observation gate.
    return result or int(not (all(row['whole_candidate_bank_read'] for row in evidence['banks'].values())
                              and all(evidence['wwise_post_short_id_frames'].values())))


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
