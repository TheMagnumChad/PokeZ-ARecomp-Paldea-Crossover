"""Complete material dependencies of the resident packs in the new door stage."""
import argparse

import FO_refcheck as fo
import UM_gate as gate
from DU_interiors import ce, checked_files, publish, source
from UM_city import material_files
from UM_doors import STAGE as DOORS
from W21_inventory import fit

STAGE = DOORS.with_name('um-room-materials-01')


def assets():
    files, _ = fo.layers_from_roots([DOORS / 'romfs'])
    return files


def stage():
    files = assets()
    stock = fo.default_stock()
    result = fo.check(files, stock)
    missing = [row for row in result['rows'] if row['strict']]
    if not missing or any(not row['referrer'].endswith('.trmmt') for row in missing):
        raise ValueError('Unexpected missing UM resident material types')
    additions, originals = material_files(files, stock, missing)
    publish(STAGE, additions, dict(source=source.SV_SOURCE.identity(), originals=originals,
                                   artazon_flags=gate.FLAGS, referrers=sorted(r['referrer'] for r in missing)))


def check(root=STAGE):
    manifest = checked_files(root)
    files = assets()
    if files.keys() & manifest['files'].keys() or manifest['artazon_flags'] != gate.FLAGS:
        raise ValueError('The room material or Artazon flag companion changed')
    additions = {name: fit(root / 'romfs' / name) for name in manifest['files']}
    result = fo.check(files | additions, fo.default_stock())
    if result['unreadable'] or any(row['strict'] for row in result['rows']):
        raise ValueError('The room residents still have strict reference errors')
    return manifest


def mount(packaged, root):
    from W21_runtime import overlay_member

    mods = sorted((packaged / 'mods').iterdir())
    host = packaged / ce.MOD
    manifest = checked_files(root)
    if manifest['artazon_flags'] != gate.FLAGS:
        raise ValueError('The Artazon flag binding differs from the room material companion')
    for logical, row in manifest['files'].items():
        matches = [fit(mod / 'romfs' / logical) for mod in mods if fit(mod / 'romfs' / logical).is_file()]
        if matches:
            if len(matches) != 1:
                raise ValueError(f'Multiple owners for room material {logical}')
            ce.verified(matches[0], row)
            continue
        overlay_member(fit(root / 'romfs' / logical), fit(host / logical), row['sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'check'))
    if parser.parse_args().mode == 'stage' and not STAGE.exists():
        stage()
    report = check()
    print(f'UM room materials verified {len(report["referrers"])} referrers, {len(report["files"])} members')
