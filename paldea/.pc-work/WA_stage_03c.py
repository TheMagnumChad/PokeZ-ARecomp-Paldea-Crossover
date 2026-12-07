"""WA icons for the 36 forms of w12-sv-pokemon-03-c (2026-12-04), same pipeline and approved look as icons-wa-0N.

Roster = the 72 icon paths of the SV-sprite stopgap layer private/w12-03c-icons-01 (never promoted; replaced here).
  python -B WA_stage_03c.py render [--only STEM ...]   PNGs + metrics -> temp/wa/batch03c
  python -B WA_stage_03c.py refit                      fill outliers -> WA_overrides_auto.json, re-render them
  python -B WA_stage_03c.py sheet                      labelled contact sheet -> temp/wa/sheet-03c.png
  python -B WA_stage_03c.py stage                      private/icons-wa-03c-01 (new dir only, unmounted)
  python -B WA_stage_03c.py --check
"""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_stage_icons as S
from AR_apply_icons import MANIFEST, PATH_PATTERN, PRIVATE

STOPGAP = PRIVATE / 'w12-03c-icons-01'
MOD = PRIVATE / 'w12' / 'mods' / 'w12-sv-pokemon-03-c' / 'romfs' / 'ik_pokemon' / 'data'
SOURCES = Path('D:/Games/Paldea/temp/xk/w12-missing-forms-sources.tsv')
STAGE = PRIVATE / 'icons-wa-03c-03'   # r3: + Pa'u Oricorio sibling fix; -01/-02 kept
SHEET = Path('D:/Games/Paldea/temp/wa/sheet-03c.png')
S.WORK = Path('D:/Games/Paldea/temp/wa/batch03c')   # module global used by S.render/S._render/S._refit
S.REVIEW = Path('D:/Games/Paldea/temp/wa/review03c')


def roster():
    names = {}
    for r in csv.DictReader(SOURCES.open(encoding='utf-8'), delimiter='\t'):
        for stem in r['w12_sv_folder'].split(';'):
            names[stem] = (int(r['dev']), int(r['form']), r['name'])
    rels = sorted(json.loads((STOPGAP / 'w12-03c-icons-01.json').read_text())['files'])
    out = {}
    for rel in rels:
        assert PATH_PATTERN.fullmatch('romfs/' + rel), rel
        stem = rel.split('/')[-3]
        model = MOD / stem[:6] / stem / f'{stem}.trmdl'
        assert model.is_file(), model
        sp, form, name = names[stem]
        out.setdefault(stem, {'group': '03c', 'name': name, 'species': sp, 'form': form, 'stem': stem,
                              'model': model.as_posix(), 'outputs': []})['outputs'].append('romfs/' + rel)
    jobs = list(out.values())
    assert len(jobs) == 36 and all(len(j['outputs']) == 2 for j in jobs), len(jobs)   # 36 icon pairs (stopgap's paths)
    return jobs


S.roster = roster   # S.render / S.refit iterate this roster


def sheet():
    jobs = roster()
    meta = json.loads((S.WORK / 'render.json').read_text())
    import WA_icon
    cols = 8
    W = Image.new('RGB', (cols * 168, ((len(jobs) + cols - 1) // cols) * 196), (52, 60, 78))
    d = ImageDraw.Draw(W)
    for n, j in enumerate(jobs):
        x, y = (n % cols) * 168 + 4, (n // cols) * 196 + 4
        t = Image.new('RGBA', (160, 160), (88, 160, 190, 255))
        t.alpha_composite(Image.open(S.WORK / 'png' / f"{j['stem']}_0.png").convert('RGBA'))
        W.paste(t.convert('RGB'), (x, y))
        r = meta[j['stem']]['0']
        ok = WA_icon.facing_ok(r)
        d.text((x, y + 162), f"{j['species']}-{j['form']} {j['name']}", fill=(255, 255, 255))
        d.text((x, y + 176), f"{j['stem']} x{r.get('face_x')} {'ok' if ok else 'CHECK'}", fill=(150, 255, 150) if ok else (255, 120, 120))
    W.save(SHEET)


def stage():
    if STAGE.exists():
        raise FileExistsError(STAGE)
    import WA_icon
    from AR_stage_icons import TOOLS_TMP
    meta = json.loads((S.WORK / 'render.json').read_text())
    jobs = roster()
    bad = [j['stem'] for j in jobs if not WA_icon.facing_ok(meta[j['stem']]['0']) and j['stem'] not in EXEMPT]
    if bad:
        raise ValueError(f'facing check failed: {bad}')
    templates = [(f'pm0025_00_00_00_{v}', (S.PRIVATE_W12 / f'za-root/ik_pokemon/data/pm0025/pm0025_00_00/icon/pm0025_00_00_00_{v}.bntx').read_bytes()) for v in (0, 1)]
    files = []
    with TemporaryDirectory(dir=STAGE.parent, prefix='WA03c_') as scratch, TemporaryDirectory(dir=TOOLS_TMP, prefix='WA03c_enc_') as tmp:
        out = Path(scratch) / STAGE.name
        for j in jobs:
            for v, rel in enumerate(j['outputs']):
                target = out / rel
                body, ae, ce = S._bntx(S.WORK / 'png' / f"{j['stem']}_{v}.png", target.stem, Path(tmp), templates[v])
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(body)
                files.append({'relative_file': rel, 'size': len(body), 'sha256': sha256(body).hexdigest(), 'za_species': j['species'],
                              'form': j['form'], 'variant': ('normal', 'shiny')[v], 'model': j['model'],
                              'shiny_is_normal': v == 1 and 'shiny_fallback' in meta[j['stem']].get('1', {})})
        manifest = {'layer': STAGE.name, 'replaces': STOPGAP.name, 'mounted': False, 'notes': {'pm0972_12_00': "lead's change, not user-requested: cup + swirl framing; sheet-03c version in icons-wa-03c-01 as the alternative", 'pm0628_00_41': 'user r2: head centred', 'pm0586_14_00': 'user r2: head lined up with 586-1/2'}, 'files': sorted(files, key=lambda r: r['relative_file']),
                    'renderer': 'WA_icon.py sha256 ' + sha256(Path(__file__).with_name('WA_icon.py').read_bytes()).hexdigest(),
                    'texture': {'size': [160, 160], 'format': 'BC7_UNORM', 'mips': 1}}
        (out / MANIFEST).write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
        out.rename(STAGE)
    print(json.dumps({'files': len(files), 'manifest_sha256': sha256((STAGE / MANIFEST).read_bytes()).hexdigest()}))


EXEMPT = {'pm0972_12_00': 'Sinistea-1: teacup body, the face is the cup pattern; checked by eye (head joint is the hand)'}

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'render':
        S.render(tuple(a for a in sys.argv[2:] if a != '--only'))
    elif cmd == 'refit':
        S.refit()
    elif cmd == 'sheet':
        sheet()
    elif cmd == 'stage':
        stage()
    elif cmd == '--check':
        print(json.dumps(S.check(STAGE)))
    else:
        sys.exit(__doc__)
