"""WJ r28: wj-habitat-time-09 = the owner's final habitat rules (2026-12-05), the shipped default:
  * NO habitat line or map rows for any Paradox Pokemon, SV's own (20) or the customs 881-883 (SV parity: SV keeps no
    habitat records for its paradoxes) -> CT twin stage projection-03avnsn (WJ_ct_custom2.py none);
  * Mosslax (Timeless Woods polygon cells) and Decorator Smeargle (Smeargle's cells) with SV's own rarity comment
    "Very rarely seen." as the habitat's second line.
Byte-identical to the variant wj-habitat-time-08-rare (same code, WJ_habitat_time08.files_for). check also proves zero
habitat rows / lines for every paradox species in every region.
Usage: WJ_habitat_time09.py build | check
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_habitat_time08 as V       # noqa: E402
import WJ_ct_custom2 as C2          # noqa: E402

NAME = 'wj-habitat-time-09'
V.VARIANTS = {NAME: ('03avnsn', True)}


def paradox_check():
    T = V.T
    stage = T.PRIVATE / V.CT.format('03avnsn')
    regions = json.loads((stage / 'map-distribution.json').read_text(encoding='utf-8'))['regions']
    devs = sorted(C2.sv_paradox_devs()) + list(C2.C.PARADOX)
    rows = {r: [k for k in d['entries'] if int(k.split('-')[0]) in devs] for r, d in regions.items()}
    from W17_mount import verify
    slot = {r['dev']: r['slot'] for r in verify()[1]['species']}
    slots = {slot.get(d, d) for d in devs}
    lines = {}
    for lang in T.LANGS:
        m = T.bank(T.PRIVATE / NAME / 'romfs', lang)
        lines[lang] = [l for l in m.labels if (x := T.H.LABEL.fullmatch(l)) and int(x.group(2)) in slots]
    dist_equal = (T.PRIVATE / NAME / 'romfs' / T.H.DIST).read_bytes() == (stage / 'romfs' / T.H.DIST).read_bytes()
    return {'paradox_species': len(devs), 'rows_per_region': {r: len(v) for r, v in rows.items()},
            'lines_per_language': {l: len(v) for l, v in lines.items()}, 'distribution_is_03avnsn': dist_equal,
            'ok': not any(rows.values()) and not any(lines.values()) and dist_equal}


if __name__ == '__main__':
    cmd = (sys.argv[1:2] or ['check'])[0]
    out = V.build() if cmd == 'build' else V.check()
    twin = V.T.PRIVATE / 'wj-habitat-time-08-rare'
    m9 = json.loads((V.T.PRIVATE / NAME / 'manifest.json').read_text(encoding='utf-8'))['files']
    m8 = json.loads((twin / 'manifest.json').read_text(encoding='utf-8'))['files']
    print(json.dumps({'build_or_check': out, 'equals_time-08-rare': m8 == m9, 'paradox': paradox_check()}))
