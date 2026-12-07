"""Static W24d stage builder and labelled QA entry point."""
import json
import os
import sys
from pathlib import Path
from hashlib import sha256

import W24_stage3 as S

HERE = Path(__file__).resolve().parent
SEALED = S.ROMFS
MODES = ('no-springs', 'no-eyes', 'base-only')


def configure(mode):
    if mode not in MODES:
        raise ValueError(mode)
    S.STAGE = 'paldea-w24-sv-npcs-v3-' + mode
    S.OUT = S.C3.X.W24 / ('stage-v3-' + mode)
    S.OVERLAY = S.OUT / 'overlay'
    S.ROMFS = S.OVERLAY / 'mods' / S.MOD / 'romfs'


def write_json(path, value):
    with path.open('x', encoding='utf-8') as out:
        json.dump(value, out, indent=2)
        out.write('\n')


def build(mode):
    configure(mode)
    if S.OUT.exists():
        raise FileExistsError(S.OUT)
    manifest = json.loads((SEALED.parents[2] / 'overlay-manifest.json').read_bytes())
    sources = {rel: SEALED / rel for rel in manifest['files']}
    extra = {}
    if mode == 'base-only':
        S.CAST = {npc: S._pm(key)['base'] for npc, key in S.CAST.items()}
        S.used_keys = lambda: list(dict.fromkeys([S.NEMONA_KEY, *S.CAST.values()]))
        files, manifest, packs = S.build()
        sources = {}
        for rel, raw in files.items():
            src = packs.get(rel, SEALED / rel)
            if src.exists() and src.read_bytes() == raw:
                sources[rel] = src
            else:
                extra[rel] = raw
    else:
        ext = '.trssp' if mode == 'no-springs' else '.tralk'
        for key in manifest['w24']['packs']:
            for rel in S._pm(key)['files']:
                if rel.endswith(ext):
                    sources[rel] = S.C3.C2.ROOT / key / 'romfs' / rel
    for rel, row in manifest['files'].items():
        dst = Path('\\\\?\\' + str((S.ROMFS / rel).resolve()))
        dst.parent.mkdir(parents=True, exist_ok=True)
        if rel in sources:
            src = Path('\\\\?\\' + str(sources[rel].resolve()))
            raw = src.read_bytes()
            os.link(src, dst)
        else:
            raw = extra[rel]
            dst.write_bytes(raw)
        row.update(bytes=len(raw), sha256=sha256(raw).hexdigest())
    manifest.update(stage=S.STAGE, bisect=mode, hardlinked_pack_files=sum(
        rel.startswith('ik_chara/') or rel.startswith('world/ik_obj_template/') for rel in sources))
    os.link(SEALED.parent / 'mod.json', S.ROMFS.parent / 'mod.json')
    write_json(S.OVERLAY / 'overlay-manifest.json', manifest)

    old = 'w24-nemona-v3-a01'
    label = 'w24-nemona-v3-' + mode
    control = json.loads((HERE / f'W24_{old}.json').read_bytes())
    control.update(label=label, stop_frame=9500, capture_frames=[8500, 8850, 8950, 9100, 9300, 9490])
    control['input'] = ','.join(k for k in control['input'].split(',') if int(k.split(':')[0]) < 9500)
    control['w24_ingredient']['w24'] = S.STAGE
    plan = HERE / f'W24_{label}.json'
    write_json(plan, control)
    spec = json.loads((HERE / f'W24_{old}-spec.json').read_bytes())
    spec.update(label='paldea-unified-za-' + label, purpose=f'W24d loading-screen bisect ({mode}) through frame 9500.')
    spec['command'][2:] = [Path(__file__).resolve().as_posix(), plan.as_posix()]
    write_json(HERE / f'W24_{label}-spec.json', spec)


if __name__ == '__main__':
    if sys.argv[1] == '--stage':
        build(sys.argv[2])
    else:
        path = Path(sys.argv[1])
        control = json.loads(path.read_bytes())
        configure(control['label'].removeprefix('w24-nemona-v3-'))
        import run_unified_za_qa as qa
        qa.LAYERS['w24_ingredient'] = 'W24_layer3'
        raise SystemExit(qa.main(path))
