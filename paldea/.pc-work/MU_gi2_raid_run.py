"""Compose the sealed raid-fidelity and boss 14 trace overlays onto GI2's FG mount."""

from pathlib import Path
from unittest.mock import patch

import GI2_raid_run as gi
from GI2_raid_run import mount as mount_gi2
import MU_den_stage as stage
from CL_raids import digest


def overlay_stack():
    fg, fg_sha = gi.fg_manifest()
    fidelity, trace = stage.fidelity_manifest(), stage.staged_manifest()
    stage.require(fidelity['base_manifest_sha256'] == trace['fg_manifest_sha256'] == fg_sha,
                  'GI2 raid overlay FG bases differ')
    expected = {name: fg['files'][name]['sha256'] for name in gi.fg_links(fg)}
    overlays = []
    for root, manifest in ((stage.FIDELITY, fidelity), (stage.OUT, trace)):
        changes = []
        for name, body in stage.verified_files(root, manifest):
            before = expected.get(name)
            after = manifest['files'][name]['sha256']
            if before != after:
                stage.require(before == manifest['replaces'].get(name), f'{root.name} cannot replace {name}')
                changes.append((name, before, body))
            expected[name] = after
        overlays.append(changes)
    return overlays


def check(plan):
    kind, row, _, _ = gi.ingredient(plan[gi.LAYER])
    gi.check_boss(row, kind['boss'])
    stage.require(row['site'] == stage.SITE and row['index'] == stage.INDEX, 'MU trace requires boss 14')
    overlay_stack()


def apply(data, overlays):
    other_mods = [p / 'romfs' for p in (data / 'mods').iterdir() if p.name != 'cv-raid']
    for changes in overlays:
        for name, before, body in changes:
            logical = name.removeprefix(stage.PREFIX)
            stage.require(not any((other / logical).is_file() for other in other_mods),
                          f'Two layers provide {logical}')
            target = data / name
            have = digest(target.read_bytes()) if target.is_file() else None
            stage.require(have == before, f'Unexpected mounted owner of {name}')
            if have is not None:
                target.unlink()  # FG members may be hard links into the sealed stage.
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(body)


def mount(value, data):
    stage.require(value['site'] == stage.SITE, 'MU trace requires the stock Noibat site')
    overlays = overlay_stack()
    state = mount_gi2(value, data)
    apply(Path(data), overlays)
    return {**state, 'raid_fidelity': stage.FIDELITY.name, 'raid_den_trace': stage.OUT.name}


def run(path):
    # GI2 registers its own module name with the QA runner, which imports mount at dispatch.
    with patch.object(gi, 'mount', mount):
        return gi.run(path)
