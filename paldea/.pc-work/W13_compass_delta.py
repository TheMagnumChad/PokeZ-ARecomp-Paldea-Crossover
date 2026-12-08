"""W13: Pokémon Compass 2.1.1.1 as authored row-level deltas applied to the player's own Violet copy.

Design (user decision 2026-11-30, via lead): Compass is built into the launcher, not an extra download. The launcher
never ships Compass's romfs files (they are modified Violet game data). It carries a delta: record-level changes keyed
to Violet rows, which it applies at install time to the player's OWN Violet 4.0.0 copy, producing Compass-equivalent
members on private D:. The local Compass archive is used only (a) to author the delta and (b) as a test oracle.

The delta carries no Violet content: where an op depends on a base value it stores a 16-hex SHA-256 of the canonical
JSON of that value (`base`), never the value. New values and added rows are Compass-authored data. Distributing them
needs the Compass author's permission (W13_compass_integration.md); until then the delta stays on private D:.

Ops (JSON), produced by diff(base, target) on trees decoded with the member's own stock reflection schema:
  {"set": value, "base": h}                  replace a value whose base hash is h
  {"dict": {field: op}}                      patch named fields
  {"keyed": field, "rows": [[key, op]], "remove": [key], "order": [key]?}
                                             list of tables keyed by (field value, occurrence); op may be {"add": row}
  {"seq": [["keep", start, count, h] | ["take", [rows]] | ["patch", start, [ops]]], "base_len": n}
                                             list aligned to base rows with difflib (unkeyed tables, point lists)
Member entries: {"member", "schema", "op"} for changed stock members; {"member", "schema_from", "new": tree} for files
Compass adds next to a stock sibling schema (93 wild-behaviour files). Everything else Compass ships (scenes, Lua,
text, textures, models, ExeFS plugin) is listed in `not_delta` with size and nature, and is never applied or packaged.

Apply: strict (Violet: every base hash must match, else stop) or revalidate (Scarlet: apply only ops whose keys and
base hashes revalidate; report coverage). Verify (Violet + oracle): decode(applied) == decode(Compass member) for every
member (row-for-row); byte equality is reported separately.

Usage (codex 3.12 python, -B, PYTHONIOENCODING=utf-8). Static only: no game, no compiler, no lock.
  W13_compass_delta.py --author [--oracle ZIP]     author delta-NN from the selected Violet + local oracle (dev only)
  W13_compass_delta.py --apply [--config CFG]      apply the delta to the selected SV copy -> private applied stage
  W13_compass_delta.py --verify [--oracle ZIP]     row-for-row check of the applied stage against the oracle
  W13_compass_delta.py --check                     re-derive in memory and compare with both stages (writes nothing)
Tests: W13_compass_delta_test.py (synthetic fixtures only).
"""
from argparse import ArgumentParser
from collections import Counter
from difflib import SequenceMatcher
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from sv_source import PRIVATE
W13 = PRIVATE / 'w13'
DELTA_REV = 'compass-delta-01'
DELTA_DIR = W13 / DELTA_REV
APPLIED_BASE = W13 / 'compass-applied'
COMPASS_VERSION = '2.1.1.1'
COMPASS_SHA256 = '257befef3a7141337480475e668b217bae1e25f5fa6919eacd05f82018bee05e'
COMPASS_GLOB = 'Pokemon_Compass_v2.1.1.1_VIOLET_Standalone-*.zip'
ORACLE_DIR = Path('D:/Games/Paldea')
VALIDATED_EDITIONS = ('violet',)          # editions whose every base hash was checked against the oracle
FORMAT = 'paldea_w13_compass_delta_v1'


# ------------------------------------------------------------------------------------------------ pure delta engine
def canon(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=True)


def h(value):
    return sha256(canon(value).encode()).hexdigest()[:16]


def _scalar(v):
    return isinstance(v, (str, int)) and not isinstance(v, bool)


def row_key(base, target):
    """Best key field for two lists of tables: present and scalar in every row, most unique; strings win ties.
    Identifier strings win over numbers. Keys are (value, occurrence), so a few duplicate stock IDs (TrainerData has three) still align. Returns None
    when no field identifies at least 90% of the rows of each list."""
    rows = base + target
    if not rows or not all(isinstance(r, dict) for r in rows):
        return None
    fields = set(rows[0])
    for r in rows[1:]:
        fields &= set(r)
    best = None
    for f in sorted(fields):
        if not all(_scalar(r[f]) for r in rows):
            continue
        ratios = [len({r[f] for r in side}) / len(side) for side in (base, target) if side]
        if min(ratios) < 0.9:
            continue
        score = (isinstance(rows[0][f], str), min(ratios), -len(f))
        if best is None or score > best[0]:
            best = (score, f)
    return best and best[1]


def keyed(rows, field):
    seen, out = Counter(), []
    for r in rows:
        k = r[field]
        out.append(([k, seen[k]], r))
        seen[k] += 1
    return out


def diff(base, target):
    if base == target and canon(base) == canon(target):
        return None
    if isinstance(base, dict) and isinstance(target, dict) and base.keys() == target.keys():
        return {'dict': {k: d for k in target if (d := diff(base[k], target[k])) is not None}}
    if isinstance(base, list) and isinstance(target, list) and base and target:
        field = row_key(base, target)
        if field is not None:
            b = {canon(k): (k, r) for k, r in keyed(base, field)}
            t = keyed(target, field)
            tkeys = {canon(k) for k, _ in t}
            rows = []
            for k, r in t:
                if canon(k) in b:
                    d = diff(b[canon(k)][1], r)
                    if d is not None:
                        rows.append([k, d])
                else:
                    rows.append([k, {'add': r}])
            remove = [k for ck, (k, _) in b.items() if ck not in tkeys]
            natural = [k for k, _ in keyed(base, field) if canon(k) in tkeys] + \
                      [k for k, _ in t if canon(k) not in b]
            op = {'keyed': field, 'rows': rows, 'remove': remove}
            if [canon(k) for k in natural] != [canon(k) for k, _ in t]:
                op['order'] = [k for k, _ in t]
            return op
        bh, th = [h(r) for r in base], [h(r) for r in target]
        seq = []
        for tag, i1, i2, j1, j2 in SequenceMatcher(None, bh, th, autojunk=False).get_opcodes():
            if tag == 'equal':
                seq.append(['keep', i1, i2 - i1, h(base[i1:i2])])
            elif tag == 'replace' and i2 - i1 == j2 - j1 and all(isinstance(r, (dict, list)) for r in base[i1:i2]):
                seq.append(['patch', i1, [diff(base[i1 + n], target[j1 + n]) for n in range(i2 - i1)]])
            elif tag in ('replace', 'insert'):
                seq.append(['take', target[j1:j2]])
            # 'delete': base rows i1:i2 are dropped (no op)
        return {'seq': seq, 'base_len': len(base)}
    return {'set': target, 'base': h(base)}


class Mismatch(ValueError):
    pass


class Applier:
    """Apply ops. strict=True raises on any base mismatch; otherwise ops that do not revalidate are skipped and
    counted (`applied`/`skipped` leaf counts) so a Scarlet run can report coverage."""

    def __init__(self, strict=True):
        self.strict, self.applied, self.skipped, self.reasons = strict, 0, 0, Counter()

    def _miss(self, reason, n=1):
        if self.strict:
            raise Mismatch(reason)
        self.skipped += n
        self.reasons[reason] += n

    def apply(self, base, op):
        if op is None:
            return base
        if 'set' in op:
            if h(base) != op['base']:
                self._miss('base_hash')
                return base
            self.applied += 1
            return op['set']
        if 'dict' in op:
            if not isinstance(base, dict):
                self._miss('not_a_table', leaves(op))
                return base
            out = dict(base)
            for k, sub in op['dict'].items():
                if k not in out:
                    self._miss('missing_field', leaves(sub))
                    continue
                out[k] = self.apply(out[k], sub)
            return out
        if 'keyed' in op:
            if not isinstance(base, list) or (base and not all(isinstance(r, dict) and op['keyed'] in r for r in base)):
                self._miss('not_keyed_rows', leaves(op))
                return base
            rows = {canon(k): r for k, r in keyed(base, op['keyed'])}
            order = [canon(k) for k, _ in keyed(base, op['keyed'])]
            for k in op['remove']:
                if canon(k) in rows:
                    del rows[canon(k)]
                    order.remove(canon(k))
                    self.applied += 1
                else:
                    self._miss('remove_missing_key')
            for k, sub in op['rows']:
                ck = canon(k)
                if 'add' in sub:
                    if ck in rows:
                        self._miss('added_key_exists')
                        continue
                    rows[ck] = sub['add']
                    order.append(ck)
                    self.applied += 1
                elif ck in rows:
                    rows[ck] = self.apply(rows[ck], sub)
                else:
                    self._miss('changed_key_missing', leaves(sub))
            if 'order' in op:
                want = [canon(k) for k in op['order']]
                wanted = set(want)
                order = [k for k in want if k in rows] + [k for k in order if k not in wanted]
            return [rows[k] for k in order]
        if 'seq' in op:
            if not isinstance(base, list) or len(base) != op['base_len']:
                self._miss('sequence_base_length', leaves(op))
                return base
            for step in op['seq']:
                if step[0] == 'keep' and h(base[step[1]:step[1] + step[2]]) != step[3]:
                    self._miss('sequence_keep_hash', leaves(op))
                    return base
            out = []
            for step in op['seq']:
                if step[0] == 'keep':
                    out.extend(base[step[1]:step[1] + step[2]])
                elif step[0] == 'take':
                    out.extend(step[1])
                    self.applied += 1
                else:
                    out.extend(self.apply(base[step[1] + n], sub) for n, sub in enumerate(step[2]))
            return out
        raise ValueError(f'unknown op {sorted(op)}')


def leaves(op):
    if op is None:
        return 0
    if 'set' in op or 'add' in op:
        return 1
    if 'dict' in op:
        return sum(leaves(s) for s in op['dict'].values())
    if 'keyed' in op:
        return len(op['remove']) + sum(leaves(s) for _, s in op['rows'])
    if 'seq' in op:
        return sum(1 if s[0] == 'take' else sum(leaves(x) for x in s[2]) if s[0] == 'patch' else 0 for s in op['seq'])
    return 0


def summarize(op):
    """Row-level counts for a member op (top-level list ops only)."""
    if op is None:
        return {}
    inner = op
    while 'dict' in inner and len(inner['dict']) == 1:
        inner = next(iter(inner['dict'].values()))
    if 'keyed' in inner:
        added = sum(1 for _, s in inner['rows'] if 'add' in s)
        return {'key': inner['keyed'], 'changed_rows': len(inner['rows']) - added, 'added_rows': added,
                'removed_rows': len(inner['remove']), 'reordered': 'order' in inner}
    if 'seq' in inner:
        kept = sum(s[2] for s in inner['seq'] if s[0] == 'keep')
        taken = sum(len(s[1]) for s in inner['seq'] if s[0] == 'take')
        patched = sum(len(s[2]) for s in inner['seq'] if s[0] == 'patch')
        return {'aligned': 'difflib', 'base_rows': inner['base_len'], 'kept_rows': kept,
                'patched_rows': patched, 'new_rows': taken}
    return {'leaf_ops': leaves(op)}


# ------------------------------------------------------------------------------------------------ member census
def classify(member):
    """Nature of a Compass member that is not a typed table delta."""
    if member.endswith('.bfbs'):
        return 'reflection schema shipped by Compass (checked against the stock/sibling schema)'
    rules = [('exefs/', 'ExeFS plugin code (Compass executable; never used)'),
             ('arc/data.trpfd', 'pack index rewritten so loose files override packs (layout, not content)'),
             ('message/', 'text bank (label-keyed text delta feasible; needs a message writer)'),
             ('script/lua/', 'compiled Lua story/progression script (needs a script bridge, no row keys)'),
             ('world/scene/', 'scene graph (.trscn/.trsog): new/changed placed objects and event scenes'),
             ('world/obj_template/', 'object templates for Compass NPCs and overworld icons'),
             ('appli/tex/', 'UI textures (map tiles, Pokédex thumbnails, icons)'),
             ('appli/data/', 'UI archives (Pokédex details, map top menu, status, title)'),
             ('demo/', 'UI demo assets'),
             ('chara/', 'player hair models'),
             ('pokemon/data/', 'Pokémon model/material folders'),
             ('pokemon/catalog/', 'Pokémon resource catalogue'),
             ('field_graphic/', 'terrain model'),
             ('effect/', 'effects'), ('env/', 'environment lighting'), ('audio/', 'audio banks'),
             ('system/prefetch/', 'prefetch lists'), ('avalon/data/personal_array.bin',
              'personal table (typed by W12_svpersonal text schema; record delta needs a personal writer)'),
             ('world/data/', 'typed table with a decoder limit (unsupported struct member)')]
    for prefix, nature in rules:
        if member.startswith(prefix) or member == prefix:
            return nature
    return 'other'


# ------------------------------------------------------------------------------------------------ archive access
def oracle_path(explicit=None):
    if explicit:
        return Path(explicit)
    if os.environ.get('W13_COMPASS_ORACLE'):
        return Path(os.environ['W13_COMPASS_ORACLE'])
    found = sorted(ORACLE_DIR.glob(COMPASS_GLOB))
    if len(found) != 1:
        raise FileNotFoundError(f'expected one local Compass oracle {COMPASS_GLOB} in {ORACLE_DIR}, found {len(found)}')
    return found[0]


def open_oracle(path=None):
    """The local Compass archive, authenticated by its SHA-256 (test oracle / authoring input only)."""
    from zipfile import ZipFile
    path = oracle_path(path)
    with path.open('rb') as f:
        digest = sha256()
        for chunk in iter(lambda: f.read(1 << 22), b''):
            digest.update(chunk)
    if digest.hexdigest() != COMPASS_SHA256:
        raise ValueError(f'{path.name} is not Compass {COMPASS_VERSION} (SHA-256 mismatch)')
    z = ZipFile(path)
    members = {i.filename[6:]: i.file_size for i in z.infolist()
               if i.filename.startswith('romfs/') and not i.filename.endswith('/')}
    other = {i.filename: i.file_size for i in z.infolist()
             if not i.filename.startswith('romfs/') and not i.filename.endswith('/')}
    return z, members, other


def read_base(paths):
    """{path: bytes|None} from the selected SV copy (sv_source via W4_area_import.resolve)."""
    from W4_area_import import resolve
    got = resolve(sorted(set(paths)), seconds=600, limit=1 << 31)
    return {p: got[p][1] for p in paths}


def schema_for(member):
    return member[:-4] + '.bfbs'


def sibling_candidates(member):
    folder = member.rsplit('/', 1)[0]
    return [f'{folder}/{n:04}_00_00.bfbs' for n in range(1, 1026)]


# ------------------------------------------------------------------------------------------------ author / apply
def author(oracle=None):
    from W9_flat import Schema
    from W9_flat_write import encode
    from sv_source import fixture_or_selected
    source = fixture_or_selected()
    if source.edition != 'violet':
        raise ValueError('Author the Compass delta from a Violet 4.0.0 copy only')
    z, members, other = open_oracle(oracle)
    bins = sorted(m for m in members if m.endswith('.bin') and m.startswith(('world/', 'audio/')))
    base = read_base(bins + [schema_for(m) for m in bins])
    missing = [m for m in bins if base[m] is None]
    siblings = {}
    if missing:
        cands = sorted({c for m in missing for c in sibling_candidates(m)})
        found = read_base(cands)
        for m in missing:
            hit = next((c for c in sibling_candidates(m) if found.get(c) is not None), None)
            if hit:
                siblings[m] = (hit, found[hit])
    entries, not_delta, census = [], [], Counter()
    for m in bins:
        body = z.read('romfs/' + m)
        try:
            if base[m] is None:
                if m not in siblings or base.get(schema_for(m)) is not None:
                    raise ValueError('no stock member or sibling schema')
                schema_path, raw = siblings[m]
                if schema_for(m) in members and z.read('romfs/' + schema_for(m)) != raw:
                    raise ValueError('Compass ships a different reflection schema for this new member')
                schema = Schema(raw)
                tree = schema.decode(body, enum_names=False)
                if schema.decode(encode(schema, tree), enum_names=False) != tree:
                    raise ValueError('sibling schema round-trip differs')
                entries.append({'member': m, 'schema_from': schema_path, 'new': tree,
                                'oracle': {'bytes': len(body), 'sha256': sha256(body).hexdigest(), 'rows_sha256': h(tree)}})
                census['new_member'] += 1
                continue
            if base[schema_for(m)] is None:
                raise ValueError('no stock reflection schema')
            if schema_for(m) in members and z.read('romfs/' + schema_for(m)) != base[schema_for(m)]:
                raise ValueError('Compass changes this reflection schema (layout change; needs a typed port)')
            schema = Schema(base[schema_for(m)])
            a, b = schema.decode(base[m], enum_names=False), schema.decode(body, enum_names=False)
            if schema.decode(encode(schema, b), enum_names=False) != b:
                raise ValueError('Compass rows do not round-trip through the stock schema')
            op = diff(a, b)
            if Applier(strict=True).apply(a, op) != b:
                raise ValueError('delta does not reproduce the Compass rows')
            entries.append({'member': m, 'schema': schema_for(m), 'op': op, 'summary': summarize(op),
                            'base_rows_sha256': h(a),
                            'oracle': {'bytes': len(body), 'sha256': sha256(body).hexdigest(), 'rows_sha256': h(b)}})
            census['identical' if op is None else 'changed'] += 1
        except Exception as why:   # recorded, never silently dropped
            not_delta.append({'member': m, 'bytes': len(body), 'nature': classify(m), 'reason': str(why)[:160]})
            census['not_delta_table'] += 1
    for m, size in sorted(members.items()):
        if m in set(bins):
            continue
        not_delta.append({'member': m, 'bytes': size, 'nature': classify(m)})
        census['not_delta'] += 1
    for m, size in sorted(other.items()):
        not_delta.append({'member': m, 'bytes': size, 'nature': classify(m) if m.startswith('exefs/') else 'package metadata'})
        census['not_delta'] += 1
    delta = {'format': FORMAT, 'revision': DELTA_REV, 'compass_version': COMPASS_VERSION,
             'compass_archive_sha256': COMPASS_SHA256, 'authored_against': {
                 'edition': source.edition, 'identity': source.identity(), 'fixture': source.game is None},
             'validated_editions': list(VALIDATED_EDITIONS), 'contains_game_data': False,
             'contains_compass_authored_values': True, 'distribution_permission': 'pending (Compass author)',
             'entries': entries}
    return delta, sorted(not_delta, key=lambda r: r['member']), dict(census)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    body = (json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=True) + '\n').encode()
    path.write_bytes(body)
    return sha256(body).hexdigest()


def load_delta():
    path = DELTA_DIR / 'compass-delta.json'
    body = path.read_bytes()
    manifest = json.loads((DELTA_DIR / 'manifest.json').read_text(encoding='utf-8'))
    if sha256(body).hexdigest() != manifest['delta_sha256']:
        raise ValueError('compass-delta.json does not match its manifest')
    delta = json.loads(body)
    if delta['format'] != FORMAT:
        raise ValueError('unknown delta format')
    return delta, manifest['delta_sha256']


def apply_delta(source, delta, *, read=read_base):
    """Compass-equivalent members for one SV source. Violet: strict. Scarlet: revalidate and report coverage."""
    from W9_flat import Schema
    from W9_flat_write import encode
    strict = source.edition in VALIDATED_EDITIONS
    paths = set()
    for e in delta['entries']:
        paths.update([e['member'], e.get('schema') or e['schema_from']] if 'op' in e else [e['schema_from']])
    base = read(sorted(paths))
    files, report = {}, []
    for e in delta['entries']:
        m = e['member']
        if 'op' in e and e['op'] is None:
            report.append({'member': m, 'status': 'identical_to_base'})
            continue
        schema_raw = base.get(e.get('schema') or e['schema_from'])
        if schema_raw is None or ('op' in e and base.get(m) is None):
            if strict:
                raise ValueError(f'{m}: base member or schema missing from the selected {source.edition} copy')
            report.append({'member': m, 'status': 'skipped', 'reason': 'base_member_missing'})
            continue
        schema = Schema(schema_raw)
        if 'new' in e:
            tree, applied, skipped, reasons = e['new'], 1, 0, {}
        else:
            a = schema.decode(base[m], enum_names=False)
            if strict and h(a) != e['base_rows_sha256']:
                raise ValueError(f'{m}: selected base rows differ from the authored Violet base')
            ap = Applier(strict=strict)
            tree = ap.apply(a, e['op'])
            applied, skipped, reasons = ap.applied, ap.skipped, dict(ap.reasons)
        body = encode(schema, tree)
        if schema.decode(body, enum_names=False) != tree:
            raise ValueError(f'{m}: encoded rows do not read back')
        files[m] = body
        report.append({'member': m, 'status': 'applied', 'applied_ops': applied, 'skipped_ops': skipped,
                       'skip_reasons': reasons, 'rows_sha256': h(tree), 'bytes': len(body),
                       'sha256': sha256(body).hexdigest(),
                       'rows_equal_oracle': h(tree) == e['oracle']['rows_sha256'],
                       'bytes_equal_oracle': sha256(body).hexdigest() == e['oracle']['sha256']})
    total = sum(r.get('applied_ops', 0) + r.get('skipped_ops', 0) for r in report)
    coverage = {'members_applied': sum(r['status'] == 'applied' for r in report),
                'members_skipped': sum(r['status'] == 'skipped' for r in report),
                'ops_applied': sum(r.get('applied_ops', 0) for r in report), 'ops_total': total,
                'members_rows_equal_oracle': sum(bool(r.get('rows_equal_oracle')) for r in report)}
    return files, report, coverage


def applied_dir(source):
    return source.cache(APPLIED_BASE, 'violet-fixture')


def stage_applied(source, delta, delta_sha):
    dest = applied_dir(source)
    if (dest / 'manifest.json').exists():
        raise FileExistsError(f'{dest} exists; applied stages are sealed (remove only on lead request)')
    files, report, coverage = apply_delta(source, delta)
    for m, body in files.items():
        p = dest / 'romfs' / m
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
    manifest = {'kind': 'w13_compass_applied', 'delta_revision': delta['revision'], 'delta_sha256': delta_sha,
                'edition': source.edition, 'sv_identity': source.identity(), 'fixture': source.game is None,
                'partial': source.edition not in VALIDATED_EDITIONS, 'coverage': coverage,
                'files': {m: {'bytes': len(b), 'sha256': sha256(b).hexdigest()} for m, b in sorted(files.items())},
                'members': report}
    write_json(dest / 'manifest.json', manifest)
    return dest, manifest


def verify(source, oracle=None):
    """Row-for-row comparison of the applied stage with the oracle archive (Violet only)."""
    from W9_flat import Schema
    dest = applied_dir(source)
    manifest = json.loads((dest / 'manifest.json').read_text(encoding='utf-8'))
    delta, _ = load_delta()
    z, _, _ = open_oracle(oracle)
    schemas = read_base(sorted({e.get('schema') or e['schema_from'] for e in delta['entries']}))
    bad, rows_equal, bytes_equal = [], 0, 0
    for e in delta['entries']:
        m = e['member']
        if 'op' in e and e['op'] is None:
            continue
        body = (dest / 'romfs' / m).read_bytes()
        if sha256(body).hexdigest() != manifest['files'][m]['sha256']:
            bad.append({'member': m, 'reason': 'stage_sha'})
            continue
        want = z.read('romfs/' + m)
        schema = Schema(schemas[e.get('schema') or e['schema_from']])
        if schema.decode(body, enum_names=False) == schema.decode(want, enum_names=False):
            rows_equal += 1
        else:
            bad.append({'member': m, 'reason': 'rows_differ'})
        bytes_equal += body == want
    return {'members_checked': rows_equal + len(bad), 'rows_equal': rows_equal, 'bytes_equal': bytes_equal,
            'failures': bad}


def main(argv=None):
    cli = ArgumentParser(description=__doc__.split('\n')[0])
    cli.add_argument('--author', action='store_true')
    cli.add_argument('--apply', action='store_true')
    cli.add_argument('--verify', action='store_true')
    cli.add_argument('--check', action='store_true')
    cli.add_argument('--oracle')
    cli.add_argument('--config')
    args = cli.parse_args(argv)
    if args.config:
        os.environ['AY_CONFIG'] = str(Path(args.config).resolve())
    from sv_source import fixture_or_selected
    if args.author:
        if (DELTA_DIR / 'manifest.json').exists():
            raise FileExistsError(f'{DELTA_DIR} is sealed; author a new revision')
        delta, not_delta, census = author(args.oracle)
        dsha = write_json(DELTA_DIR / 'compass-delta.json', delta)
        nsha = write_json(DELTA_DIR / 'not-delta.json', not_delta)
        by_nature = Counter(r['nature'] for r in not_delta)
        size_nature = Counter()
        for r in not_delta:
            size_nature[r['nature']] += r['bytes']
        manifest = {'kind': 'w13_compass_delta', 'revision': DELTA_REV, 'delta_sha256': dsha,
                    'delta_bytes': (DELTA_DIR / 'compass-delta.json').stat().st_size, 'not_delta_sha256': nsha,
                    'census': census, 'not_delta_by_nature': {k: {'files': v, 'bytes': size_nature[k]}
                                                              for k, v in sorted(by_nature.items())},
                    'members': {e['member']: e.get('summary', {'new_member': True}) for e in delta['entries']},
                    'authored_against': delta['authored_against'],
                    'distribution_permission': delta['distribution_permission']}
        write_json(DELTA_DIR / 'manifest.json', manifest)
        print(json.dumps({'delta_sha256': dsha, 'census': census, 'not_delta_by_nature': manifest['not_delta_by_nature']},
                         indent=1))
    if args.apply:
        delta, dsha = load_delta()
        dest, m = stage_applied(fixture_or_selected(), delta, dsha)
        print(json.dumps({'stage': str(dest), 'edition': m['edition'], 'partial': m['partial'],
                          'coverage': m['coverage']}, indent=1))
    if args.verify:
        print(json.dumps(verify(fixture_or_selected(), args.oracle), indent=1))
    if args.check:
        delta, dsha = load_delta()
        source = fixture_or_selected()
        files, report, coverage = apply_delta(source, delta)
        man = json.loads((applied_dir(source) / 'manifest.json').read_text(encoding='utf-8'))
        same = {m: {'bytes': len(b), 'sha256': sha256(b).hexdigest()} for m, b in sorted(files.items())} == man['files']
        print(json.dumps({'coverage': coverage, 'applied_stage_equal': same}, indent=1))
        return 0 if same else 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
