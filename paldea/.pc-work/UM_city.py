"""Close the Mesagoza resident material references with a private additive layer."""
import argparse
from pathlib import Path

import DY_mesagoza as dy
import FO_refcheck as fo
from DU_interiors import publish, checked_files, source
from W21_inventory import fit

STAGE = dy.BASE / 'city-materials-01'


def resident_assets():
    from DT_town_npcs import release_dir

    manifest = dy.ce.read_json(dy.STAGE / 'manifest.json')
    residents = dy.ce.read_json(release_dir(manifest['people']) / 'manifest.json')
    return {key: fit(dy.STAGE / dy.ce.MOD / key) for key in residents['assets']}


def verify():
    manifest = checked_files(STAGE)
    assets = resident_assets()
    if manifest['source'] != source.SV_SOURCE.identity() or assets.keys() & manifest['files'].keys():
        raise ValueError('The city material layer no longer matches its source or is no longer additive')
    added = {key: fit(STAGE / 'romfs' / key) for key in manifest['files']}
    result = fo.check(assets | added, fo.default_stock())
    if result['unreadable'] or any(row['strict'] for row in result['rows']):
        raise ValueError('Mesagoza residents still have strict reference errors')
    return manifest


def material_files(assets, stock, failures):
    from W24_extract import SV_ROOT

    files, originals, pending = {}, {}, {}
    for row in failures:
        for ref in row['missing']:
            if Path(ref).name != ref or not ref.endswith('.trmtr'):
                raise ValueError(f'Unexpected material path {ref}')
            original, = SV_ROOT.glob(f'chara/model_vr/*/{ref}')
            orig = original.relative_to(SV_ROOT).as_posix()
            target, = fo.candidates(row['referrer'], ref)
            pending[target] = orig
    while pending:
        resolved = source.resolve(sorted(set(pending.values())), image=source.SV_SOURCE.romfs)
        fetch, pending = pending, {}
        for target, orig in fetch.items():
            _, raw, error = resolved.get(orig, (None, None, 'missing'))
            if error or raw is None:
                raise ValueError(f'Cannot read Violet material dependency {orig}: {error}')
            files[target] = raw
            originals[target] = orig
            for ref in fo.references(target, raw):
                candidates = fo.candidates(target, ref)
                if any(name in assets or name in files or name in stock for name in candidates):
                    continue
                original, = [p for p in fo.candidates(orig, ref) if (SV_ROOT / p).is_file()]
                pending[candidates[-1]] = original
    return files, originals


def stage():
    assets = resident_assets()
    stock = fo.default_stock()
    result = fo.check(assets, stock)
    failures = [row for row in result['rows'] if row['strict']]
    if len(failures) != 10 or any(not row['referrer'].endswith('.trmmt') for row in failures):
        raise ValueError('The ten Mesagoza resident material referrers changed')
    files, originals = material_files(assets, stock, failures)
    publish(STAGE, files, {'source': source.SV_SOURCE.identity(), 'originals': originals,
                           'referrers': sorted(row['referrer'] for row in failures)})


def mount(packaged, root):
    from W21_runtime import overlay_member

    mods = sorted((packaged / 'mods').iterdir())
    manifest = checked_files(root)
    hosts = {mod for mod in mods if all(fit(mod / 'romfs' / p).is_file() for p in manifest['referrers'])}
    if len(hosts) != 1:
        raise ValueError('The Mesagoza resident material layer needs one resident owner')
    host, = hosts
    for logical, row in manifest['files'].items():
        matches = [fit(mod / 'romfs' / logical) for mod in mods if fit(mod / 'romfs' / logical).is_file()]
        if matches:
            if len(matches) != 1:
                raise ValueError(f'Multiple owners for resident material {logical}')
            dy.ce.verified(matches[0], row)
            continue
        overlay_member(fit(root / 'romfs' / logical), fit(host / 'romfs' / logical), row['sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'check'))
    if parser.parse_args().mode == 'stage' and not STAGE.exists():
        stage()
    report = verify()
    print(f'UM city verified {len(report["referrers"])} referrers, {len(report["files"])} additive members')
