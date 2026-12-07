"""Stage W20 moves-05: moves-04 plus the missing bullet rows of stock timelines, minus the doubles-only moves.

1. Where Z-A ships a timeline for a new move's ID the CO rule keeps it, and that timeline fires a stock bullet ID
   with no bullet_param row. For each such ID one row is added under that ID: a clone of the move's own cloned donor
   bullet (the one the donor's timeline fires; the damaging one if it fires two), carrying the SV visual.
2. Moves whose SV effect only exists in a double battle are dropped again (disabled, in no learnset/TM/reminder list).

  python -B W20_moves05.py --reference --check     build in memory, print counts
  python -B W20_moves05.py --reference             stage private/w20/moves-05 (refuses a different manifest)
  python -B W20_moves05.py --verify                readback, bullet closure, disabled moves, CO rule, FO_refcheck
Static only: no game, no compiler, no lock. moves-04 is not touched.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import BO_moves as bo  # noqa: E402
import W20_moves03 as W  # noqa: E402
import W20_moves03_check as C  # noqa: E402
import W20_moves04 as M4  # noqa: E402

STAGE = W.PRIVATE / 'w20/moves-05'
MOD = 'w20m5'
KIND = 'w20-moves-05'
BULLETS = bo.TABLES['bullet_param']
# SV effect needs a partner: it fails in a single battle, or its only possible target is the foe, whom it helps.
DOUBLES_ONLY = {
    270: 'Helping Hand: boosts an ally\'s attack; fails without one.',
    505: 'Heal Pulse: heals the target; in singles that is the foe.',
    597: 'Aromatic Mist: raises an ally\'s Sp. Def; fails without one.',
    666: 'Floral Healing: heals the target; in singles that is the foe.',
    777: 'Decorate: raises the target\'s Attack and Sp. Atk; in singles that is the foe.',
    811: 'Coaching: raises allies\' Attack and Defense, not the user\'s; fails without one.',
    913: 'Dragon Cheer: raises allies\' critical-hit ratio, not the user\'s; fails without one.',
}


def decode(files, key):
    path = bo.TABLES[key]
    schema = bo.Schema(files[path + '.bfbs'])
    value = schema.decode(files[path + '.bin'], enum_names=False)
    return schema, value, [g['root'][0] for g in value['values']]


def fired(raw):
    """BulletIDs a timeline fires, in command order, without repeats."""
    return list(dict.fromkeys(a['BulletID'][0] for _, _, a in bo.timeline_args(raw)
                              if 'BulletID' in a and a['BulletID'][0] > 0))


def closure(rows, root):
    seen, queue = [], [root]
    while queue:
        b = queue.pop(0)
        if b > 0 and b not in seen and b in rows:
            seen.append(b)
            queue += [rows[b][k] for k in bo.CHILDREN]
    return seen


def sv_object(path, move):
    name = W.wrap_name(path, move)
    return f'{W.SV_OBJ}/{name}_/{name}.trsot'


def bullet_rows(report, files, za):
    """One row per missing stock BulletID. files: logical path -> bytes (tables + their bfbs); za: logical -> bytes."""
    _, _, brows = decode(files, 'bullet_param')
    _, _, arows = decode(files, 'attack_param')
    rows = {r['bulletId']: r for r in brows}
    attack = {r['attackId']: r['wazaId'] for r in arows}
    moves = {m['move']: m for m in report['moves']}
    added, log = [], []
    for path in report['co_rule']['dropped_timelines']:
        move = int(path.rsplit('/', 1)[-1][2:-6])
        missing = [b for b in fired(za[path]) if b not in rows]
        if not missing or move in DOUBLES_ONLY:
            continue
        m = moves[move]
        keys = {int(k): v for k, v in m['bullet_keys'].items()}
        roots = [keys[b] for b in fired(za[bo.timeline(m['donor'])])]
        damaging = [b for b in roots if attack[rows[b]['attackId']] == move]
        base = damaging[0] if damaging else roots[0]
        assert len(missing) == 1, (move, missing)      # every stock timeline here fires one bullet
        row = dict(rows[base], bulletId=missing[0])
        sv = m['visual'] == 'sv' and sv_object(m['sv_main'], move)

        def shows(template):
            return bool(template) and (template.startswith(W.SV_OBJ) if sv else template != W.EMPTY)

        chain = [row['objectTemplatePath']] + [rows[b]['objectTemplatePath'] for k in bo.CHILDREN
                                               for b in closure(rows, row[k])]
        how = 'own'
        if not any(shows(t) for t in chain):
            # The visual sat on the donor's second fired bullet (or nowhere): move it onto this one.
            other = [rows[b]['objectTemplatePath'] for r in roots if r != base for b in closure(rows, r)]
            template = next((t for t in other if shows(t)), sv)
            if template:
                row['objectTemplatePath'], how = template, 'moved'
            else:
                how = 'donor-empty'
        added.append(row)
        log.append(dict(move=move, bullet=missing[0], cloned_from=base, donor=m['donor'], visual=m['visual'],
                        damaging=bool(damaging) or any(attack[rows[b]['attackId']] == move
                                                       for b in closure(rows, base)),
                        template=row['objectTemplatePath'], template_source=how))
    assert len({r['bulletId'] for r in added}) == len(added)
    return added, log


def build(config=None, **kw):
    for i in DOUBLES_ONLY:
        M4.BEHAVIOUR.pop(i, None)
        M4.EFFECT.pop(i, None)
    M4.MOD, M4.KIND = MOD, KIND
    out, report, ledger, trainer = M4.build(config, **kw)
    logical = {f['relative_file']: f['logical_path'] for f in report['files']}
    by_path = {logical[k]: v for k, v in out.items()}
    for i, why in DOUBLES_ONLY.items():
        d = ledger['decisions'][str(i)] if str(i) in ledger['decisions'] else ledger['decisions'][i]
        assert d['status'] == 'dropped', (i, d['status'])
        d['reason'] = f'Doubles-only in SV; doubles become singles (user decision), so it is disabled. {why}'
    inp = W.Inputs(config)
    need = report['co_rule']['dropped_timelines']
    donors = sorted({bo.timeline(m['donor']) for m in report['moves']})
    za = inp.za([*need, *donors, BULLETS + '.bfbs', bo.TABLES['attack_param'] + '.bfbs'])
    tables = {s + e: by_path.get(s + e, za.get(s + e)) for s in (BULLETS, bo.TABLES['attack_param'])
              for e in ('.bin', '.bfbs')}
    added, log = bullet_rows(report, tables, za)
    schema, value, old = decode(tables, 'bullet_param')
    # Nothing already refers to the new IDs, so no existing bullet graph changes.
    taken = {r[k] for r in old for k in ('bulletId', *bo.CHILDREN)}
    assert not taken & {r['bulletId'] for r in added}
    by_path[BULLETS + '.bin'] = bo.append_groups(tables[BULLETS + '.bin'], schema, value, added)
    rel = {p: f'mods/{MOD}/romfs/{p}' for p in by_path}
    report.update(files=[dict(logical_path=p, relative_file=rel[p], size=len(v), sha256=W.digest(v))
                         for p, v in sorted(by_path.items())],
                  moves05=dict(stock_bullets=log, doubles_only={str(k): v for k, v in DOUBLES_ONLY.items()}))
    trainer['kind'] = 'w20-trainer-waza-05'
    return {rel[p]: v for p, v in by_path.items()}, report, ledger, trainer


def stage(config=None, check_only=False):
    files, report, ledger, trainer = build(config)
    manifest = (json.dumps(report, indent=1) + '\n').encode()
    files['overlay-manifest.json'] = manifest
    files['W20_ledger.json'] = (json.dumps(ledger, indent=1) + '\n').encode()
    files['trainer-waza-05.json'] = (json.dumps(trainer, indent=1) + '\n').encode()
    log = report['moves05']['stock_bullets']
    print(json.dumps(dict(counts=report['counts'], files=len(report['files']), bullets_added=len(log),
                          by_source=dict(Counter(r['template_source'] for r in log)),
                          by_visual=dict(Counter(r['visual'] for r in log)),
                          without_damage=[r['move'] for r in log if not r['damaging']],
                          manifest=W.digest(manifest))))
    if check_only:
        return report
    dest = STAGE if not config else STAGE.with_name(f"moves-05-{report['source_edition']}-{W.digest(manifest)[:12]}")
    if dest.exists():
        if (dest / 'overlay-manifest.json').read_bytes() != manifest:
            raise ValueError(f'{dest} exists with a different manifest; move it aside before restaging')
    else:
        with TemporaryDirectory(dir=dest.parent, prefix='W20M5_') as tmp:
            pending = Path(tmp) / 'stage'
            for key, data in files.items():
                path = pending / key
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(data)
            pending.rename(dest)
    assert {p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()} == set(files)
    assert all((dest / k).read_bytes() == v for k, v in files.items())
    assert not C.co_rule(dest)['violations']
    return report


def verify():
    from FO_refcheck import check as refs, default_stock

    raw = (STAGE / 'overlay-manifest.json').read_bytes()
    report = json.loads(raw)
    ledger = json.loads((STAGE / 'W20_ledger.json').read_bytes())
    old = json.loads((M4.STAGE / 'overlay-manifest.json').read_bytes())
    files, paths = {}, {}
    for r in report['files']:
        paths[r['logical_path']] = STAGE / r['relative_file']
        body = paths[r['logical_path']].read_bytes()
        assert len(body) == r['size'] and W.digest(body) == r['sha256'], r['relative_file']
        files[r['logical_path']] = body
    schemas = [s + '.bfbs' for s in bo.TABLES.values() if s + '.bfbs' not in files]
    files.update(bo.read_members(bo.IMAGES['za'], schemas))
    rows = {key: decode(files, key)[2] for key in bo.TABLES}
    bullets = {r['bulletId']: r for r in rows['bullet_param']}
    assert len(rows['bullet_param']) - len(bullets) == 2      # Z-A itself repeats bullet 289 and 2712
    before = {m['move']: m['donor'] for m in old['moves']}
    after = {m['move']: m['donor'] for m in report['moves']}
    assert set(before) - set(after) == set(DOUBLES_ONLY) and set(after) <= set(before)
    assert all(before[i] == d for i, d in after.items())
    main = bo.numbered(files[bo.ZA_MOVES])
    assert all(bo.scalar(main[i], 1, 'B') == 1 for i in after)
    assert not any(i in main and bo.scalar(main[i], 1, 'B') for i in DOUBLES_ONLY)
    # Every bullet a new move's effective timeline fires has a row.
    stock = report['co_rule']['dropped_timelines']
    za = bo.read_members(bo.IMAGES['za'], stock)
    missing = {i: [b for b in fired(files.get(bo.timeline(i)) or za[bo.timeline(i)]) if b not in bullets]
               for i in after}
    missing = {i: b for i, b in missing.items() if b}
    assert not missing, missing
    log = report['moves05']['stock_bullets']
    added = {r['bullet'] for r in log}
    assert not added & {r[k] for r in rows['bullet_param'] for k in bo.CHILDREN}
    attack = {r['attackId']: r['wazaId'] for r in rows['attack_param']}
    for r in log:
        got, source = bullets[r['bullet']], bullets[r['cloned_from']]
        assert {k for k in got if got[k] != source[k]} <= {'bulletId', 'objectTemplatePath'}, r['move']
        assert attack[got['attackId']] in (0, r['move']), r['move']
    # Template and impact paths of the added rows (and their children) resolve in Z-A or in this stage.
    wanted = set()
    for b in {x for a in added for x in closure(bullets, a)}:
        r = bullets[b]
        wanted |= {p for p in [r['objectTemplatePath'], r.get('gimmickObjectTemplatePath')] + [
            x.get('impactEffectObjectPath') for x in (r['impactEffectParams'] or [])] if p}
    look = {w: W.stored(w) if w.endswith('.trsot') else w for w in wanted}
    have = set(files) | set(bo.read_members(bo.IMAGES['za'], sorted(set(look.values()) - set(files)), optional=True))
    assert all(v in have for v in look.values()), [w for w, v in look.items() if v not in have][:5]
    pers = W.za_personal(files[W.PERSONAL])
    still = defaultdict(int)
    for r in pers.values():
        if r['present']:
            for name in ('learnset', 'tm', 'reminder'):
                for v in r[name] or []:
                    m = v[0] if name == 'learnset' else v
                    if not (m in main and bo.scalar(main[m], 1, 'B')):
                        still[m] += 1
    assert not set(still) & set(DOUBLES_ONLY), dict(still)
    for i in DOUBLES_ONLY:
        d = ledger['decisions'][str(i)]
        assert d['status'] == 'dropped', i
    effects = {p: paths[p] for p in paths if p.endswith(('.trsot', '.ptcl', '.trtml'))}
    result = refs(effects, default_stock())
    assert result['strict_missing'] == 0, result['rows'][:5]
    out = dict(manifest_sha256=W.digest(raw), moves=len(after), disabled=sorted(DOUBLES_ONLY),
               bullets_added=len(added), fired_bullets_missing=0, resource_paths=len(wanted),
               effect_files=dict(Counter(k.rsplit('.', 1)[-1] for k in effects)),
               refcheck_strict_missing=result['strict_missing'], co_violations=len(C.co_rule(STAGE)['violations']),
               disabled_moves_still_in_learnsets=sorted(still))
    (STAGE.parent / 'W20M5_checks.json').write_text(json.dumps(out, indent=1) + chr(10), encoding='utf8')
    print(json.dumps(out))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument('--reference', action='store_true')
    src.add_argument('--config', type=Path)
    src.add_argument('--verify', action='store_true')
    p.add_argument('--check', action='store_true', help='build in memory and print counts only')
    a = p.parse_args()
    if a.verify:
        verify()
    else:
        stage(a.config, a.check)
