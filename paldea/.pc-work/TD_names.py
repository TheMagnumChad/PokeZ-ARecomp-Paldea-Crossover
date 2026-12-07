"""TD: speaker names for SV generic NPC packs shown on a Z-A NPC row (the Z-A asset row's name is null, so the engine
default "Police Officer" appeared over the SV Youngster). The name is the SV trainer-type label of the pack's folder
(MSG_TRTYPE_<FOLDER>, localized from the player's SV common/trtype bank); packs without such a label use FALLBACK
(English text for every language). Run with BX_SV_FIXTURE=1 or a launcher config (same as LF_trainer_names)."""
FALLBACK = {'tr1510_villagerf': 'Villager', 'tr0370_worker': 'Worker', 'tr0420_mountain': 'Hiker'}


def names_for(key):
    """{ZA language: str}"""
    from W9_archive import Game
    from W17_dex import SV_LANG, ZA_LANGS
    from W17_msg import Msg
    folder = key.split('-')[0]
    label = 'MSG_TRTYPE_' + folder.split('_', 1)[1].upper()
    out = {}
    with Game('sv') as g:
        for lang in ZA_LANGS:
            stem = f'message/dat/{SV_LANG[lang]}/common/trtype'
            m = Msg(g.read_required(stem + '.dat'), g.read_required(stem + '.tbl'))
            if label in m.labels and not m.text(label).startswith('[VAR'):
                out[lang] = m.text(label)
    if len(out) != len(ZA_LANGS):
        if folder not in FALLBACK:
            raise ValueError(f'{key}: no SV trtype {label} and no FALLBACK entry')
        out = {lang: FALLBACK[folder] for lang in ZA_LANGS}
    return out


if __name__ == '__main__':
    import sys
    for k in sys.argv[1:]:
        print(k, names_for(k))
