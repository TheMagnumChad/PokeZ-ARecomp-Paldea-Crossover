"""WJ r24: wj-habitat-time-05 = wj-habitat-time-04 + the National-only habitat lines (Perrserker 863, Sneasler 903).

Unmounted, new label; the retained 02/03/04 chain is unchanged. Layer stack today: 02 (distribution table + bank) <
03 (bank) < 04 (bank). time-05 is self-contained for both files it carries:
  * pokedex.{dat,tbl} x 11 languages = time-04's bank, with every line label that the 03avn stage has and CT's 03 stage
    lacks (Perrserker 863, Sneasler 903) set to the 03avn text = SV-Compass's own habitat data. time-03 had given these
    two a donor line copied from other species ("Near Casseroya Lake, Montenevera"); SV's own text replaces it, in place
    (or appended if missing). The edition-text fix (WJ_edition_text.fix_bank, the player's edition) is re-applied;
  * pokedex_sp_distribution_data.bin = the 03avn stage's table (the 02 table + the 2 National-only rows).
Inputs: private/wj-habitat-time-04, chatgpt/CT/w17-sv-pokedex-03-violet-compass-projection-03avn-seal-01 (WJ_ct_allver.py).
Usage: WJ_habitat_time05.py build | check
"""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W17_msg import Msg, write_dat, write_tbl  # noqa: E402
import WJ_edition_text as E                    # noqa: E402
import WJ_habitat_layer as H                   # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
SRC = PRIVATE / 'wj-habitat-time-04'
AVN = PRIVATE / 'chatgpt/CT/w17-sv-pokedex-03-violet-compass-projection-03avn-seal-01'
CT03 = PRIVATE / 'chatgpt/CT/w17-sv-pokedex-03-violet-compass-projection-03-seal-01'
OUT = PRIVATE / 'wj-habitat-time-05'
LANGS = sorted(p.name for p in (SRC / 'romfs/ik_message/dat').iterdir())


def bank(root, lang):
    rel = H.BANK.format(lang=lang)
    return Msg((root / f'{rel}.dat').read_bytes(), (root / f'{rel}.tbl').read_bytes())


def build_files():
    files, added, edited = {}, {}, {}
    for lang in LANGS:
        base, avn, ct03 = bank(SRC / 'romfs', lang), bank(AVN / 'romfs', lang), bank(CT03 / 'romfs', lang)
        new = [lab for lab in avn.labels if H.LABEL.fullmatch(lab) and lab not in ct03.index]
        labels, lines = list(base.labels), list(base.lines)
        replaced = {}
        for lab in new:
            if lab in base.index:
                replaced[lab] = base.text(lab)
                lines[base.index[lab]] = avn.get(lab)
            else:
                labels.append(lab)
                lines.append(avn.get(lab))
        m = Msg(write_dat(lines), write_tbl(labels + [base.max_label]))
        lines, changed = E.fix_bank(m, lang)
        files[H.BANK.format(lang=lang) + '.dat'] = write_dat(lines)
        files[H.BANK.format(lang=lang) + '.tbl'] = write_tbl(labels + [base.max_label])
        back = Msg(files[H.BANK.format(lang=lang) + '.dat'], files[H.BANK.format(lang=lang) + '.tbl'])
        assert back.labels == labels and back.lines == lines, lang
        added[lang] = {lab: {'now': back.text(lab), 'was': replaced.get(lab)} for lab in new}
        edited[lang] = len(changed)
    files[H.DIST] = (AVN / 'romfs' / H.DIST).read_bytes()
    return files, {'added': added, 'edition_fixes_reapplied': edited}


def build():
    assert not OUT.exists(), 'new label only'
    files, report = build_files()
    for rel, body in files.items():
        dest = OUT / 'romfs' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)
    manifest = {'layer': OUT.name, 'on_top_of': SRC.name, 'mounted': False, 'distribution_from': AVN.name,
                'files': {f'romfs/{r}': sha256(b).hexdigest() for r, b in sorted(files.items())}}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    return report


def check():
    files, _ = build_files()
    m = json.loads((OUT / 'manifest.json').read_text(encoding='utf-8'))
    ok = m['files'] == {f'romfs/{r}': sha256(b).hexdigest() for r, b in sorted(files.items())} and all(
        sha256((OUT / p).read_bytes()).hexdigest() == h for p, h in m['files'].items())
    return {'ok': ok, 'files': len(m['files'])}


if __name__ == '__main__':
    out = build() if (sys.argv[1:2] or ['check'])[0] == 'build' else check()
    print(json.dumps(out, ensure_ascii=False)[:1500])
