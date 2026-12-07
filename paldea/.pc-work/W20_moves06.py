"""Stage W20 moves-06: moves-05 plus the six user-approved moves that need the KD host module (JS_moves.md "KD").

  Soak 487, Magic Powder 750   row = Forest's Curse 571 (SV type); KD aliases the factory case to 571 and turns its
                               AddType into ChangeType Water 10 / Psychic 13 (pure type, until switch-out).
  Reflect Type 513             row = Conversion 160 (SV type); KD aliases the factory case to 160 and writes the
                               target's type triple into the ChangeType pair.
  Baneful Bunker 661, Silk Trap 852, Burning Bulwark 908
                               timing, timeline and bullets = Protect 182 (SV visuals); KD executes the use as stock
                               Protect. The personal row carries only the contact rider, which KD executes on a contact
                               attacker: Poison Powder 77 (poison), String Shot 81 (Speed -1), Will-O-Wisp 261 (burn).
Without KD (LARECOMP_KD_MOVES unset) the type trio does nothing (no factory case) and the protect trio runs its rider
row on the foe as an ordinary status move. Mount moves-06 only together with an MH label carrying kd-moves (mh-28).

  python -B W20_moves06.py --reference --check     build in memory, print counts
  python -B W20_moves06.py --reference             stage private/w20/moves-06 (refuses a different manifest)
  python -B W20_moves06.py --verify                readback, six rows, learnsets, bullet closure, CO rule, FO_refcheck
Static only: no game, no compiler, no lock. moves-05 is not touched.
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
import W20_moves05 as M5  # noqa: E402

STAGE = W.PRIVATE / 'w20/moves-06'
MOD = 'w20m6'
KIND = 'w20-moves-06'
# move: (row/timing donor, KD factory alias or None, note)
TYPE_MOVES = {
    487: (571, 571, 'Soak: target becomes pure Water (KD: Forest\'s Curse case, AddType -> ChangeType 10).'),
    750: (571, 571, 'Magic Powder: target becomes pure Psychic (KD: Forest\'s Curse case, AddType -> ChangeType 13).'),
    513: (160, 160, 'Reflect Type: user copies the target\'s types (KD: Conversion case, pair = target triple).'),
}
# move: (timing donor, rider row donor, note)
PROTECT_MOVES = {
    661: (182, 77, 'Baneful Bunker: KD runs Protect, then poisons a contact attacker (Poison Powder row).'),
    852: (182, 81, 'Silk Trap: KD runs Protect, then Speed -1 on a contact attacker (String Shot row).'),
    908: (182, 261, 'Burning Bulwark: KD runs Protect, then burns a contact attacker (Will-O-Wisp row).'),
}
RIDER_FIELDS = ('category', 'sickParam_sickID', 'sickParam_per', 'sickParam_sickCont', 'sickParam_sickTurnMin',
                'sickParam_sickTurnMax', 'isSick') + tuple(f'rankEffect_{n}_{k}' for n in range(3)
                                                          for k in ('type', 'value', 'per'))
NEW = sorted({**TYPE_MOVES, **PROTECT_MOVES})


def install():
    """Free the six from moves-04's no-donor list and decide them here (factory donors bypass moves-04's assert)."""
    for i in NEW:
        M4.NO_DONOR.pop(i, None)
    for i, (donor, _, note) in PROTECT_MOVES.items():
        M4.BEHAVIOUR[i] = (donor, note)
    inner_decide, inner_row = M4.decide, M4.personal_row

    def decide(data, pool, prior, sick_map, stat_map):
        out = inner_decide(data, pool, prior, sick_map, stat_map)
        for i, (donor, alias, note) in TYPE_MOVES.items():
            assert donor in pool, (i, donor)
            sv, d = data.sv(i), data.sv(donor)
            rec = dict(sv, quality=d['quality'], target=d['target'], stats=d['stats'], inflict=d['inflict'],
                       priority=d['priority'])
            out[i] = dict(id=i, quality=sv['quality'], absent=i not in data.z, status='adapted', donor=donor,
                          rule='KD host alias', adapt={}, record=rec, typed=None, behaviour='donor', kd_alias=alias,
                          notes=[note, 'Needs mh-28 kd-moves (LARECOMP_KD_MOVES=on).'])
        for i, (_, rider, note) in PROTECT_MOVES.items():
            out[i]['kd_rider'] = rider
            out[i]['notes'] = [note, 'Needs mh-28 kd-moves (LARECOMP_KD_MOVES=on).']
        return out

    def personal_row(donor_row, dec, data, sick_map, stat_map):
        row = inner_row(donor_row, dec, data, sick_map, stat_map)
        if dec.get('kd_rider'):
            ext = donor_row.get('extentionType', 0)
            rider = data.personal(dec['kd_rider'], ext)
            row.update({k: rider[k] for k in RIDER_FIELDS})
        return row

    M4.decide, M4.personal_row = decide, personal_row


def build(config=None, **kw):
    install()
    M5.MOD, M5.KIND = MOD, KIND
    out, report, ledger, trainer = M5.build(config, **kw)
    moves = {m['move']: m for m in report['moves']}
    missing = [i for i in NEW if i not in moves]
    assert not missing, f'not enabled: {missing}'
    for i in NEW:
        d = ledger['decisions'][str(i)] if str(i) in ledger['decisions'] else ledger['decisions'][i]
        d['kd'] = (TYPE_MOVES.get(i) or PROTECT_MOVES[i])[2]
    report['moves06'] = dict(
        new=NEW, label='mh-28', module='kd-moves', switch='LARECOMP_KD_MOVES',
        type_moves={str(i): dict(row_donor=d, factory_alias=a, note=n) for i, (d, a, n) in TYPE_MOVES.items()},
        protect_moves={str(i): dict(timing_donor=d, rider_row=r, note=n) for i, (d, r, n) in PROTECT_MOVES.items()},
        donors={str(i): moves[i]['donor'] for i in NEW}, visual={str(i): moves[i]['visual'] for i in NEW})
    trainer['kind'] = 'w20-trainer-waza-06'
    return out, report, ledger, trainer


def stage(config=None, check_only=False):
    files, report, ledger, trainer = build(config)
    manifest = (json.dumps(report, indent=1) + '\n').encode()
    files['overlay-manifest.json'] = manifest
    files['W20_ledger.json'] = (json.dumps(ledger, indent=1) + '\n').encode()
    files['trainer-waza-06.json'] = (json.dumps(trainer, indent=1) + '\n').encode()
    print(json.dumps(dict(counts=report['counts'], files=len(report['files']), new=NEW,
                          visual=report['moves06']['visual'], manifest=W.digest(manifest))))
    if check_only:
        return report
    dest = STAGE if not config else STAGE.with_name(f"moves-06-{report['source_edition']}-{W.digest(manifest)[:12]}")
    if dest.exists():
        if (dest / 'overlay-manifest.json').read_bytes() != manifest:
            raise ValueError(f'{dest} exists with a different manifest; move it aside before restaging')
    else:
        with TemporaryDirectory(dir=dest.parent, prefix='W20M6_') as tmp:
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
    old = json.loads((M5.STAGE / 'overlay-manifest.json').read_bytes())
    files, paths = {}, {}
    for r in report['files']:
        paths[r['logical_path']] = STAGE / r['relative_file']
        body = paths[r['logical_path']].read_bytes()
        assert len(body) == r['size'] and W.digest(body) == r['sha256'], r['relative_file']
        files[r['logical_path']] = body
    schemas = [s + '.bfbs' for s in bo.TABLES.values() if s + '.bfbs' not in files]
    files.update(bo.read_members(bo.IMAGES['za'], schemas))
    rows = {key: M5.decode(files, key)[2] for key in bo.TABLES}
    before = {m['move']: m['donor'] for m in old['moves']}
    after = {m['move']: m['donor'] for m in report['moves']}
    assert set(after) - set(before) == set(NEW), sorted(set(after) ^ set(before))
    assert all(before[i] == d for i, d in after.items() if i in before)
    assert all(after[i] == (TYPE_MOVES.get(i) or PROTECT_MOVES[i])[0] for i in NEW)
    main = bo.numbered(files[bo.ZA_MOVES])
    assert all(bo.scalar(main[i], 1, 'B') == 1 for i in after)
    # The six personal rows: type-trio rows are the factory donor's; protect-trio rows carry the rider effect only.
    za = bo.read_members(bo.IMAGES['za'], [bo.TABLES['personal_waza_param'] + e for e in ('.bin', '.bfbs')])
    stock = {(r['wazaID'], r['extentionType']): r for r in M5.decode(za, 'personal_waza_param')[2]}
    pers = {(r['wazaID'], r['extentionType']): r for r in rows['personal_waza_param']}
    row_checks = {}
    for i in NEW:
        mine = [k for k in pers if k[0] == i]
        assert mine, i
        for key in mine:
            r = pers[key]
            if i in PROTECT_MOVES:
                rider = stock[(PROTECT_MOVES[i][1], key[1])]
                assert all(r[k] == rider[k] for k in RIDER_FIELDS), (i, key)
            else:
                donor = stock[(TYPE_MOVES[i][0], key[1])]
                assert r['category'] == donor['category'] == 13 and not r['isSick'], (i, key)
        row_checks[str(i)] = dict(rows=len(mine), type=pers[mine[0]]['type'], category=pers[mine[0]]['category'],
                                  sick=pers[mine[0]]['sickParam_sickID'], rank0=(pers[mine[0]]['rankEffect_0_type'],
                                                                              pers[mine[0]]['rankEffect_0_value']))
    # Every bullet a new move's effective timeline fires has a row; the new moves' attacks carry their own ID.
    bullets = {r['bulletId']: r for r in rows['bullet_param']}
    dropped = report['co_rule']['dropped_timelines']
    zt = bo.read_members(bo.IMAGES['za'], dropped)
    missing = {i: [b for b in M5.fired(files.get(bo.timeline(i)) or zt[bo.timeline(i)]) if b not in bullets]
               for i in after}
    missing = {i: b for i, b in missing.items() if b}
    assert not missing, missing
    attack = {r['attackId']: r['wazaId'] for r in rows['attack_param']}
    fired_new = {i: [b for root in M5.fired(files.get(bo.timeline(i)) or zt[bo.timeline(i)])
                     for b in M5.closure(bullets, root)] for i in NEW}
    own = {str(i): sorted({attack[bullets[b]['attackId']] for b in bs} - {0}) for i, bs in fired_new.items()}
    assert all(v == [int(i)] for i, v in own.items()), own
    # Learnsets / TM / reminder lists that now name the six (SV species that learn them).
    pers_sp = W.za_personal(files[W.PERSONAL])
    learn = defaultdict(Counter)
    for r in pers_sp.values():
        if r['present']:
            for name in ('learnset', 'tm', 'reminder'):
                for v in r[name] or []:
                    m = v[0] if name == 'learnset' else v
                    if m in NEW:
                        learn[m][name] += 1
    assert all(learn[i]['learnset'] or learn[i]['reminder'] for i in NEW), dict(learn)
    effects = {p: paths[p] for p in paths if p.endswith(('.trsot', '.ptcl', '.trtml'))}
    result = refs(effects, default_stock())
    assert result['strict_missing'] == 0, result['rows'][:5]
    out = dict(manifest_sha256=W.digest(raw), moves=len(after), new=NEW, rows=row_checks,
               visual=report['moves06']['visual'], learn={str(k): dict(v) for k, v in sorted(learn.items())},
               fired_bullets_missing=0, effect_files=dict(Counter(k.rsplit('.', 1)[-1] for k in effects)),
               refcheck_strict_missing=result['strict_missing'], co_violations=len(C.co_rule(STAGE)['violations']))
    (STAGE.parent / 'W20M6_checks.json').write_text(json.dumps(out, indent=1) + chr(10), encoding='utf8')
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
