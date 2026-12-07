"""W9: split the -07 arena hang into "species" vs "the rest of the conversion" (static, private D: only).

What the -07 runs showed (frames and romfs-reads.log, 2026-11-30):
  * T1z (stock Absol rows, formNo 0, stock spawner) reaches the arena, fights, loses, restarts: the story
    arena does NOT need a Mega boss.
  * T1m (converted Garchomp in its Mega form + title card) and T1y (converted Garchomp, non-Mega intro
    boss_pld_plain) both stay WHITE from f8500 to the end, and stop reading game files at the same point:
    Garchomp's param pack and motion, then the bangle, then nothing. Stock/T1z read ee100, ee132, ee133,
    ee100_bousou_sa and the ee100/ee130 object templates at that point; T1m/T1y never do.
  * m_bousou_pm0718_010 is read by the STOCK fight too (t2p-08, t1z-07), so it is a shared preload, not a
    sign of which intro runs. The intro choice is therefore not the blocker.
So the hang follows the T1 conversion (shared by T1m and T1y), not the intro and not "non-Mega".
The conversion changes, on the three Absol arena rows: encount devNo/formNo, moves, strengthen, drop table;
spawner tag list (order, DontGiveExp dropped, knockback radius 0.5 -> 1.5).

Overlays (each built with the QA aid, as T1z was):
  paldea-absol-sp445-qa    stock rows; ONLY devNo 359 -> 445 (formNo 0). Stock spawner, moves, stats.
  paldea-absol-conv359-qa  the full T1 conversion (paldea-boss-swap) with ONLY devNo/formNo put back to
                           Absol 359/0 (T1z's species). Converted moves, stats, drops and spawner tags.
Reading: sp445 white + conv359 arena -> species-keyed (Garchomp asset/param in the arena);
         sp445 arena + conv359 white -> the converted fields (then bisect moves vs spawner tags);
         both arena -> the interaction (Garchomp + converted fields) -> bisect further;
         both white -> look again at the pack reads of both.
`--self-test` checks that each overlay differs from its reference only where stated.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W9_arena_fix as AF  # noqa: E402
import W9_boss_build as B  # noqa: E402
import W9_qa_aid as QA  # noqa: E402
from W9_flat_write import encode  # noqa: E402

ENC = AF.ENC
SPN = B.T['spawner'] + '.bin'


def set_species(enc_bytes, dev, form):
    schema, stock, _ = B.za_table('encount')
    enc = stock if enc_bytes is None else schema.decode(enc_bytes, enum_names=False)
    _, spn, _ = B.za_table('spawner')
    spn_rows, enc_rows = B.find_rows(spn), B.find_rows(enc)
    changed = []
    for sid in B.SWAP_TARGETS:
        row = enc_rows[spn_rows[sid][1]['encountDataInfoList'][0]['encountDataId']][1]
        changed.append({'encount': row['id'], 'devNo': [row['devNo'], dev], 'formNo': [row['formNo'], form]})
        row['devNo'], row['formNo'] = dev, form
    return encode(schema, enc), changed


def build():
    reports = []
    enc, changed = set_species(None, 445, 0)
    reports.append(B.write_overlay('paldea-absol-sp445', {ENC: enc},
                                   {'arena_bisect': 'stock Absol arena rows, only devNo -> 445 (formNo 0)', 'rows': changed}))
    files, rep = AF.staged('paldea-boss-swap')
    files[ENC], changed = set_species(files[ENC], 359, 0)
    reports.append(B.write_overlay('paldea-absol-conv359', files,
                                   {'arena_bisect': 'T1 conversion with only devNo/formNo back to Absol 359/0',
                                    'base': 'paldea-boss-swap', 'swap': rep.get('swap'), 'rows': changed}))
    qa = [QA.build(r['mod']) for r in reports]
    return reports, qa


def self_test(reports, qa):
    schema, stock, _ = B.za_table('encount')
    _, spn_stock, _ = B.za_table('spawner')
    targets = {B.find_rows(spn_stock)[sid][1]['encountDataInfoList'][0]['encountDataId'] for sid in B.SWAP_TARGETS}
    for rep in reports:
        root = B.STAGING / rep['mod'] / 'overlay'
        by = {r['logical_path']: (root / r['relative_file']).read_bytes() for r in rep['files']}
        got = schema.decode(by[ENC], enum_names=False)
        ref = stock if rep.get('base') is None else schema.decode(AF.staged(rep['base'])[0][ENC], enum_names=False)
        for ds, dn in zip(ref['values'], got['values']):
            for s, n in zip(ds['root'], dn['root']):
                if s['id'] in targets:
                    assert {k: v for k, v in s.items() if k not in ('devNo', 'formNo')} == \
                           {k: v for k, v in n.items() if k not in ('devNo', 'formNo')}, (rep['mod'], s['id'])
                else:
                    assert s == n, (rep['mod'], s['id'])
        if rep.get('base') is None:
            assert set(by) == {ENC}, rep['mod']                       # stock spawner, nothing else
            assert all(n['devNo'] == 445 and n['formNo'] == 0 for db in got['values'] for n in db['root'] if n['id'] in targets)
        else:
            base_files = AF.staged(rep['base'])[0]
            assert by[SPN] == base_files[SPN], rep['mod']               # converted spawner kept
            assert all(n['devNo'] == 359 and n['formNo'] == 0 for db in got['values'] for n in db['root'] if n['id'] in targets)
    QA.self_test(qa)
    print('arena bisect self-test ok:', [r['mod'] for r in reports + qa])


def main(argv):
    reports, qa = build()
    if '--self-test' in argv:
        self_test(reports, qa)
    print(json.dumps({r['mod']: {'files': len(r['files']), **({'rows': r['rows']} if 'rows' in r else {})}
                      for r in reports + qa}, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv)
