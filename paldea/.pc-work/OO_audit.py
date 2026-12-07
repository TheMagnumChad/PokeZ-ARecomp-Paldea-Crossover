"""OO: write D:/Games/Paldea/temp/oo-coverage.tsv (read-only over D: stages; every cell carries its file evidence).

Columns: trainer | SV model pack (chars3g-full-02) | battle NPC placement (builder, stage, npc id) |
tf22 name key (stage table row) | asset row template before OO (stock Z-A stand-in or W24 id) |
existing W24 -sv/-svg stage binding (before OO) | OO stage binding | battle spec route (existing) | OO spec | gap/notes
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import OO_overlay as OO  # noqa: E402
import W24_sv_overlay as O  # noqa: E402

P = OO.PRIVATE
PACKS = P / 'w24/chars3g-full-02'
OUTF = Path('D:/Games/Paldea/temp/oo-coverage.tsv')
S_ASSET, S_PLACE = O._schema(O.ASSET), O._schema(O.PLACEMENT)


def tables(stage):
    a, p = O._find(stage, O.ASSET + '.bin'), O._find(stage, O.PLACEMENT + '.bin')
    assets = {r['assetId']: r for r in S_ASSET.decode(a.read_bytes())['root']}
    rows = {}
    for g in S_PLACE.decode(p.read_bytes())['values']:
        for r in g['root']:
            rows[r['id']] = r['assetId']
    return assets, rows


def row_of(stage, npc):
    assets, rows = tables(stage)
    aid = rows.get(npc)
    if not aid:
        return None
    info = assets[aid]['npcInfoList'][0]
    return aid, info.get('name') or '', info['objectTemplateId']


def old_svg():
    """npc id -> [(stage, key)] over every sealed sv-manifest under w24/sv-stages (excluding the oo stages)."""
    out = {}
    for mf in sorted(O.OUT.glob('*/sv-manifest.json')):
        name = mf.parent.name
        if name.endswith('oosvg'):
            continue
        m = json.loads(mf.read_text(encoding='utf-8'))
        for npc, key in m['npcs'].items():
            out.setdefault(npc, []).append((name, key))
    return out


def pack_note(key):
    d = PACKS / key / 'pack-manifest.json'
    if not d.is_file():
        return f'{key}: NO PACK'
    m = json.loads(d.read_text(encoding='utf-8'))
    return f'{key} (chars3g-full-02/{key}/pack-manifest.json {m.get("version")}, template {m["template"]["id"] if "template" in m and "id" in m["template"] else "?"})'


def main():
    rows = []
    dk01 = P / 'chatgpt/FR/DK/release/w6t-league-01-tf22/stock'
    w25 = OO.W25_TF22
    npcs = OO.dk_actors()
    prior = old_svg()
    spec_dir = HERE
    for i, (role, (name, key)) in enumerate(OO.ROLE_KEY.items()):
        npc = npcs[role]
        r1 = row_of(dk01, npc)
        r2 = row_of(w25, npc)
        new = row_of(O.OUT / 'w25-qaopen-field-tf22-oosvg', npc) if False else None
        old = prior.get(npc, [])
        old_txt = '; '.join(f'{s}={k}' for s, k in old[:4]) + (f' (+{len(old) - 4} more)' if len(old) > 4 else '') or 'none'
        svg = [s for s, _ in old if s.endswith('svg')]
        oo_tab = {s: row_of(O.OUT / s, npc) for s in OO.STAGES}
        oo_txt = '; '.join(f'{s}: tpl {r[2]} name {r[1][:14]}' for s, r in oo_tab.items() if r)
        route_old = {0: 'DK_run Katy route: D:/Games/Paldea/temp/lf2/lf2-10-spec.json (tf22, league-02, qa-open); tf7 .pc-work/DK_katy_cortondo_01-tf7-spec.json; ET/EY combined .pc-work/EY_ey-combined-a01-tf8-spec.json'}.get(
            i, f'W25_run.control leader route (W25_run.py:310-319 Tulip c01 pattern) - no {name} run existed; DK_run only drives actors[0]=Katy (DK_run.py "actor = m[\'actors\'][0]")')
        oo_spec = (f'.pc-work/W25_oo-s{i + 1:02}-spec.json' + ('; .pc-work/OO_oo-k01-spec.json' if i == 0 else ''))
        placement = (f'DK_league.py ROLES/placements (npc {npc}, spawner/court bae_pld_dkl_{i:04}); stage '
                     f'chatgpt/FR/DK/release/w6t-league-0{{1,2}}-tf22/stock/manifest.json; W25 qa-open: w25/r/qa-open-field-tf22/stock')
        rows.append([
            f'{name} ({role})', pack_note(key), placement,
            f'YES: {r1[0][:26]} name={r1[1]} (DK league-01-tf22 stock tables; LF_trainer_names.patch_imported from DK_league.py:217-220)' if r1 else 'NO',
            f'{r1[2]} (stock Z-A stand-in id < 4000)' if r1 and r1[2] < 4000 else str(r1[2] if r1 else '?'),
            (f'-svg built on tf4/tf6/tf7 bases only (no name key): {old_txt}' if svg else
             f'only REV02/03 -sv stages (hang): {old_txt}') if old else 'none',
            oo_txt or 'MISSING', route_old, oo_spec,
            'OO overlay keeps the tf22 name key per NPC (own alias row); native battle unverified' if i != 10 else
            'same Larry pack/template as Medali leader but separate name-key alias; native battle unverified'])
    # Nemona extra placements, Arven, Penny
    ek5 = P / 'ek5-tf22'
    r = row_of(ek5, 'npc_pld_ek_estate_nemona')
    rows.append(['Nemona (EK5 opening rival, npc_pld_ek_estate_nemona)', pack_note('tr0040_friend-tr0040_00'),
                 'EK5_stage.py:73 NEMONA; stage private/ek5-tf22 (overlay/mods tables)',
                 f'YES: {r[0][:26]} name={r[1]} (EK5_stage.py:583 patch_imported TRNAME_NEMO)' if r else 'NO',
                 f'{r[2]} (stock)' if r else '?', 'only the house-view stages ns-ek5-house-{nemo,ntnemo,nunemo}-01 (Mom spot, not this NPC)',
                 'none', 'ek5-tf22 route EK5_ek5-a/b + D:/Games/Paldea/temp/lf/specs/lf-ek5-a-spec.json', 'none (stage not overlaid yet)',
                 'GAP: overlay w/ kind w6t-like mapping for npc_pld_ek_estate_nemona -> tr0040_00; EK5 stage tables differ from W25 so a new OO stage + lf-ek5 wrapper needed'])
    r = row_of(P / 'w6t-03-t1-f3-r2-tf22', 'npc_pld_w6_nemona')
    rows.append(['Nemona (W6C Los Platos fight, npc_pld_w6_nemona)', pack_note('tr0040_friend-tr0040_00'),
                 'W6C stage (w6c-*), carried by every W6T stage; private/w6t-03-t1-f3-r2-tf22 placement',
                 f'NO: asset {r[0]} name="{r[1]}"' if r else 'NO', f'{r[2]} (stock)' if r else '?',
                 'W6_CAST in W24_sv_overlay.py (jm-ch-compass-qa-tf6-w6-g01, tr0040_00); no tf22', 'none',
                 'W6C_w6c-nemo-a09 etc. (tf21 Fix 21 route)', 'none', 'GAP: tf22 name key absent for W6C Nemona; W6_CAST rows need tf22 base'])
    rows.append(['Nemona (PG badge battles x8 gyms, npc ..._w6t_pg_nemona_<kind>)', pack_note('tr0040_friend-tr0040_00'),
                 'PG_progression.py:198-230 nemona_sites/nemona_spawn; stage chatgpt/ET/r1-tf22/pg2/stock-qa-open (8 sites)',
                 'YES: pld_tr_* name rows for all 8 (PG_progression.py:349-352)', '1258 (stock) x8', 'none', 'none',
                 'EY/ET combined leader route (PG_pg-badge-a01-tf7)', 'none',
                 'GAP: needs overlay on the ET effective2 stage (final tables) - not built here'])
    rows.append(['Arven', pack_note('tr0070_senior-tr0070_00') + ' (+tr0070_30)',
                 'NONE: no battle NPC placed in any stage (EJ_story_coverage.md rows 11/32/42 "missing"; J_trainer_summary.md has 12 Violet team rows as data only)',
                 'NO', 'n/a', 'none', 'none', 'none', 'none',
                 'GAP: needs a placement + talk/battle builder first (lighthouse fight, Titan help, Ace Academy); then W24 key tr0070_senior-tr0070_00'])
    rows.append(['Penny', pack_note('tr0050_junior-tr0050_00') + ' (+_30, _50)',
                 'NONE: no battle NPC placed (EJ_story_coverage.md rows 12/38 "missing")',
                 'NO', 'n/a', 'none', 'none', 'none', 'none',
                 'GAP: as Arven (Star-grunt rescue, courtyard fight); W24 key tr0050_junior-tr0050_00'])
    head = ['trainer', 'SV model pack', 'battle NPC placement', 'tf22 name key', 'asset template before OO', 'existing W24 binding',
            'OO stage binding', 'existing battle spec route', 'OO spec', 'gap / notes']
    OUTF.write_text('\n'.join('\t'.join(c.replace('\t', ' ').replace('\n', ' ') for c in row) for row in [head, *rows]) + '\n',
                    encoding='utf-8')
    print(len(rows), 'rows ->', OUTF)


if __name__ == '__main__':
    main()
