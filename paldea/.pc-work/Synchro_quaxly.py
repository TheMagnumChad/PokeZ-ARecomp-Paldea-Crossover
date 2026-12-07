"""Keep Quaxly's feet on the ground in its imported ranged and charge poses."""

from hashlib import sha256
import json
from pathlib import Path
import sys

from build_za_hotel_host_clock import PRIVATE, digest, require


STEM = 'pm1016_00_00'
DIRECTORY = Path('ik_pokemon/data/pm1016') / STEM
LAYER = PRIVATE / 'synchro-quaxly-ranged-01'
MANIFEST_SHA = '72eeeab31d9c7565c94fd09b1364394ce5c082580c26d8de14b08adabb7fb7b9'
ANIMATIONS = (
    '00450_rangeattack01', '00460_rangeattack02_start', '00461_rangeattack02_loop',
    '00462_rangeattack02_end', '00490_charge01_loop',
)


def mount(data):
    manifest = LAYER / 'manifest.json'
    require(digest(manifest) == MANIFEST_SHA, 'Expected the sealed Quaxly ranged animations')
    entries = json.loads(manifest.read_bytes())
    require(set(entries) == set(ANIMATIONS), 'Unexpected Quaxly ranged clip set')
    target = Path(data) / 'mods/paldea-synchro-quaxly-ranged/romfs' / DIRECTORY
    target.mkdir(parents=True, exist_ok=True)
    for clip, expected in entries.items():
        name = f'{STEM}_{clip}.tranm'
        body = (LAYER / name).read_bytes()
        require(sha256(body).hexdigest() == expected, f'Changed Quaxly animation {clip}')
        with (target / name).open('xb') as stream:
            stream.write(body)


def stage(model_romfs, output):
    import numpy as np
    import W24_tranm as animation
    from VZ_locators import TOOLKIT

    sys.path.insert(0, str(TOOLKIT.parent / 'source'))
    import za_trinity as trinity

    folder = model_romfs / DIRECTORY
    rig = animation.Rig(trinity.Skeleton(str(folder / f'{STEM}.trskl')))
    waist = rig.index['waist']
    parent = rig.parent[waist]
    feet = [rig.index[f'{side}_{foot}'] for side in ('left', 'right') for foot in
            ('foot', 'toe', 'foot_index', 'foot_thumb')]
    for bone in feet:
        while bone >= 0 and bone != waist:
            bone = rig.parent[bone]
        require(bone == waist, 'Quaxly foot joints must be driven by the waist track')
    idle = trinity.Animation(str(folder / f'{STEM}_00000_defaultwait01_loop.tranm'))
    idle_pose, _ = rig.world(*animation.evaluate(rig, idle, idle.frames))
    standing_height = idle_pose[:, feet, 1].min()
    output.mkdir()
    entries = {}
    for clip in ANIMATIONS:
        name = f'{STEM}_{clip}.tranm'
        source = trinity.Animation(str(folder / name))
        local_t, local_r = animation.evaluate(rig, source, source.frames)
        world_t, world_r = rig.world(local_t, local_r)
        shift = np.zeros((source.frames, 3))
        shift[:, 1] = -np.maximum(0, world_t[:, feet, 1].min(axis=1) - standing_height)
        if parent >= 0:
            shift = animation.qrot(animation.qinv(world_r[:, parent]), shift)
        source.tracks['waist']['t'] = (range(source.frames), local_t[:, waist] + shift)
        body = animation.write_tranm(source.frames, source.fps, source.loop, source.tracks.items())
        path = output / name
        path.write_bytes(body)
        rendered = trinity.Animation(str(path))
        pose, _ = rig.world(*animation.evaluate(rig, rendered, rendered.frames))
        require(pose[:, feet, 1].min(axis=1).max() <= standing_height + 0.002,
                f'Quaxly remains above its idle contact height in {clip}')
        entries[clip] = sha256(body).hexdigest()
    (output / 'manifest.json').write_text(json.dumps(entries, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    from Synchro_box import MODEL_SOURCE

    stage(MODEL_SOURCE / 'romfs', LAYER)
