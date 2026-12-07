"""Reversible W17 source revision and National habitat integration for mh-69."""
import W17_dex_views as w17
from WJ_dex_views import EDITS, HOOK, RETURNS, check

BASE = 'mh-68'
LABEL = 'mh-69'
KEY = 'w17-dex'
SOURCES = ('WJ_dex_views.py', 'WJ_dex_views.c', 'WI3_dex_revision.py')
HABITAT_EDITS = (
    ('!ct_hab_ready || !w17_region() || species == 0',
     '!ct_hab_ready || !w17_region() || w17_view == W17_NATIONAL || species == 0'),
    ('if (ct_hab_ready && w17_region()) {',
     'if (ct_hab_ready && w17_region() && w17_view != W17_NATIONAL) {'),
)


def units():
    raw = w17.inputs()
    base = {w17.MAIN: raw[w17.MAIN]}
    return raw, base, {w17.MAIN: w17.source_patch(base[w17.MAIN], HOOK.read_bytes())}


def patch_main(main, *, reverse=False):
    edits = (*EDITS, *HABITAT_EDITS, (f'{BASE} merged host,', f'{LABEL} merged host,'))
    for old, new in reversed(edits) if reverse else edits:
        if reverse:
            old, new = new, old
        anchor = old.encode('ascii')
        if main.count(anchor) != 1:
            raise ValueError(f'{LABEL}: expected one revision anchor {old!r}')
        main = main.replace(anchor, new.encode('ascii'), 1)
    return main
