"""Convert the EK5 Mom rows to Z-A dialogue without changing other EK5 text."""
from W17_dex import ZA_LANGS
from W17_msg import Msg, write_dat, write_tbl
from W25_gym_tests import PAGE, VOICE_END, _drop_tag
from W7S_convert import convert_units, tags
from W9_archive import Game


UPSTAIRS = ('common_0030_mama_01', 'common_0030_mama_02', 'common_0030_mama_03')
DOWNSTAIRS = ('common_0060_mama_07',)
NAME_LABEL = 'pld_ek_mom'
LF = 0x0A
CR = 0x0D


def za_breaks(units):
    """Stock Z-A places the scroll/page tag immediately before the line feed."""
    out = []
    i = 0
    while i < len(units):
        unit = units[i]
        if unit == 0x10:
            end = i + 2 + units[i + 1]
            out.extend(units[i:end])
            if units[i + 2] in (0xBE00, 0xBE01) and units[end:end + 1] not in ([LF], [CR]):
                out.append(LF)
            i = end
            continue
        if unit == CR:
            if units[i + 1:i + 2] != [LF]:
                out.append(LF)
        else:
            out.append(unit)
        i += 1
    return out


def mom_line(source, lang, parts, speaker):
    allowed = source.allowed
    if lang in ('JPN', 'JPN_KANJI'):
        allowed = allowed | {0xFF01}  # Ruby is present in both stock Z-A Japanese taxi banks.
    units = []
    for label in parts:
        raw = source.sv[lang][label]
        converted, _, _ = convert_units(raw, allowed)
        body = _drop_tag(converted, VOICE_END)
        while body and body[-1] in (0, 0x25B6, 0x20):
            body.pop()
        if units:
            units.extend(PAGE)
            units.append(LF)
        units.extend(za_breaks(body))
    # 0114 takes a common/namelist row ordinal. SV's ordinal 43 names Z-A's police.
    units.extend((0x10, 2, VOICE_END, speaker, 0))
    return tuple(units)


def patch_dialogue(ek, localized_names, lower):
    source = ek.Bank()
    refs = {source.msg(*parts): parts for parts in (UPSTAIRS, DOWNSTAIRS)}
    if set(localized_names) != set(ZA_LANGS):
        raise ValueError('Mom speaker translations must cover every Z-A language')
    out = {}
    with Game('za') as stock:
        for lang in ZA_LANGS:
            sv_lang = 'Spanish' if lang == 'LATAM' else lang
            names_stem = f'ik_message/dat/{lang}/common/namelist'
            dat, tbl = (lower(names_stem + e) or stock.read_required(names_stem + e) for e in ('.dat', '.tbl'))
            names = Msg(dat, tbl)
            if names.index.get('police') != 43 or NAME_LABEL in names.index:
                raise ValueError(f'{lang}: unexpected namelist layout')
            speaker = len(names.labels)
            name = tuple(ord(c) for c in localized_names[lang]) + (0,)
            out[names_stem + '.dat'] = write_dat([*names.lines, (name, 0)])
            out[names_stem + '.tbl'] = write_tbl([*names.labels, NAME_LABEL, names.max_label])
            check = Msg(out[names_stem + '.dat'], out[names_stem + '.tbl'])
            if check.index[NAME_LABEL] != speaker or check.lines != [*names.lines, (name, 0)]:
                raise ValueError(f'{lang}: namelist readback differs')

            stem = f'ik_message/dat/{lang}/script/{ek.BANK}'
            fallback = f'ik_message/dat/{sv_lang}/script/{ek.BANK}'
            dat, tbl = (lower(stem + e) or lower(fallback + e) for e in ('.dat', '.tbl'))
            bank = Msg(dat, tbl)
            for key, parts in refs.items():
                i = bank.index[key]
                row = mom_line(source, sv_lang, parts, speaker)
                if tags(row).count((VOICE_END, (speaker,))) != 1:
                    raise ValueError(f'{lang}/{key}: incorrect speaker tag')
                bank.lines[i] = (row, bank.lines[i][1])
            out[stem + '.dat'] = write_dat(bank.lines)
            out[stem + '.tbl'] = tbl
            if Msg(out[stem + '.dat'], tbl).lines != bank.lines:
                raise ValueError(f'{lang}: dialogue readback differs')
    return out
