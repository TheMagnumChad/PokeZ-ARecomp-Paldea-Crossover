"""WJ r23: all-versions twin of CT_dex_distribution.py (CT's file is unchanged and imported).

User rule: no version-exclusive spawns. Every exclusive of either edition spawns for everyone, as in Compass. CT's
project() keeps only distribution records flagged for the selected edition (record['version' + A/B]). This twin keeps a
record when ANY edition has it, so the dex habitat pages agree with the all-versions spawn layers.
Everything else is CT's code: same tables, blacklist, markers, text and seal format. Only the projection name changes:
  chatgpt/CT/{ws}w17-sv-pokedex-03-<edition>-<profile>-projection-03av-seal-01
Measured on the player's Violet (WJ_r23_notes.md):
  * compass: SV-Compass has no edition-only records (0 A-only / 0 B-only in all 3 regions), so the av stage has the
    same entries as CT's compass seal; its romfs files are byte-equal (checked by `compare`).
  * stock: Violet drops 13 Paldea, 2 Kitakami and 2 Blueberry Scarlet-only keys; the av stage keeps them.
--national (projection-03avn): CT's plan (w17/dex-plan-01) only has species with an SV regional or Z-A dex number, so
CT drops distribution keys of species that are only in our National view. Under Compass that is Perrserker 863 and
Sneasler 903 (Paldea wild spawns, 2 rows each). With --national they get a plan row at their National-view slot
(w17-dex-order-01 view 5) and therefore a habitat line msg_ui_pokedex_sp_ct_p1_wrld_<slot>_<form>.
Usage: WJ_ct_allver.py stage stock|compass|compass-partial [--national] [--edition E]
       WJ_ct_allver.py compare stock|compass   (av seal vs CT's seal: entries gained, romfs files equal or not)
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import CT_dex_distribution as ct      # noqa: E402
import W17_edition                    # noqa: E402

PROJECTION = 'projection-03av'
_project = ct.project
_stage_data = ct.stage_data
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')      # literal: WJ_player_steps keys it per copy
VIEWS = 'w17-dex-order-01/data/w17-dex-views-wj.txt'
NATIONAL_ADDED = []


def project_all_versions(region, rows, blacklist, edition, markers):
    """CT's project() with the edition gate widened to 'any edition has this record'."""
    key = 'version' + edition
    widened = [dict(row, distribution_data_list=[dict(rec, **{key: rec['versionA'] or rec['versionB']})
                                                 for rec in row['distribution_data_list']]) for row in rows]
    return _project(region, widened, blacklist, edition, markers)


def national_slots():
    rows = [line.split() for line in (PRIVATE / VIEWS).read_text(encoding='utf-8').splitlines()]
    return {int(r[2]) for r in rows if len(r) > 2 and r[0] == '5'}


def stage_data_national(decoded, names, plan, edition):
    """Add plan rows (slot = dev) for distribution species with no plan row whose slot is in the National view."""
    from W13_compass_consumers import DEX
    known, national = {r['dev'] for r in plan['species']}, national_slots()
    devs = {rec['devNo'] for r in DEX for row in decoded[ct.POKEDEX + DEX[r]] for rec in row['distribution_data_list']}
    extra = [{'dev': d, 'slot': d, 'national_only': True} for d in sorted(devs - known) if d in national]
    NATIONAL_ADDED[:] = [r['dev'] for r in extra]
    return _stage_data(decoded, names, dict(plan, species=plan['species'] + extra), edition)


def install(national=False):
    global PROJECTION
    if national:
        PROJECTION = 'projection-03avn'
        ct.stage_data = stage_data_national
    ct.project = project_all_versions
    ct.PROJECTION = PROJECTION


def seal(profile, projection):
    from W17_dex import SV_SOURCE
    return SV_SOURCE.workspace(ct.ROOT) / f'{ct.MOD}-{W17_edition.from_env()}-{profile}-{projection}-seal-01'


def compare(profile, projection=PROJECTION):
    old, new = seal(profile, 'projection-03'), seal(profile, projection)
    a = json.loads((old / 'map-distribution.json').read_text(encoding='utf-8'))['regions']
    b = json.loads((new / 'map-distribution.json').read_text(encoding='utf-8'))['regions']
    ma = json.loads((old / 'manifest.json').read_text(encoding='utf-8'))['files']
    mb = json.loads((new / 'manifest.json').read_text(encoding='utf-8'))['files']
    return {'old': str(old), 'new': str(new),
            'entries': {r: [len(a[r]['entries']), len(b[r]['entries'])] for r in b},
            'gained': {r: sorted(set(b[r]['entries']) - set(a[r]['entries'])) for r in b},
            'lost': {r: sorted(set(a[r]['entries']) - set(b[r]['entries'])) for r in b},
            'files_equal': ma == mb, 'files_differ': sorted(p for p in mb if ma.get(p) != mb[p])}


if __name__ == '__main__':
    cmd, profile, *rest = sys.argv[1:]
    national = '--national' in rest
    W17_edition.resolve([a for a in rest if a != '--national'])
    if cmd == 'stage':
        install(national)
        print(json.dumps(ct.stage(profile) | {'national_added': NATIONAL_ADDED}))
    else:
        print(json.dumps(compare(profile, 'projection-03avn' if national else PROJECTION)))
