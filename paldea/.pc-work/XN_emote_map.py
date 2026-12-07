"""XN round 31: per-placement emote idle map for the SV motions with no Z-A NPC action (Laugh, Cheer, LS23_sleep01,
LS14_listen01). Static, read-only: decides the SV loop clip for the placement's stand-idle slot (00001_defaultwait01_loop)
and where it comes from. Nothing is built here (an emote pack variant = W24_convert3.build_race-style delta: new template,
trsot/ccdatam/ccdata, a same-length copy of the base .tracn naming one new idle clip).
    XN_emote_map.py   -> D:/Games/Paldea/temp/xn/emote-variants.tsv
"""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
DT = Path('D:/Games/Paldea/pc-agent-20261114/private/chatgpt/DT')
FULL = Path('D:/Games/Paldea/pc-agent-20261114/private/w24/chars3g-full-02')
EMOTE = {'Laugh': ('laugh01_loop', '00579_laugh01'), 'Cheer': ('cheer01_loop', '00607_gesture01_loop'),
         'LS23_sleep01': ('sleep01_loop', None), 'LS14_listen01': ('listen01_loop', None)}
RELS = [p.name for p in sorted(DT.iterdir()) if (p / 'placements.json').is_file() and p.name.endswith('-a01')
        and 'combined' not in p.name and p.name != 'dt-mesagoza-city-a01'] + ['dt-mesagoza-city-a02']


def main():
    import W24_convert2 as C2
    v3 = {}
    for line in Path('D:/Games/Paldea/temp/xn/dt-variants.tsv').read_text(encoding='utf-8').splitlines()[1:]:
        f = line.split('\t')
        v3[(f[0], f[2])] = (f[5], f[6])
    sets, out, c = {}, ['release\tplacement\tname\tSV motion\tv3 key (template)\tSV body set\tSV loop clip\tsource\tverdict'], \
        collections.Counter()
    for rel in RELS:
        for r in json.loads((DT / rel / 'placements.json').read_text(encoding='utf-8')):
            m = str((r.get('motion') or {}).get('motion'))
            if m not in EMOTE:
                continue
            clip, slot = EMOTE[m]
            key, tid = v3.get((rel, r['id']), (r['key'], '?'))
            base = key.split('-race')[0]
            man = json.loads((FULL / base / 'pack-manifest.json').read_text(encoding='utf-8'))
            body = man['motion']['sv_body']
            sv = sets.setdefault(body, C2.controller_clips('sv', body) if body else {})
            if clip not in sv:
                src, v = f'not in {Path(body).stem} (only SV kid set cc0001 has sleep01/listen01)', 'missing SV clip'
            elif slot and next((a for a in C2.sv_action(slot) if a in sv), None) == clip:
                src, v = f'copy the pack\'s own {slot} (already SV {clip} on this rig)', 'free (file copy)'
            else:
                src, v = f'bake SV {clip} onto the rig (pack slot {slot} holds {clip.replace("_loop", "_start")})', \
                    'one clip bake'
            out.append(f"{rel}\t{r['id']}\t{r['name']}\t{m}\t{key} ({tid})\t{Path(body).stem}\t{clip}\t{src}\t{v}")
            c[(m, v)] += 1
    p = Path('D:/Games/Paldea/temp/xn/emote-variants.tsv')
    p.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(p.as_posix(), len(out) - 1, 'placements;', len({l.split('\t')[4] + l.split('\t')[3] for l in out[1:]}),
          'variant packs (key x emote)')
    for k in sorted(c):
        print(' ', k, c[k])


if __name__ == '__main__':
    main()
