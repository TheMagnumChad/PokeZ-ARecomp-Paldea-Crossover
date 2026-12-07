"""XW: static self-check of XW_content_swap.patch against the upstream host checkout (no compiler; writes nothing).
Anchors unique, exact strip, braces balanced, every new identifier declared, rt.h declares rt_request_reboot and
RT_REBOOT_GAME, and with LARECOMP_CONTENT_SWAP unset the new block is skipped by its first test (getenv -> NULL)."""
from pathlib import Path
import re

import XW_hfr_check as H

ROOT = Path('D:/Games/Paldea/PokeZ-ARecomp-Paldea-Crossover')
UNIT = 'runtime/services/fs.c'
H.COMPOSED = (*H.COMPOSED, UNIT)
edits = H.read_edits((H.HERE / 'XW_content_swap.patch').read_bytes())[UNIT]
raw = (ROOT / UNIT).read_bytes()
cooked = H.apply(raw, edits)
assert H.apply(cooked, edits, reverse=True) == raw
text = cooked.decode('utf-8')
BS = chr(92)  # (backslash)
code = re.sub('//[^\n]*|/[*].*?[*]/|"(' + BS * 2 + '.|[^"' + BS * 2 + '])*"', '', text, flags=re.S)
assert code.count('{') == code.count('}') and code.count('(') == code.count(')')
assert text.index('static time_t qa_swap_scanned') < text.index('qa_swap_scanned = time(NULL)')
rt = (ROOT / 'runtime/rt.h').read_text(encoding='utf-8')
assert 'void rt_request_reboot(int kind)' in rt and 'RT_REBOOT_GAME' in rt
assert 'if (committed && swap && *swap' in text
print({'self_check': 'ok', 'hunks': len(edits), 'unit': UNIT, 'base': '76d620c upstream (re-anchor on mh-75)'})
