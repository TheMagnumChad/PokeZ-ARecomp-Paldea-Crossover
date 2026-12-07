"""QM: one conversion for every SV dialogue row written into Z-A banks (static; nothing here runs the game).

Two defects fixed for every SV character (PY found them for Mom, see JN_house_hang.md / PY_mom_talk.py):
  1. Speaker label. SV rows end with tag 0114(n) where n is a row of SV's common/namelist; Z-A reads the same tag as a row of
     ITS common/namelist, so Nemona (SV 4) showed Z-A row 4, Clavell (10) Z-A row 10, Mom (43) "Police Officer". We append
     every SV namelist row (own text, own language; LATAM = SV Spanish) to each Z-A language's namelist and point the tag
     at the appended row: ordinal = len(Z-A labels) + SV ordinal. Z-A rows stay where they are.
  2. Page / line breaks. SV scroll (BE00) and page (BE01) tags are kept and each is followed by a line feed (PY_mom_talk.za_breaks);
     joined pages get PAGE + LF; CR becomes LF.
Both Bank classes (EK5_stage.Bank: pld_ek, W25_gym_tests.Bank: pld_w25) and DT_town_npcs.message_files are given QM builds that
produce all 11 Z-A languages and the namelist members. Rows with an authored first page get no speaker tag (as before).

install_ek5(E) / install_w25(G) / install_dt(DT): replace the class/function; use .restore() on the returned object.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from PY_mom_talk import LF, za_breaks  # noqa: E402
from W17_dex import SV_LANG, ZA_LANGS  # noqa: E402
from W17_msg import Msg, write_dat, write_tbl  # noqa: E402
from W25_gym_tests import PAGE, VOICE_END, _drop_tag  # noqa: E402
from W7S_convert import convert_units  # noqa: E402

PREFIX = 'pld_nm_'
RUBY = 0xFF01                                         # present in both stock Z-A Japanese banks (PY)
_cache = {}


def lang_allowed(allowed, za_lang):
    return (set(allowed) | {RUBY}) if za_lang in ('JPN', 'JPN_KANJI') else set(allowed)


def speaker_of(units):
    """SV namelist ordinal of the row's 0114(n) tag (None: the row names nobody)."""
    i, hit = 0, None
    while i < len(units):
        if units[i] == 0x10 and i + 2 < len(units):
            n = units[i + 1]
            if units[i + 2] == VOICE_END and n == 2 and i + 3 < len(units):
                hit = units[i + 3]
            i += 2 + n
            continue
        i += 1
    return hit


def sv_namelists():
    """{SV lang: Msg} of SV's own common/namelist, from the player's copy (labels identical across languages)."""
    if 'sv' not in _cache:
        import DU_interiors as du
        langs = sorted(set(SV_LANG.values()))
        got = du.source.resolve([f'message/dat/{lang}/common/namelist{e}' for lang in langs for e in ('.dat', '.tbl')])
        out = {}
        for lang in langs:
            dat, tbl = (got[f'message/dat/{lang}/common/namelist{e}'][1] for e in ('.dat', '.tbl'))
            if dat is None or tbl is None:
                raise ValueError(f'SV namelist missing: {lang}')
            out[lang] = Msg(dat, tbl)
        ref = out[langs[0]].labels
        if any(m.labels != ref for m in out.values()):
            raise ValueError('SV namelist labels differ between languages')
        _cache['sv'] = out
    return _cache['sv']


def namelist_members(allowed, lower=None):
    """({member: bytes}, {Z-A lang: base ordinal}): Z-A namelist + every SV namelist row (label pld_nm_<sv label>)."""
    from W9_archive import Game
    sv = sv_namelists()
    files, bases = {}, {}
    with Game('za') as stock:
        for lang in ZA_LANGS:
            stem = f'ik_message/dat/{lang}/common/namelist'
            dat, tbl = ((lower(stem + e) if lower else None) or stock.read_required(stem + e) for e in ('.dat', '.tbl'))
            names = Msg(dat, tbl)
            if names.index.get('police') != 43 or any(x.startswith(PREFIX) for x in names.labels):
                raise ValueError(f'{lang}: unexpected namelist layout')
            base = len(names.labels)
            src = sv[SV_LANG[lang]]
            ok = lang_allowed(allowed, lang)
            rows = [(tuple(convert_units(src.lines[i][0], ok)[0]), 0) for i in range(len(src.labels))]
            files[stem + '.dat'] = write_dat([*names.lines, *rows])
            files[stem + '.tbl'] = write_tbl([*names.labels, *(PREFIX + x for x in src.labels), names.max_label])
            check = Msg(files[stem + '.dat'], files[stem + '.tbl'])
            if check.lines != [*names.lines, *rows] or check.index[PREFIX + src.labels[10]] != base + 10:
                raise ValueError(f'{lang}: namelist readback differs')
            bases[lang] = base
    return files, bases


def za_row(parts, base, allowed):
    """parts: authored str or raw SV unit tuple per page. Returns the Z-A row (units, terminated)."""
    units, speaker = [], None
    for k, part in enumerate(parts):
        if isinstance(part, str):
            body = [ord(c) for c in part]
        else:
            converted, _, _ = convert_units(part, allowed)
            converted = list(converted)
            if k == 0:
                speaker = speaker_of(converted)
            body = _drop_tag(converted, VOICE_END)
            while body and body[-1] in (0, 0x25B6, 0x20):
                body.pop()
            body = za_breaks(body)
        if units:
            units.extend(PAGE)
            units.append(LF)
        units.extend(body)
    if speaker is not None:
        units.extend((0x10, 2, VOICE_END, base + speaker))
    units.append(0)
    return tuple(units)


def _bank_files(rows, parts_of, bank_stem, allowed, bases, lower_check=True):
    out = {}
    for lang in ZA_LANGS:
        ok = lang_allowed(allowed, lang)
        labels, lines = [], []
        for key, labels_in in rows.items():
            labels.append(key)
            lines.append((za_row(parts_of(SV_LANG[lang], labels_in), bases[lang], ok), 0))
        dat, tbl = write_dat(lines), write_tbl(labels + [bank_stem[1]])
        check = Msg(dat, tbl)
        if check.labels != labels or [list(a) for a, _ in check.lines] != [list(a) for a, _ in lines]:
            raise ValueError(f'{bank_stem[0]} {lang}: QM bank failed its round trip')
        out[f'ik_message/dat/{lang}/script/{bank_stem[0]}.dat'] = dat
        out[f'ik_message/dat/{lang}/script/{bank_stem[0]}.tbl'] = tbl
    return out


class _Patch:
    def __init__(self, owner, name, new):
        self.owner, self.name, self.old = owner, name, getattr(owner, name)
        setattr(owner, name, new)

    def restore(self):
        setattr(self.owner, self.name, self.old)


def ek5_files(self, E, lower=None):
    """EK5_stage Bank build: pld_ek in 11 languages + namelist members."""
    names, bases = namelist_members(self.allowed, lower)

    def parts_of(sv_lang, labels):
        out = []
        for label in labels:
            if label in E.AUTHORED:
                out.append(E.AUTHORED[label])
                continue
            raw = self.sv[sv_lang].get(label)
            if raw is None:
                raise ValueError(f'SV label not found: {sv_lang}/{label}')
            out.append(tuple(raw))
        return out
    files = _bank_files(self.rows, parts_of, (E.BANK, f'msg_{E.BANK}_max'), self.allowed, bases)
    files.update(names)
    return files


def w25_files(self, G, lower=None):
    """W25_gym_tests Bank build: G.BANK in 11 languages + namelist members."""
    from W25b_tests import numbered_sv_row

    names, bases = namelist_members(self.allowed, lower)

    def parts_of(sv_lang, labels):
        out = []
        for label in labels:
            if label in G.AUTHORED:
                out.append(G.AUTHORED[label])
                continue
            if '@' in label:
                out.append(numbered_sv_row(self, sv_lang, label))
                continue
            hit = self.sv[sv_lang].get(label) or self.sv['English'].get(label)
            if hit is None:
                raise ValueError(f'SV label not found: {label}')
            out.append(tuple(hit[1][0]))
        return out
    files = _bank_files(self.rows, parts_of, (G.BANK, f'msg_{G.BANK}_max'), self.allowed, bases)
    files.update(names)
    return files


def install_ek5(E, lower=None):
    """EK5_stage module E: Bank.build -> QM build."""
    return _Patch(E.Bank, 'build', lambda self: ek5_files(self, E, lower))


def install_w25(G, lower=None):
    """W25_gym_tests module G: Bank.build -> QM build."""
    return _Patch(G.Bank, 'build', lambda self: w25_files(self, G, lower))


def install_dt(DT):
    """DT_town_npcs.message_files -> QM rows (raw SV lines were written unconverted, with SV speaker ordinals)."""
    from W7S_convert import LIVE_VERIFIED, za_census

    def message_files(rows):
        census, _ = za_census()
        allowed = set(census) | LIVE_VERIFIED
        names, bases = namelist_members(allowed)
        wanted = sorted({(l['bank'], l['label']) for r in rows for l in r['lines']})
        banks = sorted({bank for bank, _ in wanted})
        labels = [DT.output_label(*pair) for pair in wanted]
        if len(labels) != len(set(labels)):
            raise ValueError('SV bank label collision')
        books = {}
        for src_lang in sorted(set(SV_LANG.values())):
            paths = {b: f'message/dat/{src_lang}/script/{b}' for b in banks}
            raw = DT.towns._violet([p + ext for p in paths.values() for ext in ('.tbl', '.dat')])
            books[src_lang] = {b: DT.msg.Msg(raw[p + '.dat'], raw[p + '.tbl']) for b, p in paths.items()}
        table = dict(zip(labels, wanted))

        def parts_of(sv_lang, key_labels):
            b, label = table[key_labels[0]]
            line = books[sv_lang][b].get(label)
            if line is None:
                raise ValueError(f'Missing SV {sv_lang} line {(b, label)}')
            return [tuple(line[0])]
        files = _bank_files({k: (k,) for k in labels}, parts_of, (DT.BANK, 'msg_dt01_max'), allowed, bases)
        files.update(names)
        return files
    return _Patch(DT, 'message_files', message_files)
