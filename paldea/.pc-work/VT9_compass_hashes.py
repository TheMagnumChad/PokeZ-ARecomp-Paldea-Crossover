"""VT9: Compass availability decided by per-file hashes on the player's own copy, not by edition (lead ruling 2026-12-04).

compass-delta-01 (sealed) is not edited. `author` writes a NEW revision private/w13/compass-delta-02: the same entries
plus, per entry, `base_file_sha256` (SHA-256 of the Violet base member file) and `schema_sha256` (its reflection
schema). These are hashes only, with no game content, so the distribution rule is unchanged.

Rule: on ANY edition, if every touched base file (members and schemas) hashes equal to the recorded Violet hashes, the
copy is `available: strict`. Apply is strict, and the output equals the Violet-verified output, because the input
bytes are the same and apply is deterministic. Otherwise it is `available: partial`, with the list of differing or
missing files. Partial applies only ops that revalidate (W13's non-strict Applier) and needs the caller's
allow_partial, as today. Only those listed files need a test on that edition.

  python -B VT9_compass_hashes.py author        write compass-delta-02 from compass-delta-01 + the local Violet image
  python -B VT9_compass_hashes.py status        hash status of the selected copy (reads only; prints strict|partial)
  python -B VT9_compass_hashes.py stage         apply delta-02 to the selected copy -> compass-applied-02/<copy> (sealed)
  python -B VT9_compass_hashes.py selftest      local image (strict) + synthetic mismatches (partial); writes nothing
Loader for consumers: VT9_compass_hashes.compass(source, allow_partial=False) -> sv_source.Compass (see the unapplied
patch temp/vt/patches/sv_source-compass-hashes.patch).
"""
import json
import shutil
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W13_compass_delta as W  # noqa: E402

REV = 'compass-delta-02'
DELTA2 = W.W13 / REV
APPLIED2 = W.W13 / 'compass-applied-02'


class NoStage(LookupError):
    pass


def schema_of(e):
    return e.get('schema') or e['schema_from']


def touched(delta):
    paths = set()
    for e in delta['entries']:
        paths.add(schema_of(e))
        if 'op' in e:
            paths.add(e['member'])
    return sorted(paths)


def load2():
    body = (DELTA2 / 'compass-delta.json').read_bytes()
    man = json.loads((DELTA2 / 'manifest.json').read_text(encoding='utf-8'))
    if sha256(body).hexdigest() != man['delta_sha256']:
        raise ValueError('compass-delta-02 does not match its manifest')
    return json.loads(body), man['delta_sha256']


def author(read=W.read_base):
    if (DELTA2 / 'manifest.json').exists():
        raise FileExistsError(f'{DELTA2} is sealed')
    delta, sha1 = W.load_delta()
    base = read(touched(delta))
    entries = []
    for e in delta['entries']:
        e2 = dict(e)
        s = base.get(schema_of(e))
        assert s is not None, f'schema missing in the local Violet image: {schema_of(e)}'
        e2['schema_sha256'] = sha256(s).hexdigest()
        if 'op' in e:
            b = base.get(e['member'])
            assert b is not None, f'member missing in the local Violet image: {e["member"]}'
            e2['base_file_sha256'] = sha256(b).hexdigest()
        entries.append(e2)
    delta2 = dict(delta, revision=REV, entries=entries,
                  derived_from={'revision': W.DELTA_REV, 'delta_sha256': sha1},
                  hash_rule='strict on any edition when every base_file_sha256 and schema_sha256 matches')
    DELTA2.mkdir(parents=True, exist_ok=False)
    dsha = W.write_json(DELTA2 / 'compass-delta.json', delta2)
    shutil.copyfile(W.DELTA_DIR / 'not-delta.json', DELTA2 / 'not-delta.json')
    man = json.loads((W.DELTA_DIR / 'manifest.json').read_text(encoding='utf-8'))
    man.update(revision=REV, delta_sha256=dsha, delta_bytes=(DELTA2 / 'compass-delta.json').stat().st_size,
               derived_from=delta2['derived_from'], hash_rule=delta2['hash_rule'])
    W.write_json(DELTA2 / 'manifest.json', man)
    print(DELTA2, dsha[:12], len(entries), 'entries hashed')


def status(source, delta, read=W.read_base):
    """{'available': 'strict'|'partial', 'edition', 'checked', 'mismatched': [...], 'missing': [...]}"""
    base = read(touched(delta))
    mism, missing, n = [], [], 0
    for e in delta['entries']:
        checks = [(schema_of(e), e['schema_sha256'])]
        if 'op' in e:
            checks.append((e['member'], e['base_file_sha256']))
        for path, want in checks:
            n += 1
            b = base.get(path)
            if b is None:
                missing.append(path)
            elif sha256(b).hexdigest() != want:
                mism.append(path)
    mism, missing = sorted(set(mism)), sorted(set(missing))
    return {'available': 'partial' if mism or missing else 'strict', 'edition': source.edition,
            'checked': n, 'mismatched': mism, 'missing': missing}


def apply(source, delta, st, read=W.read_base):
    """W13.apply_delta, strict whenever the hash status is strict (any edition), else revalidating."""
    saved = W.VALIDATED_EDITIONS
    W.VALIDATED_EDITIONS = (source.edition,) if st['available'] == 'strict' else ()
    try:
        return W.apply_delta(source, delta, read=read)
    finally:
        W.VALIDATED_EDITIONS = saved


def stage(source):
    delta, dsha = load2()
    dest = source.cache(APPLIED2, 'violet-fixture')
    if (dest / 'manifest.json').exists():
        raise FileExistsError(f'{dest} is sealed')
    st = status(source, delta)
    files, report, coverage = apply(source, delta, st)
    for m, body in files.items():
        p = dest / 'romfs' / m
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
    W.write_json(dest / 'manifest.json', {
        'kind': 'w13_compass_applied', 'delta_revision': REV, 'delta_sha256': dsha, 'edition': source.edition,
        'sv_identity': source.identity(), 'fixture': source.game is None, 'partial': st['available'] != 'strict',
        'hash_status': st, 'coverage': coverage,
        'files': {m: {'bytes': len(b), 'sha256': sha256(b).hexdigest()} for m, b in sorted(files.items())},
        'members': report})
    print(dest, st['available'], coverage)


def compass(source=None, *, allow_partial=False):
    """sv_source.compass for a compass-applied-02 stage: strict by hash on any edition; partial needs allow_partial."""
    from sv_source import Compass, CompassUnavailable, fixture_or_selected
    source = source or fixture_or_selected()
    root = source.cache(APPLIED2, 'violet-fixture')
    if not (root / 'manifest.json').is_file():
        raise NoStage(f'no compass-applied-02 stage for this {source.edition} copy')
    man = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    _, dsha = load2()
    if man['delta_sha256'] != dsha or man['sv_identity'] != source.identity() or man['edition'] != source.edition:
        raise CompassUnavailable('The Compass stage belongs to another delta revision or SV copy; re-apply it.')
    if man['partial'] and not allow_partial:
        st = man['hash_status']
        raise CompassUnavailable(
            f'Compass: {len(st["mismatched"]) + len(st["missing"])} of {st["checked"]} base files on this '
            f'{source.edition} copy differ from the recorded hashes ({(st["mismatched"] + st["missing"])[:5]}), so only '
            f'{man["coverage"]["ops_applied"]} of {man["coverage"]["ops_total"]} ops apply. Pass allow_partial=True '
            '(--compass-partial) to use the revalidated subset.')
    return Compass(source, root, man)


def selftest():
    from sv_source import Source, FIXTURE_ROMFS
    delta, _ = (load2() if (DELTA2 / 'manifest.json').exists() else (None, None))
    if delta is None:                                  # not authored yet: hash in memory exactly as `author` would
        d1, _ = W.load_delta()
        base = W.read_base(touched(d1))
        delta = dict(d1, entries=[dict(e, schema_sha256=sha256(base[schema_of(e)]).hexdigest(),
                                       **({'base_file_sha256': sha256(base[e['member']]).hexdigest()} if 'op' in e else {}))
                                  for e in d1['entries']])
    cache = {}

    def read(paths):
        miss = [p for p in paths if p not in cache]
        if miss:
            cache.update(W.read_base(miss))
        return {p: cache[p] for p in paths}
    violet = Source('violet', FIXTURE_ROMFS)
    scarlet_same = Source('scarlet', FIXTURE_ROMFS)     # synthetic Scarlet whose shared files equal Violet's
    ok = True
    st = status(violet, delta, read)
    print('1 local Violet image:', st['available'], st['checked'], 'files checked')
    ok &= st['available'] == 'strict'
    st = status(scarlet_same, delta, read)
    print('2 synthetic Scarlet, identical files:', st['available'])
    ok &= st['available'] == 'strict'
    # pick a small changed member for the apply tests
    ops = [e for e in delta['entries'] if e.get('op') is not None]
    e = min(ops, key=lambda x: len(read([x['member']])[x['member']]))
    sub = dict(delta, entries=[e])
    v_files, _, v_cov = apply(violet, sub, {'available': 'strict'}, read)
    s_files, _, s_cov = apply(scarlet_same, sub, status(scarlet_same, sub, read), read)
    print('3 strict apply on the synthetic Scarlet equals Violet:', s_files == v_files, s_cov)
    ok &= s_files == v_files and s_cov['ops_applied'] == s_cov['ops_total']
    # synthetic mismatch: the member's base is the COMPASS-applied version (rows already changed)
    applied = (W.APPLIED_BASE / 'violet-fixture' / 'romfs' / e['member']).read_bytes()

    def read_mis(paths):
        got = read(paths)
        return {p: (applied if p == e['member'] else b) for p, b in got.items()}
    st = status(scarlet_same, sub, read_mis)
    print('4 synthetic mismatch:', st['available'], st['mismatched'])
    ok &= st['available'] == 'partial' and st['mismatched'] == [e['member']]
    p_files, rep, p_cov = apply(scarlet_same, sub, st, read_mis)
    print('5 partial apply (non-strict, revalidated ops only):', p_cov, rep[0].get('skip_reasons'))
    ok &= p_cov['ops_applied'] < p_cov['ops_total'] or p_files[e['member']] == applied
    try:
        apply(scarlet_same, sub, {'available': 'strict'}, read_mis)
        print('6 strict on a mismatched file: NOT refused'); ok = False
    except Exception as x:
        print('6 strict on a mismatched file refused:', type(x).__name__)
    print('SELFTEST', 'OK' if ok else 'FAIL')
    return ok


if __name__ == '__main__':
    if '--config' in sys.argv:                          # install step: {config_args} (as W13_compass_delta --config)
        import os
        i = sys.argv.index('--config')
        os.environ['AY_CONFIG'] = str(Path(sys.argv[i + 1]).resolve())
        del sys.argv[i:i + 2]
    cmd = sys.argv[1:2]
    if cmd == ['author']:
        author()
    elif cmd == ['status']:
        from sv_source import fixture_or_selected
        print(json.dumps(status(fixture_or_selected(), load2()[0]), indent=1)[:2000])
    elif cmd == ['stage']:
        from sv_source import fixture_or_selected
        stage(fixture_or_selected())
    elif cmd == ['selftest']:
        sys.exit(0 if selftest() else 1)
    else:
        raise SystemExit(__doc__)
