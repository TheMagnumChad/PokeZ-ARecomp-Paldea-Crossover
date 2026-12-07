"""W9 (2026-11-30): the story-arena white screen and the per-species Rogue config `_bousou.trpokecfg`.

Static finding (Z-A romfs directory by exact path hash, read traces of -07/-08; no game run):
  * Every stock Rogue species ships `ik_pokemon/data/pm####/pm####_51_00/pm####_51_00_bousou.trpokecfg`
    next to its Mega model (16 species). Absol ALSO ships `pm0359_00_00/pm0359_00_00_bousou.trpokecfg`
    for its non-Mega form, byte-identical to its plain `pm0359_00_00.trpokecfg` (100 bytes each).
    That is why T1z-07 (Absol rows at formNo 0) reached the arena.
  * Garchomp has NO `_bousou.trpokecfg` in any folder (pm0445_00_00, _01_00, _51_00 checked), and no
    `wild_single/0445_01_00.bin` either (Garchomp params exist for forms 0 and 2 only; Absol has 0, 1, 2).
  * main.rodata holds the bare suffix string `_bousou` (strings line 29200), so the executable builds a
    `<model>_bousou` resource name at run time.
  * T1y-07/T1m-07 (converted Garchomp) read Garchomp's param pack and its pm0445_00_00 model pack in the
    arena, then the bangle, then no further game file. Stock/T1z read the boss model pack (which holds the
    `_bousou` cfg), then ee100/ee132/ee133 and the intro. The arena boss set-up waits on a cfg that
    Garchomp does not have. The wild-zone boss (no arena set-up) spawns without it.
  -> Hypothesis H-cfg: an arena Rogue boss needs `pm{dev}_{folder}_bousou.trpokecfg`; a converted species
     without one hangs under the white fade. The fix is data only: add the file, built as Absol's is (a copy
     of the species' own plain cfg, read from the player's Z-A copy).

Overlays (private D: staging only; each also as `<name>-qa` with W9_qa_aid; new names only, nothing sealed
is rewritten; the tool refuses to overwrite a staged name unless --force):
  paldea-absol-sp445-bcfg   = paldea-absol-sp445 (stock rows, devNo 445 / formNo 0) + Garchomp bousou cfg.
                              Single-variable test of H-cfg against sp445-08.
  paldea-boss-swap-bcfg     = paldea-boss-swap (full T1 conversion, Garchomp formNo 0) + the cfg. The fix.
Next bisect step if H-cfg is refuted (sp445-08 reaches the arena, cv359-08 white): T1z's base
(paldea-absol-form0: stock Absol rows at formNo 0, which pass) plus ONE converted field each:
  paldea-absol-cvmove       converted wazaList (Outrage/Earthquake/Flamethrower/Rock Slide: 200/89/53/157)
  paldea-absol-cvdrop       converted itemDropInfoList (drop_item_table_oyabun_61 x6) and strengthenValue
                            (the -qa aid overwrites strengthen, so in -qa only the drop table differs)
  paldea-absol-cvtags       the converted spawner table (tag order, DontGiveExp/DontGiveCaptureExp/異次元暴走
                            dropped, knockback RadiusOffset 0.5 -> 1.5), stock encount rows at formNo 0
`bousou_cfg_files()` is the production helper: W9_boss_build can call it for every converted (dev, folder)
without a stock `_bousou` cfg once a -09 run proves H-cfg.
Static only: reads private tables and the private romfs image, writes private staging. `--self-test`.
"""
import copy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W9_arena_fix as AF  # noqa: E402
import W9_boss_build as B  # noqa: E402
import W9_qa_aid as QA  # noqa: E402
from W9_archive import Game  # noqa: E402
from W9_flat_write import encode  # noqa: E402

ENC = AF.ENC
SPN = B.T['spawner'] + '.bin'
CFG = 'ik_pokemon/data/pm{dev:04d}/pm{dev:04d}_{folder}/pm{dev:04d}_{folder}{suffix}.trpokecfg'
CONVERTED_FIELDS = {'cvmove': ('wazaList',), 'cvdrop': ('itemDropInfoList', 'strengthenValue')}
NAMES = ['paldea-absol-sp445-bcfg', 'paldea-boss-swap-bcfg',
         'paldea-absol-cvmove', 'paldea-absol-cvdrop', 'paldea-absol-cvtags']


def cfg_path(dev, folder, bousou):
    return CFG.format(dev=dev, folder=folder, suffix='_bousou' if bousou else '')


def bousou_cfg_files(pairs, *, za_image=None, port_cfg=None):
    """{logical path: bytes} adding `<model>_bousou.trpokecfg` for each (dev, folder) that lacks one.
    The body is the species' own plain cfg (Absol's stock non-Mega pair is byte-identical). Use the
    player's Z-A image or the already-built W12 plain cfg for that exact ported model."""
    files, rows = {}, []
    pairs = sorted(set(pairs))
    if not pairs:
        return files, rows
    with Game('za', image=za_image) as game:
        owners = game.owners(cfg_path(dev, folder, rogue) for dev, folder in pairs for rogue in (False, True))
        for dev, folder in pairs:
            rogue_path = cfg_path(dev, folder, True)
            plain_path = cfg_path(dev, folder, False)
            if owners[rogue_path]:
                if not game.read(rogue_path, owners[rogue_path][0]):
                    raise ValueError(f'cannot decode stock Rogue cfg: {rogue_path}')
                rows.append({'dev': dev, 'folder': folder, 'path': rogue_path, 'source': 'za-stock',
                             'action': 'stock bousou cfg present, not added'})
                continue
            plain = game.read(plain_path, owners[plain_path][0]) if owners[plain_path] else None
            source = 'za-plain'
            if not owners[plain_path] and port_cfg is not None:
                plain = port_cfg(plain_path)
                source = 'w12-plain'
            if not plain:
                raise ValueError(f'no plain trpokecfg for pm{dev:04d}_{folder}: cannot build a bousou cfg')
            files[rogue_path] = plain
            rows.append({'dev': dev, 'folder': folder, 'path': rogue_path, 'source': source,
                         'action': 'added (copy of plain cfg)',
                         'bytes': len(plain), 'sha256': sha256(plain).hexdigest()})
    return files, rows


def absol_reference():
    """The stock precedent the copy rule rests on: Absol's non-Mega bousou cfg == its plain cfg."""
    with Game('za') as game:
        a = game.read(cfg_path(359, '00_00', True))
        b = game.read(cfg_path(359, '00_00', False))
        g = [game.read(cfg_path(445, f, True)) for f in ('00_00', '01_00', '51_00', '52_00')]
    assert a is not None and a == b, 'Absol non-Mega bousou cfg is not a copy of its plain cfg'
    assert all(x is None for x in g), 'Garchomp already has a stock bousou cfg'
    return {'absol_00_bousou_equals_plain': True, 'absol_cfg_bytes': len(a), 'garchomp_bousou_cfgs': 0}


def guard(name, force):
    for n in (name, QA.qa_name(name)):
        if (B.STAGING / n).exists():
            if not force:
                raise SystemExit(f'{n} is already staged; refusing to overwrite (use --force for this tool\'s own names)')
            if n.removesuffix('-qa') not in NAMES:
                raise SystemExit(f'{n} is not this tool\'s output')
            shutil.rmtree(B.STAGING / n)


def with_fields(src_enc, fields):
    """paldea-absol-form0 encount rows with `fields` copied from the T1 conversion (paldea-boss-swap)."""
    schema, _, _ = B.za_table('encount')
    base = schema.decode(src_enc, enum_names=False)
    conv = schema.decode(AF.staged('paldea-boss-swap')[0][ENC], enum_names=False)
    _, spn, _ = B.za_table('spawner')
    spn_rows, brows, crows = B.find_rows(spn), B.find_rows(base), B.find_rows(conv)
    changed = []
    for sid in B.SWAP_TARGETS:
        eid = spn_rows[sid][1]['encountDataInfoList'][0]['encountDataId']
        row, src = brows[eid][1], crows[eid][1]
        for f in fields:
            row[f] = copy.deepcopy(src[f])
        changed.append({'encount': eid, 'fields': list(fields)})
    return encode(schema, base), changed


def build(force=False):
    for n in NAMES:
        guard(n, force)
    reports = []
    cfg, cfg_rows = bousou_cfg_files([(445, '00_00')])
    ref = absol_reference()

    files, rep = AF.staged('paldea-absol-sp445')
    reports.append(B.write_overlay('paldea-absol-sp445-bcfg', {**files, **cfg}, {
        'arena_fix': 'H-cfg single variable: sp445 + Garchomp pm0445_00_00_bousou.trpokecfg',
        'base': 'paldea-absol-sp445', 'bousou_cfg': cfg_rows, 'precedent': ref}))
    files, rep = AF.staged('paldea-boss-swap')
    reports.append(B.write_overlay('paldea-boss-swap-bcfg', {**files, **cfg}, {
        'arena_fix': 'T1 conversion + Garchomp pm0445_00_00_bousou.trpokecfg',
        'base': 'paldea-boss-swap', 'swap': rep.get('swap'), 'bousou_cfg': cfg_rows, 'precedent': ref}))

    form0 = AF.staged('paldea-absol-form0')[0][ENC]
    for key, fields in CONVERTED_FIELDS.items():
        enc, changed = with_fields(form0, fields)
        reports.append(B.write_overlay(f'paldea-absol-{key}', {ENC: enc}, {
            'arena_bisect': f'paldea-absol-form0 + converted {"/".join(fields)} only',
            'base': 'paldea-absol-form0', 'rows': changed}))
    spn_conv = AF.staged('paldea-boss-swap')[0][SPN]
    reports.append(B.write_overlay('paldea-absol-cvtags', {ENC: form0, SPN: spn_conv}, {
        'arena_bisect': 'paldea-absol-form0 encount + the converted spawner table (tags, knockback) only',
        'base': 'paldea-absol-form0'}))
    qa = [QA.build(r['mod']) for r in reports]
    return reports, qa


def self_test(reports, qa):
    schema, _, _ = B.za_table('encount')
    _, spn, _ = B.za_table('spawner')
    spn_rows = B.find_rows(spn)
    targets = {spn_rows[s][1]['encountDataInfoList'][0]['encountDataId'] for s in B.SWAP_TARGETS}
    cfg_key = cfg_path(445, '00_00', True)
    with Game('za') as game:
        plain = game.read(cfg_path(445, '00_00', False))
    for rep in reports:
        root = B.STAGING / rep['mod'] / 'overlay'
        by = {r['logical_path']: (root / r['relative_file']).read_bytes() for r in rep['files']}
        for r in rep['files']:
            assert sha256(by[r['logical_path']]).hexdigest() == r['sha256'], rep['mod']
        base_files = AF.staged(rep['base'])[0]
        if rep['mod'].endswith('-bcfg'):
            assert set(by) == set(base_files) | {cfg_key}, rep['mod']
            assert by[cfg_key] == plain and len(plain) > 0
            assert all(by[k] == base_files[k] for k in base_files), rep['mod']     # base carried byte for byte
            continue
        assert cfg_key not in by
        base = schema.decode(base_files[ENC], enum_names=False)
        got = schema.decode(by[ENC], enum_names=False)
        fields = set(CONVERTED_FIELDS.get(rep['mod'].removeprefix('paldea-absol-'), ()))
        for ds, dn in zip(base['values'], got['values']):
            for s, n in zip(ds['root'], dn['root']):
                if s['id'] in targets and fields:
                    assert {k: v for k, v in s.items() if k not in fields} == \
                           {k: v for k, v in n.items() if k not in fields}, (rep['mod'], s['id'])
                    assert all(s[f] != n[f] for f in fields), (rep['mod'], s['id'])
                    assert n['devNo'] == 359 and n['formNo'] == 0
                else:
                    assert s == n, (rep['mod'], s['id'])
        if rep['mod'] == 'paldea-absol-cvtags':
            assert by[SPN] == AF.staged('paldea-boss-swap')[0][SPN] and set(by) == {ENC, SPN}
        else:
            assert set(by) == {ENC}, rep['mod']
    QA.self_test(qa)
    print('arena bcfg self-test ok:', [r['mod'] for r in reports + qa])


def main(argv):
    reports, qa = build(force='--force' in argv)
    if '--self-test' in argv:
        self_test(reports, qa)
    print(json.dumps({r['mod']: {'files': len(r['files'])} for r in reports + qa}, indent=1))


if __name__ == '__main__':
    main(sys.argv)
