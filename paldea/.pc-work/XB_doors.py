"""Derive XB's base-game door stage and remove placeholder rooms from its companions."""
from argparse import ArgumentParser
import os
import re
from tempfile import TemporaryDirectory

import CE_transitions as ce
import UF_doors as uf
import UV_doors as uv

STAGE = uv.STAGE.with_name('oy-doors-05')
CENTER_ROUTES = {f'center-{index:02}' for index in range(2, 6)}


def prune_registry(data, removed):
    from add_delibird_form_data import FB, Front, new_root
    from probe_world_resources import _Budget, _Reader
    from za_academy_area_registry import info_name

    def rows(body):
        reader = _Reader(memoryview(body), _Budget())
        return {at: info_name(reader.table(at).child(0, required=True), 0)
                for at in reader.root.vector(0, 256, required=True)}

    initial = rows(data)
    expected = [name for name in initial.values() if name not in removed]
    if set(initial.values()) & removed != removed:
        raise ValueError('XB expected all placeholder registry rows')
    front, labels = Front(data), {}
    new_root(FB(data), front, labels, [at for at, name in initial.items() if name not in removed])
    body = front.done(labels, 'root')
    if list(rows(body).values()) != expected:
        raise ValueError('XB registry row order changed')
    return body


def stage_ingredients():
    import DY_mesagoza as city
    from DN_terarium import long_path

    old_ce = ce.read_json(ce.LEGACY_BASE / 'manifest.json')
    registry = old_ce['registry_file']
    centers = {row['destination'] for rows in old_ce['doors'].values() for row in rows
               if row['route'] in CENTER_ROUTES and row['destination'].startswith('p1_ce')}
    if len(centers) != 4:
        raise ValueError('XB expected four Center rooms')

    for base, name in ((ce.LEGACY_BASE, 'xb-ce-01'), (city.STAGE, 'xb-city-01')):
        out = STAGE.with_name(name)
        if out.exists():
            raise ValueError(f'XB ingredient already exists: {out}')
        report = ce.read_json(base / 'manifest.json')
        is_city = base == city.STAGE
        removed = centers | {f'p1_dm{i:02}' for i in range(len(report.get('menu_stubs', ())))}
        losers = re.compile(r'/(?:' + '|'.join(sorted(removed)) + r')(?:_|/)')
        if is_city:
            report.update(menu_stubs=[], native_verified=False)
            report['ce_manifest'] = ce.digest((STAGE.with_name('xb-ce-01') / 'manifest.json').read_bytes())
        else:
            report['registered_rooms'] = [area for area in report['registered_rooms'] if area not in removed]
            report['doors'] = {
                area: [row for row in rows if row['route'] not in CENTER_ROUTES]
                for area, rows in report['doors'].items() if area not in removed
            }
        leaves = {path for area in (ce.WORLD, ce.CITY) for path in ce.aliases(ce.MOD + ce.leaf_path(area))}
        files = report['files']
        entries = files.items() if is_city else ((row['path'], row) for row in files)
        kept = {}
        with TemporaryDirectory(prefix='xb-', dir=out.parent) as scratch:
            pending = type(out)(scratch) / out.name
            for logical, row in entries:
                if losers.search(logical):
                    continue
                source, target = long_path(base / logical), long_path(pending / logical)
                target.parent.mkdir(parents=True, exist_ok=True)
                if logical == registry or logical in leaves:
                    data = source.read_bytes()
                    if logical == registry:
                        data = prune_registry(data, removed)
                    else:
                        objects = ce.scene.parse(data)['objects']
                        objects = [obj for obj in objects if ce.scene._str(
                            payload := ce.door_blob(obj, 'trinity_GluePlugin')['payload'],
                            ce.scene._ref(payload, ce.door_link_fields(payload)[1])
                        ) not in removed]
                        data = ce.leaf(objects)
                    target.write_bytes(data)
                    row = {**row, 'sha' if is_city else 'sha256': ce.digest(data)}
                    if 'size' in row:
                        row['size'] = len(data)
                else:
                    os.link(source, target)
                kept[logical] = row
            report['files'] = kept if is_city else list(kept.values())
            (pending / 'manifest.json').write_bytes(ce.json_bytes(report))
            pending.rename(out)
        print(f'XB {out.name} omitted {len(removed)} stub rooms and kept {len(kept)} files')


def build():
    report = uf.staged(uv.STAGE)
    assets = {name: (uv.STAGE / 'romfs' / name, row) for name, row in report['files'].items()}
    audit = (uv.STAGE / 'audit.md').read_bytes()
    if (report['reciprocal'], report['return_only'], len(report['routes'])) != (38, 14, 22):
        raise ValueError('Door census changed; recheck the XB disposition table')
    report['revision'] = STAGE.name
    report['base_revision'] = uv.STAGE.name
    return assets, {}, audit, report


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'check', 'ingredients'))
    mode = parser.parse_args().mode
    if mode == 'ingredients':
        stage_ingredients()
    else:
        uv.stage(STAGE, check=mode == 'check', builder=build)
