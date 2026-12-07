"""XT round 2 (W11): 24h glow audit for every terrain model read in a run, against the player's Violet copy.

For each model (<dir>/<base>.trmdl read in the run): which of Violet's own graph/clip files exist
(<base>.tracn/.tracr/.tracm/.tracp/.tracl/.tracs) and which the run read; whether its trmtr has an emissive
material (EmissionIntensity > 0) and whether that material has an EmissionIntensity track in Violet's clip.
Output: D:/Games/Paldea/temp/xt/glow-audit-<label>.json + a short count print.
Usage: XT_glow_audit.py LABEL      (static: reads the run log, the shared-build store and Violet)
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4_ground_blend as G
from W9_archive import Game

QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
STORE = Path('D:/Games/Paldea/shared-build/store')
EXTS = ('.tracn', '.tracr', '.tracm', '.tracp', '.tracl', '.tracs')


def store_file(rel):
    hits = sorted(STORE.glob('*/romfs/' + rel))
    return hits[-1] if hits else None


def emissive(raw):
    out = {}
    for m in G.fb_read(raw, 'trmtr').get('Materials', []):
        v = [p.get('Value', 0) for p in m.get('FloatParams', []) if p.get('Name') == 'EmissionIntensity']
        if v and v[0] > 0:
            out[m['Name']] = v[0]
    return out


def tracked(raw):
    names = set()
    for tr in G.fb_read(raw, 'tracm').get('Tracks', []):
        for mt in tr.get('MaterialAnimation', {}).get('MaterialTrack', []):
            if any(iv.get('Name') == 'EmissionIntensity' for iv in mt.get('InitValues', [])):
                names.add(mt['Name'])
    return names


def audit(label):
    reads = (QA / label / 'romfs-reads.log').read_text(encoding='utf-8', errors='replace')
    read = set(re.findall(r'^(field_graphic/\S+)', reads, re.M))
    models = sorted({p[:-6] for p in read if p.endswith('.trmdl') and '/terrain_model/' in p})
    rows = []
    with Game('violet') as g:
        for base in models:
            have = {e: (g.read(base + e) is not None) for e in EXTS}
            got = {e: (base + e) in read for e in EXTS}
            mtr = store_file(base + '.trmtr')
            emis = emissive(mtr.read_bytes()) if mtr else {}
            trk = set()
            for clip_name in (base + '.tracm', base + '_24h.tracm'):   # c03 lights name their clip _24h
                clip = g.read(clip_name)
                trk |= tracked(clip) if clip else set()
            rows.append({'model': base.split('/')[-1], 'violet_graph': [e for e in EXTS if have[e]],
                         'read': [e for e in EXTS if got[e]], 'emissive': emis,
                         'emissive_tracked_in_violet': sorted(set(emis) & trk),
                         'emissive_untracked': sorted(set(emis) - trk),
                         'missing_from_mount': [e for e in EXTS if have[e] and not got[e]]})
    out = Path('D:/Games/Paldea/temp/xt') / f'glow-audit-{label}.json'
    out.write_text(json.dumps(rows, indent=1))
    miss = [r for r in rows if r['missing_from_mount']]
    unt = [r for r in rows if r['emissive_untracked']]
    print(len(rows), 'models;', sum(bool(r['emissive']) for r in rows), 'with emissive materials;',
          len(miss), 'with Violet graph files not read:', [r['model'] for r in miss][:20])
    print('emissive without a Violet EmissionIntensity track:', [(r['model'], r['emissive_untracked']) for r in unt][:15])
    return rows


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    audit(sys.argv[1])
