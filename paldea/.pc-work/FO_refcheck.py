"""FO (Claude child, 2026-12-01): static unresolved-reference check over a QA run's mounted layer set.

Generalises the W24g trmmt->trmtr scan. For every layer file of a scanned type it extracts the FlatBuffer strings
(u32 length + ASCII + NUL) that end in a referenced extension and resolves each against the union of the mounted
layers and stock Z-A (data.trpfd FNV-1a 64 hashes + loose RomFS files of the 2.0.2 image; optional --dlc image).

    referrer   references checked
    .trmmt     .trmtr (+ any model/texture name)          material sets
    .trmdl     .trmsh .trmbf .trskl .trmtr .trmmt         model
    .trmsh     .trmbf                                     mesh -> buffer
    .trmtr     .bntx                                      material -> texture
    .trscn     .trmdl .trscn .trsot .trcol .trmmt ...     scene -> model / sub-scene / collision
    .trsot     same as .trscn

A reference resolves if, after stripping a "rom:/" prefix, the path itself or the path relative to the referrer's
folder exists (normalised, "../" allowed). Scenes also accept the "<name>_0.trscn|trsot" variant the loader uses.
The check names files only: a present file can still fail to parse. Layer files that override a stock member are
flagged (override=1) so stock-inherited misses can be told apart.

Usage (read-only; no game, no lock, no compiler):
  FO_refcheck.py --spec <slot-spec.json>   layers from BF_spec_lint.overlay_manifests (works before a run)
  FO_refcheck.py --qa <qa-label>           the run's own mounted tree unified-za-qa/<label>/data/mods/*/romfs
  FO_refcheck.py --root <dir> [...]        explicit romfs roots (first wins), e.g. a stage's overlay/mods/x/romfs
  options: --dlc <romfs.bin|folder>  --json <out>  --limit N (rows printed, default 40)  --baseline <label|json>
  FO_refcheck.py --self-test
Exit 1 on any unreadable input, on any model-chain (strict) miss, or with --baseline <run that loaded> on any scene miss that run lacked.
Scene-string misses alone are advisory: passing W4 worlds read Violet scenes with thousands of dangling strings.
Report: D:/.../private/FO/<name>.json unless --json given.
"""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = PRIVATE / 'FO'
QA = PRIVATE / 'unified-za-qa'

MODEL = ('.trmdl', '.trmsh', '.trmbf', '.trskl', '.trmtr', '.trmmt', '.bntx')
SCENE = ('.trscn', '.trsot', '.trcol', '.tracn', '.trmdl', '.trmmt', '.trpokecfg', '.trskl')
REFS = {'.trmmt': MODEL, '.trmdl': MODEL, '.trmsh': ('.trmbf',), '.trmtr': ('.bntx',),
        '.trscn': SCENE, '.trsot': SCENE}
STRICT = ('.trmmt', '.trmdl', '.trmsh', '.trmtr')
FLAT_STRING = re.compile(rb'[\x20-\x7e]{4,255}\x00')
M64 = (1 << 64) - 1


def fnv(text):
    h = 0xCBF29CE484222645
    for c in text.encode():
        h = ((h ^ c) * 0x100000001B3) & M64
    return h


def flat_strings(raw):
    """FlatBuffer strings only: the u32 before the bytes is their length (drops incidental ASCII runs)."""
    for m in FLAT_STRING.finditer(raw):
        start, end = m.start(), m.end() - 1
        # a run may begin inside the length word or earlier text: try each start whose length prefix matches
        for s in range(start, max(start, end - 3)):
            if s >= 4 and struct.unpack_from('<I', raw, s - 4)[0] == end - s:
                yield raw[s:end].decode('ascii')
                break


def references(name, raw):
    exts = REFS.get(PurePosixPath(name).suffix.lower())
    if not exts:
        return []
    return sorted({s for s in flat_strings(raw) if s.lower().endswith(exts)})


def candidates(referrer, ref):
    ref = ref.replace('\\', '/')
    for prefix in ('rom://', 'rom:/', 'rom:'):
        if ref.startswith(prefix):
            ref = ref[len(prefix):]
            break
    ref = ref.lstrip('/')
    folder = posixpath.dirname(referrer)
    out = []
    if '/' in ref and not ref.startswith('.'):
        out.append(posixpath.normpath(ref))
    out.append(posixpath.normpath(posixpath.join(folder, ref)))
    if ref.endswith(('.trscn', '.trsot')):
        stem, ext = posixpath.splitext(out[-1])
        out.append(stem + '_0' + ext)
    return [c for c in dict.fromkeys(out) if not c.startswith('..')] or out[:1]


# ------------------------------------------------------------------ stock

def trpfd_hashes(raw):
    """data.trpfd root field 0: vector of u64 file hashes."""
    root = struct.unpack_from('<I', raw, 0)[0]
    vt = root - struct.unpack_from('<i', raw, root)[0]
    first = struct.unpack_from('<H', raw, vt + 4)[0]
    vec = root + first + struct.unpack_from('<I', raw, root + first)[0]
    n = struct.unpack_from('<I', raw, vec)[0]
    return set(struct.unpack_from(f'<{n}Q', raw, vec + 4))


class Stock:
    def __init__(self, images):
        self.hashes, self.loose, self.sources = set(), set(), []
        for image in images:
            image = Path(image)
            if image.is_dir() and (image / 'romfs.bin').is_file():
                image = image / 'romfs.bin'
            if image.is_dir():
                self.loose.update(p.relative_to(image).as_posix() for p in image.rglob('*') if p.is_file())
                fd = image / 'arc/data.trpfd'
                if fd.is_file():
                    self.hashes |= trpfd_hashes(fd.read_bytes())
            else:
                from probe_world_resources import index_romfs
                rows = {r['path']: r for r in index_romfs(image)}
                self.loose.update(rows)
                if 'arc/data.trpfd' in rows:
                    with image.open('rb') as f:
                        f.seek(rows['arc/data.trpfd']['offset'])
                        self.hashes |= trpfd_hashes(f.read(rows['arc/data.trpfd']['size']))
            self.sources.append(str(image))

    def __contains__(self, path):
        return path in self.loose or fnv(path) in self.hashes


def default_stock(dlc=None):
    from BI_items import IMAGES
    return Stock([IMAGES['za'], *([dlc] if dlc else [])])


# ------------------------------------------------------------------ layers

def manifest_rows(path, prefix):
    """(logical path, source file) rows of one overlay manifest, as BF_spec_lint reads it."""
    m = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    rows, base = m['files'], Path(path).parent
    if prefix == 'uf-dy-city':
        from CE_transitions import MOD
        from UF_replay import city_members

        for relative in city_members(m)[1]:
            if relative.startswith(MOD):
                yield relative.removeprefix(MOD), base / relative
    elif prefix == 'uf-ce-stage':
        from CE_transitions import ACADEMY_FILES, CITY, MOD, read_w4

        city_root, _ = read_w4(CITY)
        for row in rows:
            if row['path'].startswith(MOD):
                yield row['path'].removeprefix(MOD), base / row['path']
        for key, source in (('academy_assets', ACADEMY_FILES), ('city_assets', city_root / MOD)):
            for row in m[key]:
                yield row['target'], source / row['path']
    elif isinstance(rows, list):
        for r in rows:
            rel = r['relative_file']
            yield r.get('logical_path') or ('/' + rel).split('/romfs/', 1)[-1], base / rel   # W12-02 rows: 'romfs/...'
    elif isinstance(rows, dict):
        mod = Path(m['base_mod_romfs']).parent.name if 'base_mod_romfs' in m else m.get('mod')
        romfs = base / 'romfs'
        has_loose_romfs = bool(prefix and Path(prefix).name == 'romfs' and romfs.is_dir())
        for rel in rows:
            if prefix == 'qf-stage':
                mod, logical = rel.split('/', 1)
                yield logical, base / 'mods' / mod / 'romfs' / logical
            elif rel.startswith('mods/'):
                yield rel.split('/romfs/', 1)[-1], base / rel
            elif rel.startswith('romfs/') and prefix and not has_loose_romfs:
                yield rel.removeprefix('romfs/'), base / rel
            elif prefix is None and mod:
                yield rel, base / 'mods' / mod / 'romfs' / rel
            elif has_loose_romfs:
                yield rel, romfs / rel
            else:
                yield rel, base / rel


def layers_from_spec(spec_path):
    import BF_spec_lint as bf
    spec = bf.read_object(Path(spec_path))
    env = spec.get('env', {}) or {}
    cwd = Path(spec.get('cwd') or HERE)
    plans = [a for a in spec['command'] if a.lower().endswith('.json')]
    files, sources = {}, []
    for plan_arg in plans:
        plan_path = Path(plan_arg) if Path(plan_arg).is_absolute() else cwd / plan_arg
        plan = bf.read_object(Path(plan_path))
        area = plan.get('le_kn_room')
        if area is not None:
            from LE_room_run import PRIVATE, ROOMS
            if area != ROOMS.get(plan.get('label')):
                raise ValueError('Unexpected KN room for replay label')
            root = PRIVATE / 'kn-03' / area
            manifest = root / 'manifest.json'
            sources.append(str(manifest))
            for logical in bf.read_object(manifest)['files']:
                files.setdefault(logical, root / 'romfs' / logical)
        for manifest, prefix in bf.overlay_manifests(plan, env):
            if not Path(manifest).is_file():
                sources.append(f'MISSING MANIFEST {manifest}')
                continue
            sources.append(str(manifest))
            for logical, src in manifest_rows(manifest, prefix):
                files.setdefault(logical, src)          # first manifest wins (lint order)
        layer_map = plan.get('fo_host', {}).get('layers') or {}
        ingredient = layer_map.get('w6c_ingredient')
        if ingredient in ('UK_open', 'UR_open'):
            from UK_open import cast_files

            for logical, (src, _) in cast_files().items():
                files.setdefault(logical, src)
        if ingredient in ('TZ_open', 'UK_open', 'UR_open'):
            from TZ_open import city_reference, room_reference
            from TZ_cast import inputs

            for reference in (city_reference(), room_reference(), inputs()[2]):
                for logical, (src, _) in reference.items():
                    files.setdefault(logical, src)
    return files, sources


def layers_from_roots(roots):
    from W21_inventory import fit, long_name
    files = {}
    for root in roots:
        root = Path(root)
        base = long_name(root)             # composed layers can pass MAX_PATH
        for dirpath, _, names in os.walk(base):
            for n in names:
                rel = Path(dirpath[len(base):].lstrip('\\/'), n)
                files.setdefault(rel.as_posix(), fit(root / rel))
    return files, [str(r) for r in roots]


def layers_from_qa(label):
    mods = QA / label / 'data' / 'mods'
    roots = sorted(p / 'romfs' for p in mods.iterdir() if (p / 'romfs').is_dir()) if mods.is_dir() else []
    if not roots:
        raise SystemExit(f'{mods}: no mounted romfs layers (the run cleaned its tree?) - use --spec')
    return layers_from_roots(roots)


# ------------------------------------------------------------------ check

def strict(referrer):
    """Model-chain referrers (trmmt/trmdl/trmsh/trmtr): a miss here is a defect (W24g). Scene strings are advisory:
    passing W4 worlds (fk-poco, fk-hill) read Violet unity_output scenes with thousands of dangling object strings."""
    return PurePosixPath(referrer).suffix.lower() in STRICT


def check(files, stock):
    have = set(files)
    scanned, refs, missing = 0, 0, defaultdict(list)
    by_kind = defaultdict(int)
    unreadable = []
    for logical, src in sorted(files.items()):
        if PurePosixPath(logical).suffix.lower() not in REFS:
            continue
        try:
            raw = Path(src).read_bytes()
        except OSError as e:
            unreadable.append(f'{logical}: {e}')
            continue
        scanned += 1
        for ref in references(logical, raw):
            refs += 1
            if any(c in have or c in stock for c in candidates(logical, ref)):
                continue
            kind = PurePosixPath(logical).suffix + '->' + PurePosixPath(ref).suffix
            by_kind[kind] += 1
            missing[logical].append(ref)
    rows = [{'referrer': k, 'override': int(k in stock), 'strict': int(strict(k)), 'missing': v}
            for k, v in sorted(missing.items())]
    return {'layer_files': len(files), 'scanned': scanned, 'references': refs,
            'missing_refs': sum(len(v) for v in missing.values()), 'referrers_with_missing': len(missing),
            'strict_missing': sum(len(r['missing']) for r in rows if r['strict']),
            'by_kind': dict(sorted(by_kind.items())), 'unreadable': unreadable, 'rows': rows}


def load_baseline(value):
    """A report JSON, or a QA label / spec whose report this tool already wrote under OUT."""
    for path in (Path(value), OUT / f'qa-{value}.json', OUT / f'spec-{Path(value).stem}.json'):
        if path.is_file():
            return {m for r in json.loads(path.read_text(encoding='utf-8'))['rows'] for m in r['missing']}
    raise SystemExit(f'baseline {value}: no report (run FO_refcheck on it first)')


def apply_baseline(result, benign):
    """Scene rows keep only references the baseline never missed; strict rows are never excused."""
    rows = []
    for r in result['rows']:
        left = r['missing'] if r['strict'] else [m for m in r['missing'] if m not in benign]
        if left:
            rows.append({**r, 'missing': left})
    result['baseline_new_scene_refs'] = sum(len(r['missing']) for r in rows if not r['strict'])
    result['rows'] = rows
    return result


def failing(result, baseline):
    return bool(result["unreadable"] or result["strict_missing"] or (baseline and result["baseline_new_scene_refs"]))


def run(files, sources, name, dlc=None, out=None, limit=40, baseline=None, *, stock=None):
    result = check(files, default_stock(dlc) if stock is None else stock)
    result = {'name': name, 'sources': sources, **result}
    if baseline:
        result['baseline'] = baseline
        result = apply_baseline(result, load_baseline(baseline))
    out = Path(out) if out else OUT / f'{name}{"-vs-" + Path(baseline).stem if baseline else ""}.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1) + chr(10), encoding='utf-8')
    short = {k: v for k, v in result.items() if k not in ('rows', 'sources', 'unreadable')}
    short['unreadable'] = len(result['unreadable'])
    short['report'] = str(out)
    print(json.dumps(short, indent=1))
    shown = sorted(result['rows'], key=lambda r: -r['strict'])[:limit]
    for row in shown:
        print(f"  {'STRICT ' if row['strict'] else 'scene  '}{row['referrer']}{' (override)' if row['override'] else ''}: "
              f"{', '.join(row['missing'][:4])}" + (f" (+{len(row['missing']) - 4})" if len(row['missing']) > 4 else ''))
    return result


def deep_problems(spec_path, limit=5):
    """BF_spec_lint --deep hook: one problem per model-chain referrer with a missing reference (first `limit`).
    Scene strings are not linted (advisory; see strict())."""
    files, _ = layers_from_spec(spec_path)
    if not files:
        return []
    rows = [r for r in check(files, default_stock())['rows'] if r['strict']]
    lines = [f"unresolved reference: {r['referrer']} -> {', '.join(r['missing'][:3])}" for r in rows[:limit]]
    if len(rows) > limit:
        lines.append(f'unresolved reference: {len(rows) - limit} more model files (FO_refcheck.py --spec {spec_path})')
    return lines


def self_test():
    def flat(s):
        b = s.encode()
        return struct.pack('<I', len(b)) + b + b'\0'
    raw = b'\x10\x00\x00\x00' + flat('tr0680_00_drs02.trmtr') + flat('normal') + b'junk.trmtr\0' + flat('a.trmtr')
    assert references('m/x/tr4145_00.trmmt', raw) == ['a.trmtr', 'tr0680_00_drs02.trmtr'], references('m/x/a.trmmt', raw)
    assert candidates('m/x/a.trmtr', '../../shared/t.bntx') == ['shared/t.bntx']
    assert candidates('m/x/a.trmtr', 'rom:/m/y/t.bntx')[0] == 'm/y/t.bntx'
    assert candidates('w/s/p.trscn', 'q.trscn') == ['w/s/q.trscn', 'w/s/q_0.trscn']
    stock = Stock([])
    stock.loose.add('m/x/a.trmtr')
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'tr4145_00.trmmt'
        p.write_bytes(raw)
        res = check({'m/x/tr4145_00.trmmt': p}, stock)
        assert failing(res, None)
        missing_file = check({'m/x/example.trmdl': Path(tmp) / 'missing.trmdl'}, stock)
        assert missing_file['strict_missing'] == 0 and len(missing_file['unreadable']) == 1
        assert failing(missing_file, None) and failing(apply_baseline(missing_file, set()), 'baseline')
        p.write_bytes(flat('scene-child.trscn'))
        advisory = check({'scene.trscn': p}, stock)
        assert advisory['missing_refs'] == 1 and not failing(advisory, None)
        stock.loose.add('scene-child.trscn')
        resolved = check({'scene.trscn': p}, stock)
        assert resolved['missing_refs'] == 0 and not failing(resolved, None)
    assert res['rows'] == [{'referrer': 'm/x/tr4145_00.trmmt', 'override': 0, 'strict': 1, 'missing': ['tr0680_00_drs02.trmtr']}], res
    assert fnv('a') == 0xaf66bc4c8606cf2c   # the game's offset basis ...2645 (not ...2325), as content_mod
    return 'ok'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--spec', type=Path)
    g.add_argument('--qa')
    g.add_argument('--root', type=Path, nargs='+')
    g.add_argument('--self-test', action='store_true')
    ap.add_argument('--stock-root', type=Path, action='append',
                    help='explicit unpacked stock directory; repeat for DLC, used with --root and --json')
    ap.add_argument('--dlc', type=Path)
    ap.add_argument('--json', type=Path)
    ap.add_argument('--limit', type=int, default=40)
    ap.add_argument('--baseline', help='report JSON or QA label of a run that loaded: excuses its scene misses')
    a = ap.parse_args()
    stock = None
    if a.stock_root:
        if not a.root or not a.json or a.dlc:
            ap.error('--stock-root requires --root and --json; add DLC with another --stock-root')
        if not all(root.is_dir() and not (root / 'romfs.bin').is_file() for root in a.stock_root):
            ap.error('--stock-root must be an unpacked directory')
        stock = Stock(a.stock_root)
    if a.self_test:
        print(self_test())
        return 0
    if a.spec:
        files, sources = layers_from_spec(a.spec)
        name = 'spec-' + a.spec.stem
    elif a.qa:
        files, sources = layers_from_qa(a.qa)
        name = 'qa-' + a.qa
    else:
        files, sources = layers_from_roots(a.root)
        name = 'roots-' + a.root[0].parent.name
    result = run(files, sources, name, a.dlc, a.json, a.limit, a.baseline, stock=stock)
    return int(failing(result, a.baseline))


if __name__ == '__main__':
    raise SystemExit(main())
