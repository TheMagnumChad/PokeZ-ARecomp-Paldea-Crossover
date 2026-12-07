"""Probe the current shared Cortondo exterior without door or NPC test layers."""
import os
from pathlib import Path
import sys

from XB3_proof import MEM, SHARED, WORLD, ce, route, xb

KEY = 'xb4_cortondo'
POSITION = [1420.42143, 106.5, -1640.96288]


def files():
    pin = ce.read_json(SHARED / 'current.json')
    if not any((Path(root) / 'romfs' / scene).is_file()
               for root in pin['mods'].values() for scene in ce.aliases(ce.root_path(WORLD))):
        raise ValueError('Shared build does not ship the Paldea exterior root')
    result = route(WORLD, POSITION)
    memory = ce.read_json(MEM / 'vq-wh-pc.json')
    for logical, stamp in memory['variants']['pc6gc'].items():
        result[logical] = ce.verified(MEM / 'pc6gc/romfs' / logical,
                                      {'size': stamp['bytes'], 'sha256': stamp['sha256']})
    return result


def overlay(value, romfs):
    if value is not True:
        raise ValueError('Expected the Cortondo standstill probe')
    for logical, body in files().items():
        dst = Path(romfs) / logical
        dst.parent.mkdir(parents=True, exist_ok=True)
        with dst.open('xb') as stream:
            stream.write(body)


def main(path, check):
    plan = ce.read_json(path)
    if plan.get(KEY) is not True or not plan.get('shared_build') or plan.get('candidate_layers'):
        raise ValueError('Expected proven shared build without candidate layers')
    if check:
        print(f'Cortondo probe: verified {len(files())} small overlay files')
        return 0
    if (xb.QA / plan['label']).exists() or os.environ.get('VP_TEST_HOST') != 'za-mh-75':
        raise ValueError('Expected fresh QA path and mh-75')
    import run_unified_za_qa as qa
    sys.modules['XB4_cortondo'] = sys.modules[__name__]
    qa.LAYERS[KEY] = 'XB4_cortondo'
    result = qa.main(path)
    if result:
        return result
    log = (xb.QA / plan['label'] / 'romfs-reads.log').read_text(errors='replace')
    if not any(scene in log for scene in ce.aliases(ce.root_path(WORLD))):
        raise ValueError('Paldea exterior was never loaded')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(Path(sys.argv[-1]), '--check' in sys.argv))
