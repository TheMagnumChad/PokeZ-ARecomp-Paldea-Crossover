"""W9: a Rogue behaviour pattern owned by the conversion, instead of a borrowed species tag.

Z-A's Rogue behaviour is a set of AI action templates (param_ai/data/ai/template/action_template_N).
Each template fires when its actor carries a list of tags; the stock Rogue templates name the boss by
its species-name tag. No table references a template by id (checked across every decoded table and the
per-species behaviour files), so a template applies to whatever actor carries its tags.

This script clones the rogue templates of one stock boss (default Dragonite, the smallest complete
set: stun stages 1-10 and the heat-up/recover scripts) under a new tag, "PaldeaRogue" (パルデア暴走),
with fresh action ids, and stages:
  staging/paldea-rogue-pattern/overlay      template tables + tag table (new rows only added)
  staging/paldea-boss-swap-own/overlay      the stock Absol fight re-pointed at the converted 6-star
                                            raid boss carrying PaldeaRogue (test T1o)
Private D: only. No game launch, no lock, no saves.
"""
import copy
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W9_boss_build as B  # noqa: E402
import W9_qa_aid as QA  # noqa: E402
import W9_tera_stage as TS  # noqa: E402
from W9_flat import Schema  # noqa: E402
from W9_flat_write import encode  # noqa: E402

SOURCE_SPECIES = 149                    # Dragonite: 15 rogue templates, none DLC-only
NEW_TAG, NEW_TAG_JPN = 'PaldeaRogue', 'パルデア暴走'
TEMPLATE_DIR = 'param_ai/data/ai/template'
SET_TAG = 'param_ai/data/ai/action/set_tag/set_tag_array'
INTRO_DONE = 'メガ_開始演出済'          # Mega_1st_Performed: the main attack templates wait for it
SHIELD_PENDING, SHIELD_DONE = ('TeraShield_Not_Performed', 'テラシールド_未演出'), ('TeraShield_Performed', 'テラシールド_演出済')
HEAT2 = '多段ヒートアップ２'            # MultiHeatUp2: set by the engine inside the stage-2 HP window
# Tera type as data (experimental): the stock tag ChangePokemonType with the property names the
# executable's string pool holds next to the other tag properties (PokeType1, PokeType2,
# TimeUntilDisabled). SV type numbers: 0 Normal ... 8 Steel ... 17 Fairy.
TYPE_TAG = 'ポケモンタイプ変更#PokeType1={t}#PokeType2={t}#TimeUntilDisabled=99999'
SPARKLE_JPN = 'テラスタル_きらめき'
SHIELD_FX = ('Tera_Shield_FX', 'テラシールド_エフェクト')
SHIELD_PARTICLE = 'effect/battle_ej/ej_raid_powercharge/ej_raid_powercharge_loop_shield.ptcl'   # Violet's shield bubble
TEST_TERA_TYPE = 8                      # Steel: turns Garchomp's 4x Ice weakness into a resistance
# TR-W9-WZY (2026-11-29): the tag fires ("Garchomp transformed into the Garchomp type!" and later
# "returned to its original type") but the number did not take. The executable's string pool holds the
# type enum names (Normal Kakutou Hikou Doku Jimen Mushi Ghost Hagane Honoo Mizu Kusa Denki Esper Koori
# Dragon Fairy), so the next spelling passes the enum name.
TEST_TERA_TYPE_NAME = 'Hagane'
# TR-W9-WZY2 (w9-wz-typename-01, 2026-11-30): 'Hagane' also gave "Garchomp transformed into the Garchomp
# type!", the same as the number. So PokeType1/PokeType2 are most likely not the property names this tag
# reads at all. One run now tests every candidate name the string pool holds (PokeType, ChangeType,
# PokeChangeType, ExtendPokeType, PokeType1 in lower case), each with a DIFFERENT type, so the banner
# names the property that parsed: Steel -> PokeType, Fire -> ChangeType, Water -> PokeChangeType,
# Electric -> ExtendPokeType, Grass -> PokeType1 (lower-case enum). Still the Garchomp type -> none of
# them; the value is then set by code (W9T_tera.c sets the type natively).
TYPE_PROBE_TAG = ('ポケモンタイプ変更#PokeType=Hagane#ChangeType=Honoo#PokeChangeType=Mizu'
                  '#ExtendPokeType=Denki#PokeType1=kusa#PokeType2=kusa#TimeUntilDisabled=99999')
TYPE_PROBE_KEY = {'Steel': 'PokeType', 'Fire': 'ChangeType', 'Water': 'PokeChangeType',
                  'Electric': 'ExtendPokeType', 'Grass': 'PokeType1 (lower-case enum)'}


def load(stem):
    schema = Schema((B.ZA / (stem + '.bfbs')).read_bytes())
    raw = (B.ZA / (stem + '.bin')).read_bytes()
    return schema, schema.decode(raw, enum_names=False), raw


def actor_tags(template):
    return [tp['tag'] for s in template.get('actorSettings') or [] for a in s.get('actorTags') or []
            for tp in a.get('tagParams') or []]


def all_action_ids():
    ids = set()

    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get('actionId'), int):
                ids.add(x['actionId'])
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for path in sorted((B.ZA / 'param_ai/data/ai').rglob('*.bfbs')):
        binary = path.with_suffix('.bin')
        if binary.exists():
            walk(Schema(path.read_bytes()).decode(binary.read_bytes(), enum_names=False))
    return ids


def rename(value, old, new):
    if isinstance(value, dict):
        return {k: rename(v, old, new) for k, v in value.items()}
    if isinstance(value, list):
        return [rename(v, old, new) for v in value]
    return new if value == old else value


WILD_ZONE = 'a0102_w01'                 # Wild Zone 1, where the seed 'stock-wild-target-01' stands
WILD_LEVEL = 12


REACH_HP = 20                           # x2 normal HP: an early-game party can reach the half-HP shield
# WZF2/WZY2/WZG2 (2026-11-30): with every Wild Zone 1 spawner (18) on the boss, two or more converted
# bosses close in at once (w9-wz-fight-02 f6280 shows two Garchomp), the trainer is knocked down from
# f6010 on and no lock-on ever forms. The focused overlays put the boss on the Fletchling spawners only
# (the cluster by the Lumi Cab where the seed stands and its resident Fletchling was caught), and add the
# QA aid (no trainer damage, boss atk/spAtk at QA power).
FOCUS_SPAWNERS = ('id_spn_a0102_w01_v01_011_PH', 'id_spn_a0102_w01_v01_012', 'id_spn_a0102_w01_v01_013')


def wild_zone_boss(raids, info, pattern_files, name='paldea-wildzone-boss', more_tags=(), more_files=None,
                   hp=100, boss=None, shield=True, giant=False, spawners=None, qa=False):
    """A start route that needs no story save: every spawner of one stock wild zone spawns the converted
    boss. No arena and no intro, but the boss frame, HP pool, our pattern, stuns and the Tera shield
    can all be seen. Spawns already standing in a save are stored in the save (the executable has
    'spawnObjectSaveOptionList', and a rewritten encounter table did not change a resident Fletchling
    in run TR-W12-1), so the boss appears only when the zone repopulates: after a spawn is defeated and
    its cool time passes, or after the day-change reload."""
    boss = boss or next(b for b in raids if b['key'] == info['boss'])
    phase = dict(boss['phases'][0], level=WILD_LEVEL, hp_strengthen=hp, giant=giant)
    enc_schema, enc, _ = B.za_table('encount')
    spn_schema, spn, _ = B.za_table('spawner')
    enc_rows = B.find_rows(enc)
    db, template = enc_rows['btl_ect_boss_0359_01']
    row = B.za_encount(template, phase)
    row['id'] = 'ect_pld_wz_boss'
    if qa:
        row['strengthenValue'].update(atk=QA.QA_POWER, spAtk=QA.QA_POWER)
    db['root'].append(row)
    borrowed = set(B.pattern_tags().values())
    tags = [NEW_TAG_JPN, INTRO_DONE, *([SHIELD_PENDING[1]] if shield else []), *more_tags] + [
        t for t in phase['tags'] if t not in borrowed and t not in (B.TAG['prelude'],)]
    changed = []
    for sdb in spn['values']:
        for srow in sdb['root']:
            zone = (srow['appearanceSpawnerObjectInfoList'] or [{}])[0].get('zoneInfo') or {}
            if zone.get('zoneId') != WILD_ZONE or (spawners and srow['id'] not in spawners):
                continue
            srow['coolTimeInfo'] = {'condition': srow['coolTimeInfo']['condition'], 'time': 20.0}
            for entry in srow['encountDataInfoList'] or []:
                keep = [t for t in (entry['tagList'] or []) if t.startswith('野生ポケ_WZ')]
                entry['encountDataId'] = row['id']
                entry['tagList'] = keep + tags
                entry['repopProbability'] = {'afterCaptured': 100, 'afterDefeated': 100}
            changed.append(srow['id'])
    out = {**(more_files or {}), **pattern_files}
    out[B.T['encount'] + '.bin'] = encode(enc_schema, enc)
    out[B.T['spawner'] + '.bin'] = encode(spn_schema, spn)
    if qa:
        out[QA.DAMAGE + '.bin'] = QA.no_trainer_damage()
    if spawners:
        assert sorted(set(changed)) == sorted(spawners), (name, changed)
    assert enc_schema.decode(out[B.T['encount'] + '.bin'], enum_names=False) == enc
    assert spn_schema.decode(out[B.T['spawner'] + '.bin'], enum_names=False) == spn
    report = {'zone': WILD_ZONE, 'boss': boss['key'], 'devNo': phase['devNo'], 'level': WILD_LEVEL,
              'spawners_changed': len(set(changed)), 'cool_time_s': 20, 'hp_strengthen': hp,
              'tera_shield': shield, 'giant': giant, 'spawners': sorted(set(changed)),
              **({'qa_aid': {'trainer_damage': 0, 'boss_atk_spatk': QA.QA_POWER}, 'qa_only': True} if qa else {})}
    B.write_overlay(name, out, {**report, 'extra_tags': list(more_tags)})
    return report


def main():
    tag_schema, tags, _ = B.za_table('tag')
    names = {t['tag']: t for db in tags['values'] for r in db['root'] for t in r['tags']}
    species_tag = names[f'Poke{SOURCE_SPECIES:04d}']['tagJpn']
    used = all_action_ids()
    next_id = max(used) + 1000
    files, cloned, tables = {}, [], {}
    for n in range(1, 17):
        stem = f'{TEMPLATE_DIR}/action_template_{n}/action_template_{n}_array'
        schema, value, raw = load(stem)
        assert schema.decode(encode(schema, value), enum_names=False) == value, f'template {n} round trip'
        added = 0
        for db in list(value['values']):
            for row in list(db['root'] or []):
                tagset = actor_tags(row)
                if species_tag in tagset and any(t.startswith('暴走') for t in tagset):
                    new = rename(copy.deepcopy(row), species_tag, NEW_TAG_JPN)
                    old_id, new['actionId'] = row['actionId'], next_id
                    next_id += 1
                    clone_db = copy.deepcopy(db)
                    clone_db['root'] = [new]
                    value['values'].append(clone_db)
                    cloned.append({'table': n, 'from': old_id, 'to': new['actionId'],
                                   'tags': [NEW_TAG_JPN if t == species_tag else t for t in tagset]})
                    added += 1
        if added:
            files[stem + '.bin'] = encode(schema, value)
            again = schema.decode(files[stem + '.bin'], enum_names=False)
            assert again == value
            tables[n] = added
    if not cloned:
        raise ValueError('no rogue templates found for the source species')
    assert len({c['to'] for c in cloned}) == len(cloned) and not ({c['to'] for c in cloned} & used)
    # Tera shield: at heat-up stage 2 the boss gets Reflect and Light Screen for good (stock barrier
    # effects stand in for Violet's shield until that effect is ported), once.
    st_schema, st_value, _ = load(SET_TAG)
    shield_ids = []
    for tag, prop in (('Waza_ReflectorSetter', '#$Lifetime=Inf'), ('Waza_HikarinokabeSetter', '#$Lifetime=Inf'),
                      (SHIELD_FX[0], '#$Lifetime=Inf'), (SHIELD_DONE[0], None)):
        row = {'version': 1.0, 'actionId': next_id, 'tag': tag, 'tagProperty': prop}
        st_value['values'].append({'root': [row]})
        shield_ids.append(next_id)
        next_id += 1
    files[SET_TAG + '.bin'] = encode(st_schema, st_value)
    assert st_schema.decode(files[SET_TAG + '.bin'], enum_names=False) == st_value
    t1_stem = f'{TEMPLATE_DIR}/action_template_1/action_template_1_array'
    t1_schema = Schema((B.ZA / (t1_stem + '.bfbs')).read_bytes())
    t1 = t1_schema.decode(files[t1_stem + '.bin'], enum_names=False)
    base = next(r for db in t1['values'] for r in db['root'] if r['actionId'] == cloned[0]['to'])
    shield = copy.deepcopy(base)
    shield['actionId'] = next_id
    next_id += 1
    cond = shield['actorSettings'][0]['actorTags']
    pattern = copy.deepcopy(cond[0])

    def want(tag):
        c = copy.deepcopy(pattern)
        c['tagParams'][0]['tag'] = tag
        c['tagParams'][0]['isNot'] = False
        return c
    shield['actorSettings'][0]['actorTags'] = [want(NEW_TAG_JPN), want(HEAT2), want(SHIELD_PENDING[1])]
    data = shield['actionDatas'][0]
    for slot, action in zip(('actParam1s', 'actParam2s', 'actParam3s', 'actParam4s'), shield_ids):
        data[slot][0]['probability'] = 100
        data[slot][0]['actionId'] = action
    t1['values'].append({'root': [shield]})
    files[t1_stem + '.bin'] = encode(t1_schema, t1)
    assert t1_schema.decode(files[t1_stem + '.bin'], enum_names=False) == t1
    # New tag, registered next to the stock rogue tag.
    home = next(r for db in tags['values'] for r in db['root'] if any(t['tag'] == 'Uncontrollable' for t in r['tags']))
    if NEW_TAG in names:
        raise ValueError('tag exists')
    plain = copy.deepcopy(names['UncontrollableAura'])
    plain.update(tag=NEW_TAG, tagJpn=NEW_TAG_JPN)
    home['tags'].append(plain)
    for (tag, jpn), removes in ((SHIELD_PENDING, SHIELD_DONE[0]), (SHIELD_DONE, SHIELD_PENDING[0])):
        extra_tag = copy.deepcopy(names['Heat2_Not_Performed'])
        extra_tag.update(tag=tag, tagJpn=jpn)
        extra_tag['removes'] = [{'tag': removes}]
        home['tags'].append(extra_tag)
    # Tera aura tags live in the same tag table, so one build can carry pattern and Tera together.
    tera_files, sizes = {}, {}
    wrapper_template = TS.template_bytes()
    for short, index, letter, _source, body in TS.collect():
        ptcl = f'ik_effect/data/battle/tera/{short}.ptcl'
        tera_files[ptcl] = body
        tera_files[f'world/ik_obj_template/effect/battle/tera/{short}_/{short}_0.trsot'] = TS.wrapper(wrapper_template, short, ptcl)
        sizes.setdefault((index, letter), []).append((len(body), short))
    chosen = {index: max(v)[1] for (index, letter), v in sizes.items() if letter == 'e'}
    tera_made = TS.tera_tags(tags, chosen)
    # A lasting Tera look: Violet's "jewel poke" sparkle (the particle a Terastallized Pokemon carries),
    # as its own tag. The per-type aura tags above use the one-shot crystal burst.
    crystal_files, crystals = TS.field_crystals(wrapper_template)
    tera_files.update(crystal_files)
    sparkle = copy.deepcopy(names['Heat1_Aura'])
    sparkle.update(tag='Tera_Sparkle', tagJpn=SPARKLE_JPN, removes=None)
    for prop in sparkle['defaultProperties']:
        if prop['name'] == '$ObjectCreate':
            short = crystals['ef_jewel_poke00']
            prop['value'] = f'world/ik_obj_template/effect/battle/tera/{short}_/{short}.trsot'
    home['tags'].append(sparkle)
    shield_fx = copy.deepcopy(names['Heat1_Aura'])
    shield_fx.update(tag=SHIELD_FX[0], tagJpn=SHIELD_FX[1], removes=None)
    for prop in shield_fx['defaultProperties']:
        if prop['name'] == '$ObjectCreate':
            prop['value'] = 'world/ik_obj_template/effect/battle/tera/tshield_/tshield.trsot'
    home['tags'].append(shield_fx)
    shield_ptcl = 'ik_effect/data/battle/tera/tshield.ptcl'
    shield_files = {shield_ptcl: (TS.CACHE / SHIELD_PARTICLE).read_bytes(),
                    'world/ik_obj_template/effect/battle/tera/tshield_/tshield_0.trsot':
                        TS.wrapper(wrapper_template, 'tshield', shield_ptcl)}
    tera_files.update(shield_files)
    files.update(shield_files)        # the shield effect ships with the pattern itself
    tag_file = B.T['tag'] + '.bin'
    files[tag_file] = encode(tag_schema, tags)
    assert tag_schema.decode(files[tag_file], enum_names=False) == tags
    extra = {'pattern_tag': NEW_TAG_JPN, 'pattern_tag_english': NEW_TAG, 'source_species': SOURCE_SPECIES,
             'templates_cloned': len(cloned), 'by_table': tables, 'intro_done_tag': INTRO_DONE,
             'tera_shield': {'template': shield['actionId'], 'set_tag_actions': shield_ids,
                             'pending_tag': SHIELD_PENDING[1], 'trigger': HEAT2}}
    B.write_overlay('paldea-rogue-pattern', files, extra)
    (B.ROOT / 'W9-pattern-01.json').write_text(json.dumps({**extra, 'clones': cloned}, indent=1, ensure_ascii=False),
                                              encoding='utf-8')
    ctx = B.Context()
    raids, _ = B.convert_raids(ctx, picked_species=set())
    swap_files, info = B.build_swap(raids, ctx, pattern=NEW_TAG_JPN)
    spn_file = B.T['spawner'] + '.bin'
    spn_schema = Schema((B.ZA / (B.T['spawner'] + '.bfbs')).read_bytes())

    def with_tags(more):
        spn = spn_schema.decode(swap_files[spn_file], enum_names=False)
        rows = B.find_rows(spn)
        for sid in B.SWAP_TARGETS:
            rows[sid][1]['encountDataInfoList'][0]['tagList'] += more
        return {**files, **swap_files, spn_file: encode(spn_schema, spn)}
    B.write_overlay('paldea-boss-swap-own', with_tags([INTRO_DONE]), {'swap': info, **extra})
    B.write_overlay('paldea-tera-shield-swap', with_tags([INTRO_DONE, SHIELD_PENDING[1]]), {'swap': info, **extra})
    type_tag = TYPE_TAG.format(t=TEST_TERA_TYPE)
    B.write_overlay('paldea-tera-type-swap', with_tags([INTRO_DONE, type_tag]),
                    {'swap': info, 'type_tag': type_tag, 'experimental': True, **extra})
    wild = wild_zone_boss(raids, info, files)
    wild_zone_boss(raids, info, files, 'paldea-wildzone-boss-reach', hp=REACH_HP)   # TR-W9-WZF
    # Story-free routes for T1t and T1b/T1g: same Wild Zone 1 spawners.
    wild_zone_boss(raids, info, files, 'paldea-wildzone-tera-type', [type_tag], hp=REACH_HP)   # TR-W9-WZY
    name_tag = TYPE_TAG.format(t=TEST_TERA_TYPE_NAME)
    wild_zone_boss(raids, info, files, 'paldea-wildzone-tera-type-name', [name_tag], hp=REACH_HP)   # TR-W9-WZY2
    titan = next((b for b in B.convert_titans(ctx) if all(p['za_model'] for p in b['phases'])), None)
    if titan:   # Titans: giant, raised stats, no Mega and no Tera, so no shield tag
        wild_zone_boss(raids, info, files, 'paldea-wildzone-titan', hp=40, boss=titan, shield=False,
                       giant=True)   # TR-W9-WZG
    wild_zone_boss(raids, info, files, 'paldea-wildzone-tera-boss', [tera_made['DRAGON'], SPARKLE_JPN], tera_files)
    # 2026-11-30 focused field overlays (one spawner cluster + QA aid). Names kept short (path limit).
    focus = dict(hp=REACH_HP, spawners=FOCUS_SPAWNERS, qa=True)
    wild_zone_boss(raids, info, files, 'paldea-wz1-fight-qa', **focus)
    wild_zone_boss(raids, info, files, 'paldea-wz1-typeprobe-qa', [TYPE_PROBE_TAG], **focus)
    if titan:
        wild_zone_boss(raids, info, files, 'paldea-wz1-titan-qa', boss=titan, shield=False, giant=True,
                       **dict(focus, hp=40))
    print(json.dumps({**extra, 'files': len(files), 'wild_zone_boss': wild, 'self_test': 'ok'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
