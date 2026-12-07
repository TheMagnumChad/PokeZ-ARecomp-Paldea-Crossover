"""VQ95: VT3's Compass rules for the teaser, as a VH overlay() hook (VH_COMPASS=1; default off).

VT wrote them as edits to VH_nemona.sv_facts/correct_nemona_row (temp/vt/patches/VH_nemona-compass.patch). Those run in
the 25-minute scratch mount, so every Compass spec would need a rebuilt base. Here the same rules patch THIS run's
copy of the staged trdata at launch (like VH_ITEM_BALLS / VH_VISIT_UNLOCK), so the next seal is a re-key.

Compass 2.1.1.1 vs Violet 4.0, battle 1 (rival_01_{kusa,hono,mizu}; read from the player's Violet + Compass layer):
  aiWeak True -> False, aiHigh False -> True, poke1 talentValue 25 -> 15 (all six), changeGem False -> True (Tera).
  Gift common_0065_*: tokusei SET_1 -> RANDOM_123, talentType V_NUM 2 (>= 2 perfect IVs), rareType DEFAULT.
Applied: aiWeak, aiHigh and talentValue onto Nemona's Z-A row (the Z-A schema has all three).
Not applied: changeGem. Z-A trdata has no Tera field; Nemona's Tera needs the Tera work (KP), so it is reported only.
Gift: the fixture keeps ability slot 1 and IV 31 (sprig-starter-v1), which RANDOM_123 + V_NUM 2 allow; checked, not changed.
"""
import json
from pathlib import Path

TR = 'world/data/trainer/trdata/trdata_array'
GIFT = 'world/data/event/event_add_pokemon/eventAddPokemon/eventAddPokemon_array'
ZA_TR = 'world/ik_data/trainer/trdata/trdata_array.bin'


def compass_rows(violet, sv_trid, choice):
    from sv_source import Source, compass, read_layered
    from W9_flat import Schema
    got = read_layered([TR + '.bin', TR + '.bfbs', GIFT + '.bin', GIFT + '.bfbs'], compass(Source('violet', violet)),
                       seconds=120, limit=64 << 20)
    owners = {p: got[p][0] for p in (TR + '.bin', GIFT + '.bin')}
    row = next(r for r in Schema(got[TR + '.bfbs'][1]).decode(got[TR + '.bin'][1])['values'] if r['trid'] == sv_trid)
    gv = Schema(got[GIFT + '.bfbs'][1]).decode(got[GIFT + '.bin'][1])
    key, = (k for k, v in gv.items() if isinstance(v, list))
    gift, = (r['pokeData'] for r in gv[key] if r.get('label') == f'common_0065_{choice}')
    return row, gift, owners


def vh_merge(overlay_romfs, event, choice, violet, sv_trid, require):
    from W9_flat import Schema
    from W9_flat_write import encode
    row, gift, owners = compass_rows(violet, sv_trid, choice)
    require(all(str(o).startswith('compass:') for o in owners.values()), f'VQ95: Compass layer missing: {owners}')
    require(gift['tokusei'] == 'RANDOM_123' and gift.get('talentType') == 'V_NUM' and gift.get('talentVnum', 0) >= 2,
            f'VQ95: Compass gift rule changed: {gift.get("tokusei")}, {gift.get("talentType")} {gift.get("talentVnum")}')
    t = Path(overlay_romfs) / ZA_TR
    sch = Schema(event.w._za(event.w.TRDATA_BFBS))
    value = sch.decode(t.read_bytes())
    za, = (r for r in value['values'] if r['trid'] == event.trid(choice))
    before = {'aiWeak': za['aiWeak'], 'aiHigh': za['aiHigh'], 'talentValue': dict(za['poke1']['talentValue'])}
    require(set(row['poke1']['talentValue']) == set(za['poke1']['talentValue']), 'VQ95: talentValue keys differ')
    za['aiWeak'], za['aiHigh'] = bool(row['aiWeak']), bool(row['aiHigh'])
    za['poke1']['talentValue'] = dict(row['poke1']['talentValue'])
    out = encode(sch, value)
    require(sch.decode(out) == value, 'VQ95: Compass trdata readback')
    t.unlink()                                  # a copy (VQ_fresh.install), never a link into the store
    with open(t, 'xb') as f:
        f.write(out)
    return {'owners': owners, 'before': before,
            'after': {'aiWeak': za['aiWeak'], 'aiHigh': za['aiHigh'], 'talentValue': za['poke1']['talentValue']},
            'not_applied': {'changeGem': bool(row.get('changeGem'))}, 'gift': {k: gift.get(k) for k in
                                                                               ('tokusei', 'talentType', 'talentVnum', 'rareType')}}


if __name__ == '__main__':   # dry check against a copy: VQ_compass_vh.py OVERLAY_ROMFS_COPY
    import sys
    import EK5_stage as E
    from VH_nemona import VIOLET, STARTERS
    def need(ok, msg):
        if not ok:
            raise SystemExit(msg)
    print(json.dumps(vh_merge(sys.argv[1], E, 'kusa', VIOLET, STARTERS['kusa'][3], need), indent=1, default=str))
