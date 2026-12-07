"""XT round 30: user rule "no version-specific spawns" - every species exclusive to either edition spawns for every
player (as the Compass balance mod does). Check over a wild layer: for each exclusive line, the number of spawn points
(spawner objects whose spawner row lists an encounter of the line).
Points = transform rows named in appearanceSpawnerObjectInfoList of a spawner row that references (encountDataId) an
encount row with devNo in the line (devNo through the W12 slot remap, inverted).
Region from the layer name (k1/dk1 = Kitakami lines, b2/db1 = Blueberry lines, else Paldea's 14 lines).
Area Zero's exclusive paradox species are not in any XT layer yet (W4Z import), so they are not checked.
Usage: XT_version_check.py LAYER [LAYER...]    exit 1 if any line has zero points in any layer (build gate)
       LAYER = a private/ folder name with <name>.json files table (XT format) or a W5D overlay-manifest.json folder.
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
STOCK = re.compile(r'^id_(spn_a\d|spn_outzone|zdm)')   # Z-A stock rows copied with the whole table: not counted
# Exclusive lines per region = species whose rows are single-version in PLAIN SV (sv_source, no Compass layer;
# measured round 30: Compass makes every row both-version in all three regions).
DLC = {'kitakami': {'scarlet': {'Gligar': (207, 472), 'Cramorant': (845,)}, 'violet': {'Aipom': (190, 424), 'Morpeko': (877,)}},
       'blueberry': {'scarlet': {'Cranidos': (408, 409), 'Vulpix': (37, 38)},
                     'violet': {'Sandshrew': (27, 28), 'Shieldon': (410, 411)}}}   # Blueberry Vulpix/Sandshrew = Alolan (form 1)
LINES = {   # SV Scarlet-only / Violet-only lines (national dex numbers), Paldea
    'scarlet': {'Larvitar': (246, 247, 248), 'Stunky': (434, 435), 'Drifloon': (425, 426), 'Skrelp': (690, 691),
                'Oranguru': (765,), 'Stonjourner': (874,), 'Deino': (633, 634, 635)},
    'violet': {'Bagon': (371, 372, 373), 'Misdreavus': (200, 429), 'Gulpin': (316, 317), 'Clauncher': (692, 693),
               'Passimian': (766,), 'Eiscue': (875,), 'Dreepy': (885, 886, 887)},
}
TABLES = (('spawner', 'pokemon_spawner_data_array.bin'), ('transform', 'pokemon_spawner_transform_array.bin'),
          ('encount', 'encount_data_array.bin'))


def files_of(layer):
    d = PRIV / layer
    if (d / f'{Path(layer).name}.json').exists():
        files = json.loads((d / f'{Path(layer).name}.json').read_text())['files']
        return {rel: d / 'romfs' / rel for rel in files}
    m = json.loads((d / 'overlay-manifest.json').read_text())
    return {f['logical_path']: d / f['relative_file'] for f in m['files']}


def walk_ids(o, out):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == 'encountDataId' and isinstance(v, str):
                out.add(v)
            else:
                walk_ids(v, out)
    elif isinstance(o, list):
        for v in o:
            walk_ids(v, out)


def region_of(layer):
    return 'kitakami' if re.search(r'k1|-dk\d', layer) else 'blueberry' if re.search(r'b2|-db\d', layer) else 'paldea'


def count(layer):
    import W5R_build as w5r
    fs = files_of(layer)
    t = {}
    for k, n in TABLES:
        p, = [v for rel, v in fs.items() if rel.endswith('/' + n)]
        sch, _, _ = w5r.table(k)
        t[k] = [r for g in sch.decode(p.read_bytes(), enum_names=False)['values'] for r in g['root']]
    remap = json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map']
    inv = {int(v): int(k) for k, v in remap.items()}
    dev_of = {e['id']: inv.get(e['devNo'], e['devNo']) for e in t['encount']}
    names = {r['Name'] for r in t['transform']}
    pts = defaultdict(set)
    for r in t['spawner']:
        if STOCK.match(r['id']):
            continue
        ids = set()
        walk_ids(r.get('encountDataInfoList'), ids)
        objs = {o.get('objectName') for o in r.get('appearanceSpawnerObjectInfoList') or []} & names
        for i in ids:
            if i in dev_of:
                pts[dev_of[i]] |= objs
    out = {}
    for ed, lines in (DLC.get(region_of(layer)) or LINES).items():
        for line, devs in lines.items():
            out[f'{ed}:{line}'] = len(set().union(*(pts[d] for d in devs)))
    return out


if __name__ == '__main__':
    bad = []
    for layer in sys.argv[1:]:
        res = count(layer)
        zero = [k for k, v in res.items() if not v]
        bad += [f'{layer}:{k}' for k in zero]
        print(json.dumps({'layer': layer, 'points': res, 'zero': zero}))
    if bad:
        print('FAIL: exclusive lines with no spawn point:', ', '.join(bad))
        sys.exit(1)
    print('PASS: every exclusive line spawns')
