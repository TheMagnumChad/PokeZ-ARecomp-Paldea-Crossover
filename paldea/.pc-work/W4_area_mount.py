"""W4 (Claude-2): mount a staged W4 area overlay into a fresh private QA data directory.

mount(data, area='p1_0501') verifies and mounts every file listed in
D:/.../private/claude2/w4-staging/<area>/overlay/overlay-manifest.json into `data`, re-checking
each SHA-256, plus the appended area registry. Returns the metadata rows (same shape as the
other private mounts). Refuses a non-fresh directory or any hash mismatch. The optional
read-only asset mount links sealed resources and still copies scenes and the registry.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W4_area_import import STAGING, SV_SOURCE


def mount(data, area='p1_0501', *, link_readonly_assets=False):
    data = Path(data)
    if not data.is_dir() or (data / 'mods').exists():
        raise ValueError('Expected a fresh private QA data directory')
    root = STAGING / area / 'overlay'
    report = json.loads((root / 'overlay-manifest.json').read_text())
    if report.get('sv_identity') != SV_SOURCE.identity():
        raise ValueError('W4 overlay belongs to a different SV source')
    if link_readonly_assets and os.environ.get('VP_JUNCTION') == '1':   # VP: opt-in only (12-02 incident)
        return _mount_junctions(data, root, report)
    for row in report['files']:
        source = root / row['relative_file']
        if os.environ.get('SR_FAST_STAGE') == '1':   # SR/SV: digest cache (SR_stage_cache.py), same pass/fail
            import SR_stage_cache
            changed = not SR_stage_cache.file_ok(source, row['size'], row['sha256'])
        else:
            body = source.read_bytes()
            changed = len(body) != row['size'] or sha256(body).hexdigest() != row['sha256']
        if changed:
            raise ValueError(f'staged file changed: {row["logical_path"]}')
        target = data / row['relative_file']
        # lead 2026-11-30: long QA labels push some paths past MAX_PATH (260); use the \\?\ form
        long_target = '\\\\?\\' + str(target.resolve())
        os.makedirs(os.path.dirname(long_target), exist_ok=True)
        if link_readonly_assets and target.suffix != '.trscn':
            os.link(source, long_target)
        else:
            shutil.copyfile(source, long_target)
    registry = root / report['registry_file']
    if sha256(registry.read_bytes()).hexdigest() != report['registry_sha256']:
        raise ValueError('staged area registry changed')
    target = data / report['registry_file']
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(registry, target)
    return report['files'], report


def _mount_junctions(data, root, report):
    """VP: same checks, then one junction per staged mod instead of ~157k links/copies. Every manifest row is verified
    (digest cache, batch prefetch); the staged mods dir must hold exactly the manifest's files + registry (cached listing,
    revalidated by dir mtimes), since a junction exposes whatever is there. Writes later go copy-on-write (VP_junction)."""
    import SR_stage_cache
    import VP_junction as J
    rows = report['files']
    SR_stage_cache.prefetch([root / r['relative_file'] for r in rows] + [root / report['registry_file']])
    for row in rows:
        p = root / row['relative_file']
        sig = SR_stage_cache._stat.get(SR_stage_cache._key(p))      # prefetch's stat (None = missing)
        if sig is None or sig[0] != row['size'] or SR_stage_cache.cached_sha(p) != row['sha256']:
            raise ValueError(f'staged file changed: {row["logical_path"]}')
    if SR_stage_cache.cached_sha(root / report['registry_file']) != report['registry_sha256']:
        raise ValueError('staged area registry changed')
    want = {r['relative_file'] for r in rows} | {report['registry_file']}
    have = {'mods/' + r.replace(os.sep, '/') for r in J.listing(root / 'mods')}
    if have != want:
        raise ValueError(f'W4 stage holds files outside its manifest: {sorted(have ^ want)[:3]}')
    J.guard(data)
    for e in sorted(os.scandir(root / 'mods'), key=lambda e: e.name):
        J.junction(data / 'mods' / e.name, e.path)
    return rows, report


if __name__ == '__main__':
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        rows, report = mount(tmp, sys.argv[1] if len(sys.argv) > 1 else 'p1_0501')
        print(json.dumps({'mounted_files': len(rows), 'area': report['area_id'], 'scene': report['scene'],
                          'start_position': report['start_position']}, indent=1))


def mount_all(data, areas):
    """Mount several staged areas together with the combined registry from W4_registry_all.py
    (the per-area registries are skipped because each holds only its own row)."""
    data = Path(data)
    if not data.is_dir() or (data / 'mods').exists():
        raise ValueError('Expected a fresh private QA data directory')
    combined = json.loads((STAGING / '_registry-all' / 'registry-all.json').read_text())
    missing = set(areas) - set(combined['areas'])
    if missing:
        raise ValueError(f'combined registry lacks {sorted(missing)}; rerun W4_registry_all.py (add --legacy for split test areas)')
    rows = []
    for area in areas:
        root = STAGING / area / 'overlay'
        report = json.loads((root / 'overlay-manifest.json').read_text())
        for row in report['files']:
            source = root / row['relative_file']
            target = data / row['relative_file']
            if target.exists():
                if sha256(target.read_bytes()).hexdigest() != row['sha256']:
                    raise ValueError(f'two areas stage different bytes at {row["logical_path"]}')
                continue
            if sha256(source.read_bytes()).hexdigest() != row['sha256']:
                raise ValueError(f'staged file changed: {row["logical_path"]}')
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            rows.append(row)
    registry = STAGING / '_registry-all' / combined['registry_file']
    if sha256(registry.read_bytes()).hexdigest() != combined['sha256']:
        raise ValueError('combined registry changed')
    target = data / combined['registry_file']
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(registry, target)
    return rows, combined
