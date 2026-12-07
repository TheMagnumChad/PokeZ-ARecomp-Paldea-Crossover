"""WJ r27: projection-03avnsc = WJ_ct_restore's 03avns + habitat records for the custom spawns (owner rules, 2026-12-04):
  * Rushing Currents 881, Gnawing Vines 882, Restless Sparks 883 (plan dev = slot 881-883): spawn among the Paradox
    Pokemon in Area Zero. SV keeps NO habitat records for any Paradox species (stock and Compass: 0 records for
    Great Tusk .. Iron Valiant), so there is no SV row to copy. These get every Paldea grid cell whose nearest map marker
    is SV's own Area Zero marker, ymap_mission_place_name_a_w23 "The Great Crater of Paldea" (CT's place rule), so the
    line reads "Near The Great Crater of Paldea" in SV's wording.
  * Mosslax (143 form 1): 0.5% replacement of any spawn in Timeless Woods (Kitakami) -> every Kitakami cell that has
    a spawn record and whose nearest marker is ymap_place_name_subarea_su01forest (Timeless Woods).
  * Decorator Smeargle (235 form 1): 0.5% replacement of any wild Smeargle -> a copy of Smeargle's records (all regions;
    SV has Smeargle in Blueberry only) as form 1.
Records are both-edition. Everything else is CT's code via WJ_ct_restore / WJ_ct_allver (CT's file unchanged).
Output: chatgpt/CT/{ws}w17-sv-pokedex-03-<edition>-<profile>-projection-03avnsc-seal-01
Usage: WJ_ct_custom.py stage compass [--edition E]
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_ct_restore as rs           # noqa: E402

ct = rs.ct
PROJECTION = 'projection-03avnsc'
PARADOX = (881, 882, 883)
CRATER, WOODS = 'ymap_mission_place_name_a_w23', 'ymap_place_name_subarea_su01forest'
ADDED = {}
_restored = rs.source_data_restored


def markers(decoded, names, region):
    world, span = ct.REGIONS[region]
    out = {}
    for row in decoded[ct.place_stem(region)]:
        label = row['PlaceNameMstxtLabl'].removeprefix('msg_')
        p = row['Field3DPos']
        if all(label in bank for bank in names.values()) and 0 <= p['x'] <= span and 0 <= p['z'] <= span:
            out[label] = (p['x'], -p['z'])
    return out


def nearest_cells(region, marks, label):
    """cells whose nearest marker is `label` (same rule as CT_dex_distribution.project's location())."""
    span = ct.REGIONS[region][1]
    cells = []
    for y in range(ct.GRID_SIZE):
        for x in range(ct.GRID_SIZE):
            west, north, east, south = ct.cell_bounds(region, x, y)
            if south <= -span:
                continue
            cx, cz = (west + east) / 2, (south + north) / 2
            if min(marks, key=lambda k: ((marks[k][0] - cx) ** 2 + (marks[k][1] - cz) ** 2, k)) == label:
                cells.append((x, y))
    return cells


def rec(dev, form, x, y):
    return {'devNo': dev, 'formNo': form, 'versionA': True, 'versionB': True, 'gridParam': {'x': x, 'y': y}}


def source_data_custom(layer, languages):
    decoded, names, owners = _restored(layer, languages)
    from W13_compass_consumers import DEX
    tab = {r: ct.POKEDEX + DEX[r] for r in DEX}
    crater = nearest_cells('paldea', markers(decoded, names, 'paldea'), CRATER)
    spawned = {(r['gridParam']['x'], r['gridParam']['y']) for row in decoded[tab['kitakami']]
               for r in row['distribution_data_list']}
    woods = sorted(set(nearest_cells('kitakami', markers(decoded, names, 'kitakami'), WOODS)) & spawned)
    add = {'paldea': [rec(d, 0, x, y) for d in PARADOX for x, y in crater], 'kitakami': [rec(143, 1, x, y) for x, y in woods]}
    for region, t in tab.items():
        add.setdefault(region, [])
        add[region] += [dict(r, formNo=1) for row in decoded[t] for r in row['distribution_data_list']
                        if r['devNo'] == 235 and r['formNo'] == 0]
    for region, recs in add.items():
        have = {(r['devNo'], r['formNo']) for row in decoded[tab[region]] for r in row['distribution_data_list']}
        assert not have & {(r['devNo'], r['formNo']) for r in recs}, f'{region}: custom key already has records'
        if recs:
            decoded[tab[region]] = list(decoded[tab[region]]) + [{'distribution_data_list': recs}]
        ADDED[region] = sorted({f"{r['devNo']}-{r['formNo']}": 0 for r in recs})
    ADDED['cells'] = {'crater': len(crater), 'timeless_woods': len(woods)}
    return decoded, names, owners


def install():
    rs.install()
    ct.source_data = source_data_custom
    ct.PROJECTION = PROJECTION


if __name__ == '__main__':
    cmd, profile, *rest = sys.argv[1:]
    rs.av.W17_edition.resolve(rest)
    assert cmd == 'stage' and profile != 'stock'
    install()
    print(json.dumps(ct.stage(profile) | {'national_added': rs.av.NATIONAL_ADDED, 'restored': rs.RESTORED, 'custom': ADDED}))
