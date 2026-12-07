"""W12Q (Claude T3 child, 2026-12-01): which trainer-party species a W12P revision makes loadable.

Read-only. For every (dev, form) that a required party uses, the status is one of:
  stock   the species/form has a stock Z-A pack (W6L.has_stock_pack)
  packed  a folder of the W12P revision holds its model (W12 catalogue row -> trmdl folder -> pack)
  MISSING neither (a trainer party with it would stall as w6c-yng1-a17a did)
Required sets:
  starters   Sprigatito 906, Fuecoco 909, Quaxly 912 (form 0)
  nemona     every member of every J TrainerData row 'rival*' (Nemona), both editions, all starter branches
  gyms       every member of the AA boss rosters (gym leaders, and for information stars/league/rivals)
  w6t / ec   every member of the generators' pre-drop (-tf7) TrainerData outputs (non-stock trids), lead slot and
             whole party; tf20 drops the W12 slots, so tf7 is the roster the generators wanted
Folder -> (dev, form) comes from the W12 poke_resource_table catalogue (FP revision), not from folder numbers.

  W12Q_coverage.py [--revision w12p-trainer-packs-02] [--json OUT]
"""
from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path, PurePosixPath
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import W12P_pack as P  # noqa: E402
import W6L_party_legal as L  # noqa: E402

PRIVATE = P.PRIVATE
CATALOG = 'ik_pokemon/catalog/catalog/poke_resource_table.trpmcatalog'
STARTERS = {906: 'Sprigatito', 909: 'Fuecoco', 912: 'Quaxly'}


def folder_forms(romfs):
    """{folder name: {(dev, form)}} from the catalogue's trmdl paths (every row, gender variants included)."""
    from W16_flatwalk import Walk
    out = defaultdict(set)
    for row in Walk((Path(romfs) / CATALOG).read_bytes()).root()['f1']:
        key, model = row['f0'], row.get('f1')
        if model:
            out[PurePosixPath(model).parent.name].add((key.get('f0', 0), key.get('f1', 0)))
    return out


def source_romfs(revision):
    r = json.loads((P.mods_root() / revision / P.PAYLOAD / 'w12p.json').read_text(encoding='utf-8'))
    return Path(r.get('source_root') or (P.mods_root() / r['source_mod'])) / 'romfs'


def packed_forms(revision, forms):
    r = json.loads((P.mods_root() / revision / P.PAYLOAD / 'w12p.json').read_text(encoding='utf-8'))
    got, unmapped = set(), []
    for p in r['packs']:
        name = PurePosixPath(p['folder']).name
        if forms.get(name):
            got |= forms[name]
        else:
            unmapped.append(name)
    return got, unmapped, r


def trdata_members(path, stock_ids, schema, dev_ids):
    rows = [r for r in schema.decode(Path(path).read_bytes())['values'] if r['trid'] not in stock_ids]
    lead, party = set(), set()
    for r in rows:
        mons = [(dev_ids[p['devId']], p['formId']) for p in L._party(r)]
        if mons:
            lead.add(mons[0])
            party |= set(mons)
    return len(rows), lead, party


def sv_symbols(dev_ids):
    """'DEV_X' -> Z-A dev for SV-only symbols (> Z-A enum): SV TrainerData DevID enum + W12 species-remap (as
    W6T_trainers.map_species does)."""
    import W6T_trainers as W
    from sv_source import read_layered
    from W9_flat import Schema
    rel = W.SV_TRDATA + '.bfbs'
    sv = W.enum_maps(Schema(read_layered([rel], None, seconds=120, limit=64 << 20)[rel][1]))['DevID']
    remap = json.loads((PRIVATE / 'w12/species-remap-01.json').read_text(encoding='utf-8'))['map']
    return {k: int(remap[str(v)]) for k, v in sv.items() if k not in dev_ids and str(v) in remap}


def required(schema, dev_ids):
    sym = {**sv_symbols(dev_ids), **dev_ids}   # 'DEV_X' -> Z-A dev number
    req, notes = {}, {}
    req['starters'] = {(d, 0) for d in STARTERS}
    j = json.loads((PRIVATE / 'chatgpt/J/trainer_projection.json').read_text(encoding='utf-8'))['groups']
    nem, unknown = set(), set()
    rows = 0
    for edition, group in j.items():
        for row in group:
            if not row['id'].startswith('rival'):
                continue
            rows += 1
            for m in row['team']:
                if m:
                    c = m['candidate']
                    if c['devId'] in sym:
                        nem.add((sym[c['devId']], c['formId']))
                    else:
                        unknown.add(c['devId'])
    req['nemona'] = nem
    notes['nemona'] = {'rows': rows, 'unknown_symbols': sorted(unknown)}
    aa = json.loads((PRIVATE / 'chatgpt/AA/boss_rosters.json').read_text(encoding='utf-8'))['bosses']
    by_kind = defaultdict(set)
    for b in aa:
        for ph in b['phases']:
            for m in ph['team']:
                if m['species_symbol'] in sym:
                    by_kind[b['kind']].add((sym[m['species_symbol']], m['form']))
    for kind, s in by_kind.items():
        req['aa-' + kind] = s
    import W6S_trainer_shape as W6S
    stock_ids = {r['trid'] for r in W6S._stock_rows(schema)}
    outs = sorted(PRIVATE.glob('w6t-*tf7/overlay/mods/*/' + L.TRDATA_REL)) + \
        sorted(PRIVATE.glob('chatgpt/EC-tf7/' + L.TRDATA_REL))
    for path in outs:
        rel = path.relative_to(PRIVATE).parts
        name = 'ec-tf7' if rel[0] == 'chatgpt' else rel[0]
        n, lead, party = trdata_members(path, stock_ids, schema, dev_ids)
        req[name + ':lead'] = lead
        req[name + ':party'] = party
        notes[name] = {'trids': n}
    return req, notes


def coverage(revision=P.FULL_REVISION):
    schema = L._schema()
    dev_ids, _ = L._enums(schema)
    name_of = {v: k for k, v in dev_ids.items()}
    forms = folder_forms(source_romfs(revision))
    packed, unmapped, r = packed_forms(revision, forms)
    req, notes = required(schema, dev_ids)
    table = {}
    for key, want in sorted(req.items()):
        stock = {x for x in want if L.has_stock_pack(*x)}
        pk = {x for x in want - stock if x in packed}
        miss = sorted(want - stock - pk)
        table[key] = {'species_forms': len(want), 'stock': len(stock), 'packed': len(pk), 'missing': len(miss),
                      'missing_rows': [[d, f, name_of.get(d)] for d, f in miss[:25]]}
    starters = {STARTERS[d]: ('stock' if L.has_stock_pack(d, 0) else 'packed' if (d, 0) in packed else 'MISSING')
                for d in STARTERS}
    return {'revision': revision, 'packs': len(r['packs']), 'packed_species_forms': len(packed),
            'unmapped_pack_folders': unmapped, 'skipped': [s['folder'] for s in r.get('skipped', [])],
            'starters': starters, 'notes': notes, 'coverage': table,
            'all_required_missing': sum(v['missing'] for v in table.values())}


def main():
    ap = ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--revision', default=P.FULL_REVISION)
    ap.add_argument('--json', type=Path)
    a = ap.parse_args()
    out = coverage(a.revision)
    text = json.dumps(out, indent=1)
    if a.json:
        a.json.write_text(text, encoding='utf-8')
    brief = {k: v for k, v in out.items() if k != 'coverage'}
    brief['coverage'] = {k: [v['species_forms'], v['stock'], v['packed'], v['missing']]
                         for k, v in out['coverage'].items()}   # [forms, stock, packed, missing]
    print(json.dumps(brief, separators=(',', ':'))[:6000])
    return 1 if out['all_required_missing'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
