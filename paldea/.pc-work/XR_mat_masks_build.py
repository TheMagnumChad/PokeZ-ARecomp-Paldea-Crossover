"""XR12: xr-mat-masks-all-01 / -01r (PROPOSALS, unmounted; static; texture references only, no new shader combination).
Stock Z-A paints both masks per species (1743/1748 rim masks, 1746/1748 layer masks; XR_mat_masks.py), so there is no
shared mask to point at. Interim fix from what each port folder already holds:
  LayerMaskMap  <folder>_black_msk -> <folder>_white_msk. Stock layer masks are channel R (layer 1) over 60-100 % of a
                body (Pikachu 89 %, Chikorita 62 %, Bulbasaur 100 %); the port's 4 layers all carry the same template
                values, so white = 'layer 1 everywhere' = tinted shadows like stock. -01 and -01r.
  RimLightMaskMap <folder>_white_msk -> <folder>_black_msk (no rim). Stock rim masks average 20-65 % grey, so this
                undershoots as much as white overshoots: -01r only, decided by the Sprigatito A/B (vhn-90sm vs 90sl).
Body IkCharacter materials only (eye materials untouched), base + _rare. Base = the file served today:
  pin stack: xr-first-areas-01 > w12-sv-pokemon pin;  03-c: xr-first-areas-01-03c > w12-sv-pokemon-03-c.
Mount after xr-first-areas-01 (-03c). Table: D:/Games/Paldea/temp/xr/xr12/<name>.tsv
Usage (W12_env.PYTHON): XR_mat_masks_build.py [02]   (02 = XR13 emission + masks layer xr-mat-masks-all-02)"""
import hashlib, json, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
zm, pm = W12_env.toolkit()

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
STACKS = {'-02': [PRIV / 'xr-first-areas-01/romfs', PRIV / 'xr-w12-mats-01/romfs',
                  Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs')],
          '': [PRIV / 'xr-first-areas-01/romfs', Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs')],
          '-03c': [PRIV / 'xr-first-areas-01-03c/romfs',
                   Path('D:/Games/Paldea/shared-build/store/cand/w12-sv-pokemon-03-c@fca38c620b/romfs')]}
EYE = re.compile(r'eye', re.I)
T = Path('D:/Games/Paldea/temp/xr/xr12')


def build(name, stack, rim):
    out = PRIV / name
    assert not out.exists(), out
    files, rows, skipped = {}, [], []
    rels = sorted({p.relative_to(s).as_posix() for s in stack if (s / 'ik_pokemon/data').is_dir()
                   for p in (s / 'ik_pokemon/data').glob('pm*/pm*_??_??/*.trmtr')})
    for rel in rels:
        src = next(s for s in stack if (s / rel).is_file())
        folder = rel.split('/')[3]
        have = {p.name for p in (src / rel).parent.glob('*_msk.bntx')} | \
               {p.name for s in stack for p in (s / rel).parent.glob('*_msk.bntx')}
        d = json.loads(zm.to_json(str(src / rel), pm.TRMTR))
        n = {'layer': 0, 'rim': 0}
        for m in d['Materials']:
            if EYE.search(m['Name']) or m['Shader'][0]['Name'] != 'IkCharacter':
                continue
            fp = {q['Name']: q.get('Value', 0.0) for q in m.get('FloatParams', [])}
            vp = {q['Name']: tuple(round(q['Value'].get(c, 0.0), 3) for c in 'XYZ') for q in m.get('Vec4fParams', [])}
            neutral = (all(vp.get(f'BaseColorLayer{i}', (1, 1, 1)) == (1, 1, 1) for i in range(1, 5))
                       and all(fp.get(f'EmissionIntensityLayer{i}', 0) <= 0 for i in range(1, 5))
                       and all(fp.get(f'MetallicLayer{i}', 0) <= 0 for i in range(1, 5)))
            if not neutral:          # layer values that would paint / light the WHOLE body under a white mask
                skipped.append(f"{rel.split('/')[-1]}:{m['Name']}")
            for t in m['Textures']:
                f = t['File']
                if t['Name'] == 'LayerMaskMap' and neutral and f == f'{folder}_black_msk.bntx' and f'{folder}_white_msk.bntx' in have:
                    t['File'] = f'{folder}_white_msk.bntx'
                    n['layer'] += 1
                if rim and t['Name'] == 'RimLightMaskMap' and f == f'{folder}_white_msk.bntx' and f'{folder}_black_msk.bntx' in have:
                    t['File'] = f'{folder}_black_msk.bntx'
                    n['rim'] += 1
        if not any(n.values()):
            continue
        dst = out / 'romfs' / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        zm.from_json(json.dumps(d), pm.TRMTR, str(dst))
        assert json.loads(zm.to_json(str(dst), pm.TRMTR)) == d, rel
        b = dst.read_bytes()
        files[rel] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
        rows.append(f"{folder}\t{rel.split('/')[-1]}\t{n['layer']}\t{n['rim']}\t{src.parent.name}")
    mj = json.dumps({'source': 'XR_mat_masks_build.py', 'proposal': True, 'rim_off': rim,
                     'mount_after': ['xr-first-areas-01' + ('-03c' if '03c' in name else '')], 'files': files}, indent=0)
    (out / f'{name}.json').write_text(mj)
    (T / f'{name}.tsv').write_text('folder\tfile\tlayer_masks_whitened\trim_masks_blackened\tbase\n' + '\n'.join(rows) + '\n')
    print(name, 'not whitened (non-neutral layer values):', len(skipped), skipped[:5])
    print(name, len(files), 'files,', len({r.split('\t')[0] for r in rows}), 'species; sha256', hashlib.sha256(mj.encode()).hexdigest())


if __name__ == '__main__':
    if sys.argv[1:] == ['02']:   # XR13: emission (xr-w12-mats-01) for all species + white layer masks where neutral
        build('xr-mat-masks-all-02', STACKS['-02'], False)
    else:
        for sfx, stack in STACKS.items():
            if sfx != '-02':
                build(f'xr-mat-masks-all-01{sfx}', stack, False)
                build(f'xr-mat-masks-all-01r{sfx}', stack, True)
