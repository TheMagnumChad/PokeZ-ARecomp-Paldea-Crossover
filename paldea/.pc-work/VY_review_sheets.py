"""VY: review sheets for the user's terrain faults. One PNG per fault under D:/Games/Paldea/temp/vy/review/; each row is
ONE frame across the given runs (baseline first), cropped so the fault region is large, each panel labelled with the
run label and its layers in plain words (overlay folder names from the spec's VH_EXTRA, shown as +added / -removed
against the baseline, plus the start of the spec purpose). Missing frames show 'no frame'.
Usage: VY_review_sheets.py vhn-82t vhn-84b vhn-90h5 vhn-90p2 [--only fault,fault]
Crops are full-resolution boxes (2880x1620) read off the 82t/90p2 teaser frames; rows marked (inference) are chosen
from plan positions, not from a frame seen showing the fault.
"""
import json, os, re, sys
from PIL import Image, ImageDraw, ImageFont

Q = 'D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa'
SPEC = 'D:/Games/Paldea/temp/vh/{}-spec.json'
OUT = 'D:/Games/Paldea/temp/vy/review'
PW = 1100                         # panel width on the sheet
# fault -> [(frame, crop box (x0,y0,x1,y1) at 2880x1620, note)]
FAULTS = {
    'cliffs-stretched': [(15700, (0, 0, 2880, 600), 'cliff wall behind Nemona'),
                         (16900, (0, 0, 2880, 510), 'cliffs behind the court, return walk'),
                         (12400, (0, 0, 2880, 780), 'cliff wall behind the court (pale streaks)')],
    'blend-sawtooth': [(15700, (0, 570, 2880, 1020), 'grass/sand edge behind Nemona'),
                       (8900, (0, 420, 2880, 900), 'grass/sand edge beside the court')],
    'far-sea-landmass': [(8900, (0, 180, 2880, 750), 'sea horizon + floating rock'),
                         (9500, (0, 150, 2880, 810), 'seaward horizon (85x plans; inference)'),
                         (10200, (0, 150, 2880, 810), 'seaward horizon (85x plans; inference)')],
    'lighthouse-headland': [(12400, (0, 0, 2880, 900), 'inland view: lighthouse 2590,79,-920 on the 05_01 headland (85t2 spec; inference)'),
                            (16900, (0, 0, 2880, 900), 'inland view, return walk (inference)'),
                            (9500, (0, 0, 2880, 900), 'seaward horizon (85x plans; inference)')],
    'lit-building-night': [(8900, (0, 0, 2880, 1620), 'Cabo Poco houses (85x4n night; inference)'),
                           (9300, (0, 0, 2880, 1620), 'Cabo Poco houses (85x4n night; inference)'),
                           (12400, (600, 0, 1800, 450), 'cliff-top house window (day baseline)')],
    'fountain': [(9700, (0, 0, 2880, 1620), 'town square view (85x plans; inference)'),
                 (12400, (0, 0, 2880, 1620), 'court surroundings (no fountain expected; inference)')],
}


def font(n):
    for f in ('C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/arial.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, n)
    return ImageFont.load_default()


def layers(label):
    try:
        s = json.load(open(SPEC.format(label), encoding='utf-8'))
    except Exception:
        return set(), '(no spec)'
    extra = s.get('env', {}).get('VH_EXTRA', '')
    names = {re.sub(r'-overlay$', '', p.split('|')[0].replace('\\', '/').rstrip('/').split('/')[-2]) for p in extra.split(';') if p}
    return names, (s.get('purpose') or '')[:110]


def panel(label, frame, box, base_set, own):
    p = f'{Q}/{label}/data/build/frames/frame_{frame:05d}.png'
    w, h = box[2] - box[0], box[3] - box[1]
    ph = int(PW * h / w)
    if os.path.exists(p):
        im = Image.open(p).convert('RGB').crop(box).resize((PW, ph), Image.LANCZOS)
    else:
        im = Image.new('RGB', (PW, ph), (40, 40, 40))
        ImageDraw.Draw(im).text((PW // 2 - 60, ph // 2), 'no frame', font=font(32), fill=(200, 200, 200))
    names, purpose = own
    add = sorted(names - base_set); rem = sorted(base_set - names)
    words = 'baseline' if names == base_set else ' '.join(['+' + a for a in add] + ['-' + r for r in rem])
    cap = Image.new('RGB', (PW, 118), (15, 15, 20)); d = ImageDraw.Draw(cap)
    d.text((8, 2), f'{label}  f{frame}', font=font(30), fill=(255, 230, 90))
    d.text((8, 38), words[:125], font=font(17), fill=(220, 220, 220))
    d.text((8, 60), words[125:250], font=font(17), fill=(220, 220, 220))
    d.text((8, 90), purpose, font=font(16), fill=(150, 150, 150))
    out = Image.new('RGB', (PW, ph + 118)); out.paste(cap, (0, 0)); out.paste(im, (0, 118))
    return out


def main(labels, only=None):
    os.makedirs(OUT, exist_ok=True)
    own = {l: layers(l) for l in labels}; base = own[labels[0]][0]; made = []
    for fault, rows in FAULTS.items():
        if only and fault not in only:
            continue
        strips = []
        for frame, box, note in rows:
            if not any(os.path.exists(f'{Q}/{l}/data/build/frames/frame_{frame:05d}.png') for l in labels):
                continue
            ps = [panel(l, frame, box, base, own[l]) for l in labels]
            head = Image.new('RGB', (PW * len(ps), 44), (60, 20, 20))
            ImageDraw.Draw(head).text((8, 4), f'{fault}: f{frame} - {note}', font=font(30), fill=(255, 255, 255))
            row = Image.new('RGB', (PW * len(ps), 44 + ps[0].height)); row.paste(head, (0, 0))
            for i, p in enumerate(ps):
                row.paste(p, (i * PW, 44))
            strips.append(row)
        if not strips:
            made.append(f'{fault}: no frame in any run'); continue
        sheet = Image.new('RGB', (strips[0].width, sum(s.height for s in strips) + 8 * len(strips)), (0, 0, 0)); y = 0
        for s in strips:
            sheet.paste(s, (0, y)); y += s.height + 8
        path = f'{OUT}/{fault}.png'; sheet.save(path, optimize=True); made.append(f'{path} ({len(strips)} rows)')
    return made


if __name__ == '__main__':
    a = sys.argv[1:]; only = None
    if '--only' in a:
        i = a.index('--only'); only = set(a[i + 1].split(',')); a = a[:i] + a[i + 2:]
    print('\n'.join(main(a, only)))
