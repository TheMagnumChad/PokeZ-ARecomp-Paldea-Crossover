"""W9 (Claude-3): QA-only fight aid overlays for the scripted story Rogue Mega runs. NEVER a production layer.

Why: w9-absol-stock-04 and -05 both lost the stock Absol fight to Air Slash hitting the TRAINER (KO at about
f11760 and f14100). The boss bar barely moved (stock row hp strengthen 220 = 22x HP; one super-effective
Aura Sphere took about 1-2 %). The T runs exist to show the converted boss in the real Rogue arena, and
reaching the half-HP shield, Mega Evolution and the win/catch flow should not need skill.

The aid is pure data (two tables, both read through the same mod layer that already serves W9 tables):
  1. world/ik_data/battle/battle_player_damage/battle_player_damage.bin (schema battle.player_damage.fb):
     wazaDamage maps a move's power to trainer damage (25->30, 50->40, 75->50, 100->60, 999->70) and
     pokemonDamageRatio scales it by the attacker's base-stat total (0.5 .. 1.5). The aid sets every damage
     to 0 and every ratio to 0.0, so moves cannot KO the trainer. megaPokemonRatio is already 0.0 for every
     row in stock and is left alone.
  2. The encounter rows the three Absol Rogue spawners use (W9_boss_build.SWAP_TARGETS; story row
     btl_ect_boss_0359_01 Lv25 hp 220): strengthenValue hp -> QA_HP (30 = 3x HP), atk/spAtk -> QA_POWER (3
     = 0.3x, so Lucario Lv28 survives). Level, species, moves, tags and the heat-up/shield thresholds
     (percent of HP) are unchanged, so the half-HP shield and the Rogue pattern still run.

One overlay per base, because a run mounts exactly one W9 ingredient (za_w9_layer.ALLOWED):
  paldea-qa-absol             stock tables + the aid (stock Absol, easy)
  <base>-qa                   copy of staged <base> + the aid (encount rows patched in the base's own table)
Built into D:/.../private/w9/staging/<name>/overlay like every W9 overlay; manifests carry 'qa_only': True.
Static: reads private tables, writes private staging, launches nothing. `--self-test` re-reads every output.
"""
import copy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W9_boss_build as B  # noqa: E402
from W9_flat import Schema  # noqa: E402
from W9_flat_write import encode  # noqa: E402

DAMAGE = 'world/ik_data/battle/battle_player_damage/battle_player_damage'
QA_HP = 30
QA_POWER = 3
BASES = ['paldea-boss-swap', 'paldea-boss-swap-own', 'paldea-tera-swap', 'paldea-tera-intro-swap',
         'paldea-boss-swap-pattern', 'paldea-titan-swap']
STOCK_NAME = 'paldea-qa-absol'


def qa_name(base):
    return STOCK_NAME if base is None else f'{base}-qa'


def damage_table():
    schema = Schema((B.ZA / (DAMAGE + '.bfbs')).read_bytes())
    raw = (B.ZA / (DAMAGE + '.bin')).read_bytes()
    value = schema.decode(raw, enum_names=False)
    assert schema.decode(encode(schema, value), enum_names=False) == value, 'player damage round trip'
    return schema, value


def no_trainer_damage():
    schema, value = damage_table()
    out = copy.deepcopy(value)
    for row in out['wazaDamage']:
        row['damage'] = 0
    for row in out['pokemonDamageRatio']:
        row['ratio'] = 0.0
    return encode(schema, out)


def weaken(enc_bytes=None):
    """Patch the Absol-arena encounter rows of an encount table (stock when enc_bytes is None)."""
    schema, stock, _ = B.za_table('encount')
    enc = stock if enc_bytes is None else schema.decode(enc_bytes, enum_names=False)
    enc = copy.deepcopy(enc)
    _, spn, _ = B.za_table('spawner')
    spn_rows, enc_rows = B.find_rows(spn), B.find_rows(enc)
    changed = []
    for sid in B.SWAP_TARGETS:
        eid = spn_rows[sid][1]['encountDataInfoList'][0]['encountDataId']
        row = enc_rows[eid][1]
        before = dict(row['strengthenValue'])
        row['strengthenValue'].update(hp=QA_HP, atk=QA_POWER, spAtk=QA_POWER)
        changed.append({'encount': eid, 'devNo': row['devNo'], 'level': row['minLevel'],
                        'before': before, 'after': dict(row['strengthenValue'])})
    return encode(schema, enc), changed


def base_files(base):
    root = B.STAGING / base / 'overlay'
    report = json.loads((root / 'overlay-manifest.json').read_text(encoding='utf-8'))
    for row in report['files']:
        body = (root / row['relative_file']).read_bytes()
        if len(body) != row['size'] or sha256(body).hexdigest() != row['sha256']:
            raise ValueError(f"staged file changed: {base} {row['logical_path']}")
    return root, report


def build(base):
    name = qa_name(base)
    out = B.STAGING / name / 'overlay'
    if out.exists():
        shutil.rmtree(out)                       # our own output only (name ends in -qa / is paldea-qa-absol)
    enc_key = B.T['encount'] + '.bin'
    files, extra = {}, {}
    if base is None:
        enc, changed = weaken()
    else:
        root, report = base_files(base)
        enc = None
        for row in report['files']:
            body = (root / row['relative_file']).read_bytes()
            if row['logical_path'] == enc_key:
                enc = body
            else:
                files[row['logical_path']] = body
        enc, changed = weaken(enc)
        extra = {k: v for k, v in report.items() if k not in ('files', 'mod', 'kind', 'native_load_verified')}
        extra['qa_base'] = base
    files[enc_key] = enc
    files[DAMAGE + '.bin'] = no_trainer_damage()
    return B.write_overlay(name, files, {**extra, 'qa_only': True,
                                         'qa_aid': {'trainer_damage': 0, 'boss_rows': changed}})


def self_test(reports):
    schema_d, stock_d = damage_table()
    schema_e, stock_e, _ = B.za_table('encount')
    targets = None
    for rep in reports:
        root = B.STAGING / rep['mod'] / 'overlay'
        by = {r['logical_path']: (root / r['relative_file']).read_bytes() for r in rep['files']}
        for r in rep['files']:
            assert sha256(by[r['logical_path']]).hexdigest() == r['sha256']
        d = schema_d.decode(by[DAMAGE + '.bin'], enum_names=False)
        assert all(x['damage'] == 0 for x in d['wazaDamage']) and all(x['ratio'] == 0.0 for x in d['pokemonDamageRatio'])
        assert d['megaPokemonRatio'] == stock_d['megaPokemonRatio']
        e = schema_e.decode(by[B.T['encount'] + '.bin'], enum_names=False)
        base = rep.get('qa_base')
        ref = stock_e if base is None else schema_e.decode(
            (B.STAGING / base / 'overlay' / 'mods' / base / 'romfs' / (B.T['encount'] + '.bin')).read_bytes(),
            enum_names=False)
        diff = [n['id'] for ds, dn in zip(ref['values'], e['values']) for s, n in zip(ds['root'], dn['root']) if s != n]
        ids = sorted(c['encount'] for c in rep['qa_aid']['boss_rows'])
        assert sorted(diff) == ids, (rep['mod'], diff)
        targets = targets or ids
        assert ids == targets
        if base is not None:      # every other base file is carried over byte for byte
            broot, brep = base_files(base)
            mine = {r['logical_path']: r['sha256'] for r in rep['files']}
            for r in brep['files']:
                if r['logical_path'] != B.T['encount'] + '.bin':
                    assert mine[r['logical_path']] == r['sha256'], (rep['mod'], r['logical_path'])
            assert len(mine) == len(brep['files']) + 1
    print('qa aid self-test ok:', [(r['mod'], len(r['files'])) for r in reports])


def main(argv):
    bases = [None] + BASES
    reports = [build(b) for b in bases]
    if '--self-test' in argv:
        self_test(reports)
    print(json.dumps({r['mod']: {'files': len(r['files']), 'boss_rows': [
        (c['encount'], c['devNo'], c['level'], c['before']['hp'], c['after']['hp']) for c in r['qa_aid']['boss_rows']]}
        for r in reports}, indent=1))


if __name__ == '__main__':
    main(sys.argv)
