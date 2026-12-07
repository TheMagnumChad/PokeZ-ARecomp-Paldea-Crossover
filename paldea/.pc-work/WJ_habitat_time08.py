"""WJ r28: the four habitat layers for the owner's two open choices (all on wj-habitat-time-06; time-07 is kept):
  wj-habitat-time-08-paradox-rare   paradoxes WITH the crater line (SV's 20 + customs 881-883) + rarity line
  wj-habitat-time-08-paradox        paradoxes WITH the crater line, no rarity line
  wj-habitat-time-08-rare           NO paradox habitat (SV parity) + rarity line
  wj-habitat-time-08-plain          NO paradox habitat, no rarity line
Every variant: Mosslax on the Timeless Woods polygon cells, Decorator Smeargle on Smeargle's cells (WJ_ct_custom2.py
stages 03avnsp / 03avnsn; same code as WJ_habitat_time05.build_files, constants swapped).
Rarity line: SV's own bunpu comment "Very rarely seen." (label below, read per language from the player's SV copy,
Violet bank), added as the habitat's second line exactly as Z-A's own two-line habitat texts and the time lines do
("\\n"), on Mosslax (p1_dlc1_0143_001) and Decorator Smeargle (p1_dlc2_0235_001) only. SV gives Smeargle itself
"Rarely seen." (BUNPU_COMMENT_DLC2_B_235_000_02), so the 0.5 % replacement takes SV's rarer wording.
Usage: WJ_habitat_time08.py build | check
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_habitat_time05 as T       # noqa: E402
import WJ_habitat_layer as H        # noqa: E402
from W17_msg import Msg, write_dat, write_tbl  # noqa: E402

CT = 'chatgpt/CT/w17-sv-pokedex-03-violet-compass-projection-{}-seal-01'
VARIANTS = {'wj-habitat-time-08-paradox-rare': ('03avnsp', True), 'wj-habitat-time-08-paradox': ('03avnsp', False),
            'wj-habitat-time-08-rare': ('03avnsn', True), 'wj-habitat-time-08-plain': ('03avnsn', False)}
RARE_LABEL = 'BUNPU_COMMENT_B_040_000_01'      # English "Very rarely seen." (checked in rarity())
RARE_TARGETS = ('msg_ui_pokedex_sp_ct_p1_dlc1_0143_001', 'msg_ui_pokedex_sp_ct_p1_dlc2_0235_001')
_build_files = T.build_files


def rarity():
    from sv_source import read_layered
    import W17_dex as w
    langs = sorted(set(w.SV_LANG.values()))
    raw = read_layered([f'message/dat/{l}/common/bunpu_comment_B.{x}' for l in langs for x in ('dat', 'tbl')], None,
                       seconds=120, limit=64 << 20)
    out = {}
    for l in langs:
        m = Msg(raw[f'message/dat/{l}/common/bunpu_comment_B.dat'][1], raw[f'message/dat/{l}/common/bunpu_comment_B.tbl'][1])
        out[l] = m.get(RARE_LABEL)[0]
    en = ''.join(map(chr, out[w.SV_LANG['English']])).rstrip('\0')
    assert en == 'Very rarely seen.', en
    return {za: out[sv] for za, sv in w.SV_LANG.items()}


def files_for(name):
    stage, rare = VARIANTS[name]
    T.SRC, T.AVN = T.PRIVATE / 'wj-habitat-time-06', T.PRIVATE / CT.format(stage)
    T.CT03, T.OUT = T.PRIVATE / CT.format('03avns'), T.PRIVATE / name
    files, report = _build_files()
    if rare:
        r = rarity()
        for lang in T.LANGS:
            rel = H.BANK.format(lang=lang)
            m = Msg(files[rel + '.dat'], files[rel + '.tbl'])
            lines = list(m.lines)
            for lab in RARE_TARGETS:
                units, attr = lines[m.index[lab]]
                body = tuple(u for u in units if u) + (0x0A,) + tuple(u for u in r[lang] if u) + (0,)
                assert sum(1 for u in body if u) <= 2 * H.CAP, (lang, lab)
                lines[m.index[lab]] = (body, attr)
            files[rel + '.dat'], files[rel + '.tbl'] = write_dat(lines), write_tbl(list(m.labels) + [m.max_label])
            back = Msg(files[rel + '.dat'], files[rel + '.tbl'])
            assert back.lines == lines and back.labels == m.labels, lang
        report['rarity_line'] = {lang: Msg(files[H.BANK.format(lang=lang) + '.dat'], files[H.BANK.format(lang=lang) + '.tbl'])
                                 .text(RARE_TARGETS[0]) for lang in T.LANGS}
    return files, report


def build():
    out = {}
    for name in VARIANTS:
        assert not (T.PRIVATE / name).exists(), 'new labels only'
        files, report = files_for(name)
        for rel, body in files.items():
            dest = T.PRIVATE / name / 'romfs' / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
        manifest = {'layer': name, 'on_top_of': 'wj-habitat-time-06', 'mounted': False, 'distribution_from': T.AVN.name,
                    'rarity_line': VARIANTS[name][1],
                    'files': {f'romfs/{r}': sha256(b).hexdigest() for r, b in sorted(files.items())}}
        (T.PRIVATE / name / 'manifest.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
        (T.PRIVATE / name / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
        out[name] = {lang: len(v) for lang, v in report['added'].items()}['English']
    return out


def check():
    res = {}
    for name in VARIANTS:
        files, _ = files_for(name)
        m = json.loads((T.PRIVATE / name / 'manifest.json').read_text(encoding='utf-8'))
        res[name] = m['files'] == {f'romfs/{r}': sha256(b).hexdigest() for r, b in sorted(files.items())} and all(
            sha256((T.PRIVATE / name / p).read_bytes()).hexdigest() == h for p, h in m['files'].items())
    return {'ok': all(res.values()), **res}


if __name__ == '__main__':
    print(json.dumps(build() if (sys.argv[1:2] or ['check'])[0] == 'build' else check(), ensure_ascii=False))
