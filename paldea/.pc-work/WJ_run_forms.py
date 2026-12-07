"""WJ r26: form-text proof runner (wj-forms-01). Twin of WJ_run_hab05.py (imported; WJ_run_hab/WJ_run unchanged):
  * habitat bin + bank from wj-habitat-time-06 (time-05 + the 10 restored DLC lines), seed wj-dex-seen-05
    (WJ_seed05.py: -04 + Voltorb forms 0-1 seen + caught);
  * zukan_comment_A.{dat,tbl} x 11 languages from wj-forms-text-02 (the install step's output, choice B) mounted over
    w12-03c-dex-01's. static() asserts the B bank equals 03c's on every label except the ten form rows + Mosslax it sets.
Usage: WJ_run_forms.py <plan.json> [check]
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_seed05  # noqa: E402,F401  (registers wj-dex-seen-05)
import WJ_run_hab as h  # noqa: E402
from W17_msg import Msg  # noqa: E402

h.BIN_STAGE = h.BANK_STAGE = 'wj-habitat-time-06'
FORMS = 'wj-forms-text-02'
TEN = ({f'ZKN_COMMENT_A_{s:03}_001' for s in (58, 59, 100, 101, 143, 215, 235, 549, 570, 571, 628, 744)}   # + Mosslax, Decorator
       | {f'ZKN_COMMENT_A_{s}_000' for s in (881, 882, 883)} | {f'ZKN_TYPE_{s}' for s in (881, 882, 883)})   # B-06
_files = h.WJ_overlay.files


def forms_files(base):
    m = json.loads((h.PRIVATE / FORMS / 'manifest.json').read_text(encoding='utf-8'))
    h.require(m['choice'] == 'B', f'{FORMS} is not choice B')
    out = {}
    for rel, digest in m['files'].items():
        logical = rel.removeprefix('romfs/')
        src = h.PRIVATE / FORMS / rel
        out[logical] = (src, digest)
        if logical.endswith('.dat'):      # zukan_comment_A (B text) and, from B-06, zkn_type (Paradox category)
            old = base[logical][0]
            o = Msg(old.read_bytes(), old.with_suffix('.tbl').read_bytes())
            n = Msg(src.read_bytes(), src.with_suffix('.tbl').read_bytes())
            # a hashed (stripped) label slot may be renamed to its form label in place (WJ_forms_text placement)
            renamed = {l for i, l in enumerate(o.labels) if l not in n.index and n.labels[i] in TEN}
            h.require(all(l in renamed or (l in n.index and (l in TEN or n.text(l) == o.text(l))) for l in o.labels)
                      and set(n.labels) - set(o.labels) <= TEN, f'forms bank changes more than the ten rows: {logical}')
            h.require('zkn_type' in logical or n.text('ZKN_COMMENT_A_100_001'), f'no Hisuian Voltorb text: {logical}')
    h.require(len(out) == 44, 'forms files: 11 zukan_comment_A + 11 zkn_type banks (B-06)')
    return out


def files(value):
    base = _files(value)
    return {**base, **forms_files(base)}


h.WJ_overlay.files = files

if __name__ == '__main__':
    import MH_module_run
    MH_module_run.log_checks = h.log_checks
    if sys.argv[2:] == ['check']:
        h.WJ_run.check(sys.argv[1])
    else:
        p, = sys.argv[1:]
        raise SystemExit(h.WJ_run.run(p))
