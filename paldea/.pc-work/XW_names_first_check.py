"""XW: static self-check of XW_names_first.patch against the upstream host checkout (no compiler; writes nothing).
Anchors unique, exact strip, braces/parens balanced, every new function declared before use and after the types it
uses (NewFile, path_cmp), the wait sits outside g_ov_lock, and with LARECOMP_PENDING unset both hooks return at once."""
from pathlib import Path
import re

import XW_hfr_check as H

ROOT = Path('D:/Games/Paldea/PokeZ-ARecomp-Paldea-Crossover')
UNIT = 'runtime/services/fs.c'
H.COMPOSED = (*H.COMPOSED, UNIT)
edits = H.read_edits((H.HERE / 'XW_names_first.patch').read_bytes())[UNIT]
raw = (ROOT / UNIT).read_bytes()
cooked = H.apply(raw, edits)
assert H.apply(cooked, edits, reverse=True) == raw
text = cooked.decode('utf-8')
BS = chr(92)
code = re.sub('//[^\n]*|/[*].*?[*]/|"(' + BS * 2 + '.|[^"' + BS * 2 + '])*"' + "|'(" + BS * 2 + ".|[^'" + BS * 2 + "])'",
              '', text, flags=re.S)
assert code.count('{') == code.count('}') and code.count('(') == code.count(')')
at = text.index
assert at('typedef struct { char rel[1024]') < at('static int qa_pending_add') < at('n = qa_pending_add(')
assert at('static int path_cmp') < at('static int qa_pending_add')
assert at('static void qa_pending_wait') < at('qa_pending_wait(ov[i].path')
wait, lock = at('qa_pending_wait(ov[i].path'), at('pthread_mutex_lock(&g_ov_lock);', at('qa_pending_wait(ov[i].path'))
assert wait < lock and 'pthread_mutex_unlock' not in text[wait:lock]
assert 'if (!f) return n;' in text and 'if (!qa_npending ||' in text
assert text.count('RT_ON_RESET(') >= 2
print({'self_check': 'ok', 'hunks': len(edits), 'unit': UNIT, 'base': '76d620c upstream (re-anchor on mh-75)'})
