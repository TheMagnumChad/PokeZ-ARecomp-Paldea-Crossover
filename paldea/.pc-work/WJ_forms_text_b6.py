"""WJ r27: wj-forms-text-B-06 = B-05 + (texts in WJ_forms_text_r27_i18n.json):
  * Decorator Smeargle (235 form 1, ZKN_COMMENT_A_235_001): owner text "This Smeargle keeps painting pictures of Ditto..."
    (verbatim; Z-A typography needs no change) + 10 translations;
  * the custom Paradox species 881 Rushing Currents / 882 Gnawing Vines / 883 Restless Sparks (ZKN_COMMENT_A_<slot>_000):
    WJ entries in SV's Past Paradox pattern, the player's edition's voice (Scarlet = A text, Violet = B text, as the
    W17 dex text takes SV's _A/_B bank by edition);
  * their category (zkn_type ZKN_TYPE_881..883) = SV's own Paradox category for Great Tusk in that language, read from
    the player's SV copy (English "Paradox Pokémon"; before: "Paradox Pokemon" without the accent, in every language).
Before (w12-03c-dex-01, every language the same English line, no line breaks): 235_001 "A Smeargle with a rare flair for
decoration. ...", 881/882/883_000 W18-CUSTOM-POKEMON.json's dex lines.
Same placement and wrapping as WJ_forms_text_b2 (imported; B-02..B-05 unchanged and still check).
Usage: WJ_forms_text_b6.py build | check
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_forms_text_b5  # noqa: E402,F401  (B-05 state: Mosslax json, ten B texts)
import WJ_forms_text_b4 as M  # noqa: E402
import WJ_forms_text_b2 as B  # noqa: E402
import WJ_forms_text as F  # noqa: E402
import W17_dex as w  # noqa: E402
import W17_edition  # noqa: E402
from W17_msg import Msg, write_dat, write_tbl  # noqa: E402

B.NAME = 'wj-forms-text-B-06'
R = json.loads((Path(__file__).resolve().parent / 'WJ_forms_text_r27_i18n.json').read_text(encoding='utf-8'))
PARADOX = (881, 882, 883)
SMEARGLE = 235
F.FORMS = {**F.FORMS, 'Decorator Smeargle': SMEARGLE}
SRC = {'LATAM': 'Spanish', 'JPN': 'JPN_KANJI'}
_texts, _layer = B.texts, B.layer


def src(lang):
    return SRC.get(lang, lang)


def texts():
    t = _texts()
    for lang in t:
        t[lang][SMEARGLE] = R[src(lang)]['smeargle_235_1']
    return t


def letter():
    return W17_edition.letter(W17_edition.from_env())          # 'A' Scarlet, 'B' Violet


def sv_category():
    """SV's own Paradox category per Z-A language (zkn_type of Great Tusk, dev 978)."""
    from sv_source import read_layered
    langs = sorted({src(l) for l in w.ZA_LANGS})
    raw = read_layered([f'message/dat/{l}/common/zkn_type.{x}' for l in langs for x in ('dat', 'tbl')], None,
                       seconds=120, limit=64 << 20)
    out = {}
    for l in langs:
        m = Msg(raw[f'message/dat/{l}/common/zkn_type.dat'][1], raw[f'message/dat/{l}/common/zkn_type.tbl'][1])
        out[l] = m.get('ZKN_TYPE_978')
    return out


def layer():
    files, report = _layer()
    cat, ed = sv_category(), letter()
    for lang in w.ZA_LANGS:
        rel = f'romfs/ik_message/dat/{lang}/{F.BANK}'
        m = Msg(files[rel + '.dat'], files[rel + '.tbl'])
        labels, lines = list(m.labels), list(m.lines)
        index, holes = {l: i for i, l in enumerate(labels)}, w.stripped_identity(m)
        for slot in PARADOX:
            parts = B.wrap(lang, R[src(lang)][f'paradox_{slot}_{ed}'])
            assert len(parts) <= min(B.LINES[lang], 3 if lang in ('English', 'Korean', 'JPN', 'JPN_KANJI', 'Simp_Chinese',
                                                               'Trad_Chinese') else 4), (lang, slot, parts)
            report[lang][slot] = len(parts)
            w.place(lines, labels, index, holes, f'ZKN_COMMENT_A_{slot:03}_000', (F.units('\n'.join(parts)), 0))
        files[rel + '.dat'], files[rel + '.tbl'] = write_dat(lines), write_tbl(labels + [m.max_label])
        t = F.SRC / lang / 'common' / 'zkn_type'
        tm = Msg(t.with_suffix('.dat').read_bytes(), t.with_suffix('.tbl').read_bytes())
        tl = list(tm.lines)
        for slot in PARADOX:
            tl[tm.index[f'ZKN_TYPE_{slot}']] = cat[src(lang)]
        trel = f'romfs/ik_message/dat/{lang}/common/zkn_type'
        files[trel + '.dat'], files[trel + '.tbl'] = write_dat(tl), write_tbl(list(tm.labels) + [tm.max_label])
        back = Msg(files[trel + '.dat'], files[trel + '.tbl'])
        assert back.labels == tm.labels and back.lines == tl, lang
    return files, report


B.texts, B.layer = texts, layer

if __name__ == '__main__':
    tx = texts()
    assert all(len(B.wrap(l, tx[l][SMEARGLE])) <= 3 for l in tx)
    print(json.dumps(B.build() if (sys.argv[1:2] or ['check'])[0] == 'build' else B.check())[:600])
