"""Close imported animation dependencies before sealing the W21 RomFS mount."""

from collections import defaultdict
from collections.abc import Mapping
from hashlib import sha256
import json
from pathlib import PurePosixPath

from CI_mesagoza_stage import ANIM_SUFFIXES, animation_references, animation_tree
from W21_inventory import fit, members

MOD = 'ul-anim'
GRAPH_FILES = ANIM_SUFFIXES | {'.trbik', '.trmdt', '.trmdd'}
MOTION_ROOT = 'ik_chara/motion_uq'
EVENT_SUFFIX = '_base_motion_detector.trmdd'


class MountedAnimation(Mapping):
    def __init__(self, roots):
        self.files = {}
        self.graphs = defaultdict(set)
        for label, root in roots:
            graphs = self.graphs[label]
            for relative, source in members(root):
                if relative.suffix not in GRAPH_FILES:
                    continue
                path = relative.as_posix()
                self.files.setdefault(path, []).append(source)
                if relative.suffix == '.tracn':
                    graphs.add(path)

    def __iter__(self):
        return iter(self.files)

    def __len__(self):
        return len(self.files)

    def __contains__(self, path):
        return path in self.files

    def __getitem__(self, path):
        return self.files[path][0].read_bytes()

    def references(self, path, first):
        refs = animation_references(path, first, suffixes=GRAPH_FILES)
        # Different mods can mount the same logical name. Verify every mounted variant.
        for other in self.files.get(path, ())[1:]:
            refs.update(animation_references(path, other.read_bytes(), suffixes=GRAPH_FILES))
        return refs


def roots_in(*layers):
    return [(root.parent.name, root)
            for layer in layers for root in sorted((layer / 'mods').glob('*/romfs'))]


def cast_events(paths, mounted, *, packs, read_za):
    """Restore a converted actor's Z-A event file from its sealed W24 graph donor."""
    missing = {PurePosixPath(path).parent.name: path for path in paths
               if path.startswith(MOTION_ROOT + '/') and path.endswith(EVENT_SUFFIX)}
    if not missing:
        return {}

    repairs = {}
    for manifest in sorted(packs.glob('*/pack-manifest.json')):
        record = json.loads(manifest.read_bytes())
        name = PurePosixPath(record['template']['path']).stem
        target = missing.get(name)
        host = record['graph_host']
        if target != f'{MOTION_ROOT}/{name}/{name[:9]}{EVENT_SUFFIX}' or len(host) != len(name):
            continue
        checks = ('.tracn', '.trmdt')
        current = {}
        for suffix in checks:
            logical = f'{MOTION_ROOT}/{name}/{name[:9]}_base{suffix}'
            row = record['files'].get(logical)
            bodies = {source.read_bytes() for source in mounted.files.get(logical, ())}
            if row and len(bodies) == 1:
                body, = bodies
                if sha256(body).hexdigest() == row['sha256']:
                    current[suffix] = body
        if current.keys() == set(checks):
            if target in repairs:
                raise ValueError(f'Multiple W24 donors for {target}')
            repairs[target] = host, name, current
    stock_paths = {f'{MOTION_ROOT}/{host}/{host[:9]}{suffix}'
                   for host, _, _ in repairs.values() for suffix in ('_base.tracn', '_base.trmdt', EVENT_SUFFIX)}
    stock = read_za(sorted(stock_paths)) if stock_paths else {}
    added = {}
    for target, (host, name, current) in repairs.items():
        base = f'{MOTION_ROOT}/{host}/{host[:9]}'

        def rename(body):
            return body.replace(host.encode(), name.encode()).replace(host[:9].encode(), name[:9].encode())

        source = base + EVENT_SUFFIX
        if stock.get(source) and all(rename(stock.get(base + '_base' + suffix, b'')) == body
                                     for suffix, body in current.items()):
            added[target] = (f'Z-A:{source}', rename(stock[source]), None)
    return added


def plan(roots, stock, fetch=None, repair_cast=None):
    mounted = MountedAnimation(roots)
    graphs = set().union(*mounted.graphs.values())

    def fetch_missing(paths):
        repaired = repair_cast(paths, mounted)
        remaining = sorted(set(paths) - repaired.keys())
        return repaired | (fetch(remaining) if fetch is not None and remaining else {})

    resolver = fetch_missing if repair_cast is not None else fetch
    edges, added = animation_tree(graphs, mounted, resolver, external=stock, read_refs=mounted.references)
    parents = defaultdict(set)
    for path, dependencies in edges.items():
        for dependency in dependencies:
            parents[dependency].add(path)
    affected = set(added)
    pending = list(added)
    while pending:
        for parent in parents[pending.pop()] - affected:
            affected.add(parent)
            pending.append(parent)
    counts = {label: {'graphs': len(seeds), 'repaired': len(seeds & affected)}
              for label, seeds in sorted(mounted.graphs.items())}
    return counts, added


def verify_mount(mount, stock):
    """Fail if any graph in the assembled RomFS lacks an animation dependency."""
    counts, _ = plan(roots_in(mount), stock)
    return counts


def stage(roots, target, stock, fetch, repair_cast=None):
    """Write a combined additive UE-style RomFS and check its full mounted closure."""
    counts, added = plan(roots, stock, fetch, repair_cast)
    if added:
        if fit(target).exists():
            raise FileExistsError(target)
        for logical, (_, body) in sorted(added.items()):
            path = PurePosixPath(logical)
            if path.is_absolute() or '..' in path.parts or ':' in logical or '\\' in logical:
                raise ValueError(f'Invalid animation dependency path: {logical}')
            dest = fit(target / path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as stream:
                stream.write(body)
        plan([*roots, (MOD, target)], stock)
    return counts, added
