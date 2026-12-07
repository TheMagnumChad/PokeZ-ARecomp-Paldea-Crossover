"""Build and run the four FD base-pack controls."""
import csv
import json
import os
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

import W24_bisect3 as base

S = base.S
GROUPS = {
    'fd-material': {'.trmtr', '.bntx'},
    'fd-skeleton': {'.trskl', '.trssp'},
    'fd-motion': {'.tranm', '.tracm', '.traef', '.tracl', '.tracn', '.tracp', '.tracr', '.tracs'},
    'fd-nonmesh': None,
}
base.MODES = tuple(GROUPS)
OLD = 'w24-nemona-v3-a01'
TEMP = Path('D:/Games/Paldea/temp')


def build_all():
    template = json.loads((base.SEALED.parents[2] / 'overlay-manifest.json').read_bytes())
    trace = S.C3.X.W24.parent / 'unified-za-qa' / OLD / 'romfs-reads.log'
    reads = Counter(line.split()[0] for line in trace.read_text().splitlines() if line.strip())
    pairs = {}
    with (TEMP / 'fd-pack-inventory.tsv').open('x', newline='') as out:
        table = csv.writer(out, delimiter='\t')
        table.writerow(('pack', 'path', 'v2_bytes', 'v2_sha256', 'v3_bytes', 'v3_sha256', 'differs', 'a01_read_records'))
        for key in template['w24']['packs']:
            if '-race' in key:
                continue
            old = S.C3.C2.ROOT / key / 'romfs'
            paths = {p.relative_to(old).as_posix() for p in old.rglob('*') if p.is_file()}
            assert paths == set(S._pm(key)['files'])
            for rel in sorted(paths):
                v2, v3 = (old / rel).read_bytes(), (base.SEALED / rel).read_bytes()
                h2, h3 = sha256(v2).hexdigest(), sha256(v3).hexdigest()
                assert template['files'][rel]['sha256'] == h3
                table.writerow((key, rel, len(v2), h2, len(v3), h3, v2 != v3, reads[rel]))
                pairs[rel] = (old / rel, h2, len(v2))
    specs = []
    for mode, suffixes in GROUPS.items():
        base.configure(mode)
        S.OUT.mkdir(exist_ok=False)
        manifest = json.loads(json.dumps(template))
        changed = []
        for rel, row in manifest['files'].items():
            src = base.SEALED / rel
            ext = src.suffix
            if rel in pairs and (ext in suffixes if suffixes else ext not in {'.trmsh', '.trmbf'}):
                src, digest, size = pairs[rel]
                if digest != row['sha256']:
                    changed.append(rel)
                row.update(sha256=digest, bytes=size)
            dst = S.ROMFS / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            assert dst.samefile(src)
        os.link(base.SEALED.parent / 'mod.json', S.ROMFS.parent / 'mod.json')
        manifest.update(stage=S.STAGE, bisect=mode, restored_differences=changed)
        base.write_json(S.OVERLAY / 'overlay-manifest.json', manifest)
        label = 'w24-nemona-v3-' + mode
        plan = base.HERE / f'W24_{label}.json'
        ctrl = json.loads((base.HERE / f'W24_{OLD}.json').read_bytes())
        ctrl.update(label=label, stop_frame=9800, capture_frames=[8500,8850,8950,9100,9300,9500,9790])
        ctrl['input'] = ','.join(k for k in ctrl['input'].split(',') if int(k.split(':')[0]) < 9800)
        ctrl['w24_ingredient']['w24'] = S.STAGE
        base.write_json(plan, ctrl)
        spec = json.loads((base.HERE / f'W24_{OLD}-spec.json').read_bytes())
        spec.update(label='paldea-unified-za-' + label, purpose=f'FD v3 base-pack {mode} control through frame 9800.')
        spec['command'][2:] = [Path(__file__).resolve().as_posix(), plan.as_posix()]
        target = plan.with_name(plan.stem + '-spec.json')
        base.write_json(target, spec)
        specs.append(target)
        print(mode, len(changed))
    return specs


if __name__ == '__main__':
    if sys.argv[1:] == ['--stage']:
        for path in build_all():
            print(path.as_posix())
    else:
        path = Path(sys.argv[1])
        base.configure(json.loads(path.read_bytes())['label'].removeprefix('w24-nemona-v3-'))
        import run_unified_za_qa as qa
        qa.LAYERS['w24_ingredient'] = 'W24_layer3'
        raise SystemExit(qa.main(path))
