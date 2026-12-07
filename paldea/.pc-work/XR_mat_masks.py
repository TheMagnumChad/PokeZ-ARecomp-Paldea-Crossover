"""XR12: audit the W12 generic-template mask fault (read-only).
Port: every IkCharacter body material (eyes out) in the served pin and in the sealed 03-c candidate:
  rim_white   RimLightMaskMap = <folder>_white_msk (rim light over the whole silhouette)
  layer_black LayerMaskMap   = <folder>_black_msk (no material layer -> no tinted shadow / layer colour)
grouped by the SV source material's shader. Stock: the same two slots on Z-A's own Pokemon (za-root), classed as
generic (white/black msk), painted per species (<folder>_*rim_msk / *_lym), or other.
Run with W12_env.PYTHON. Output D:/Games/Paldea/temp/xr/xr12/mask-audit.json + summary on stdout."""
import json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
zm, pm = W12_env.toolkit()

PIN = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data')
C03 = Path('D:/Games/Paldea/shared-build/store/cand/w12-sv-pokemon-03-c@fca38c620b/romfs/ik_pokemon/data')
SV = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/sv-root/pokemon/data')
ZA = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/za-root/ik_pokemon/data')
OUT = Path('D:/Games/Paldea/temp/xr/xr12/mask-audit.json')
EYE = re.compile(r'eye', re.I)


def mats(p):
    return json.loads(zm.to_json(str(p), pm.TRMTR))['Materials']


def tex(m, slot):
    return next((t['File'].split('/')[-1] for t in m.get('Textures', []) if t['Name'] == slot), None)


def kind(f, which):
    if f is None:
        return 'none'
    if f.endswith('_white_msk.bntx') or f.endswith('_black_msk.bntx') or f.endswith('_tpl_white_msk.bntx'):
        return f.rsplit('_', 2)[-2] + '_msk'
    return 'painted' if (which == 'rim' and 'rim' in f) or (which == 'layer' and f.endswith('_lym.bntx')) else 'other:' + f


def port(root, tag):
    rows = []
    for fd in sorted(root.glob('pm*/pm*_??_??')):
        p = fd / f'{fd.name}.trmtr'
        svp = SV / fd.name[:6] / fd.name / p.name
        if not p.is_file():
            continue
        sv = {m['Name']: m for m in mats(svp)} if svp.is_file() else {}
        for m in mats(p):
            if EYE.search(m['Name']) or m['Shader'][0]['Name'] != 'IkCharacter':
                continue
            rim, lay = tex(m, 'RimLightMaskMap'), tex(m, 'LayerMaskMap')
            s = sv.get(m['Name'])
            rows.append(dict(src=tag, folder=fd.name, mat=m['Name'], sv_shader=s['Shader'][0]['Name'] if s else '?',
                             rim=rim, layer=lay, rim_white=kind(rim, 'rim') == 'white_msk',
                             layer_black=kind(lay, 'layer') == 'black_msk'))
    return rows


def stock():
    rows = []
    for fd in sorted(ZA.glob('pm*/pm*_??_??')):
        p = fd / f'{fd.name}.trmtr'
        if not p.is_file():
            continue
        for m in mats(p):
            if EYE.search(m['Name']) or m['Shader'][0]['Name'] != 'IkCharacter':
                continue
            rows.append(dict(folder=fd.name, mat=m['Name'], rim=tex(m, 'RimLightMaskMap'), layer=tex(m, 'LayerMaskMap'),
                             rim_k=kind(tex(m, 'RimLightMaskMap'), 'rim'), layer_k=kind(tex(m, 'LayerMaskMap'), 'layer')))
    return rows


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    res = {'pin': port(PIN, 'pin'), 'c03': port(C03, 'c03'), 'stock': stock()}
    OUT.write_text(json.dumps(res, indent=0))
    for tag in ('pin', 'c03'):
        rs = res[tag]
        sp = defaultdict(set)
        for r in rs:
            f = ('rim_white' if r['rim_white'] else '') + ('+' if r['rim_white'] and r['layer_black'] else '') + ('layer_black' if r['layer_black'] else '')
            sp[(r['sv_shader'], f or 'ok')].add(r['folder'])
        print(tag, len({r['folder'] for r in rs}), 'species', len(rs), 'body materials')
        for k, v in sorted(sp.items(), key=lambda kv: -len(kv[1])):
            print('  ', k, len(v), 'species')
    st = res['stock']
    print('stock', len({r['folder'] for r in st}), 'species', len(st), 'body materials')
    print('   rim', Counter(r['rim_k'] if not r['rim_k'].startswith('other') else 'other' for r in st).most_common())
    print('   layer', Counter(r['layer_k'] if not r['layer_k'].startswith('other') else 'other' for r in st).most_common())


if __name__ == '__main__':
    main()
