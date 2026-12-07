"""VQ97: site-start twins '<label>s2' of TRAVEL-START originals on base vhn-g-9c6487f908 (VQ96: preset identity +
computed-stats site check, VH_PROFILE bound shifted by the site delta). New files only; never edits a spec.

  VQ_site_twin2.py vhn-91fo vhn-92xa ... [--write]      (default: dry run)

Per original: the same record/travel-prefix rules as VQ_site_convert.why_not (minus 'already ran' / 'queued' /
purpose words: these are re-twins on request), the original base's VH_nemona must hold no line that 9c6487f908 lacks
apart from VQ96's VH_PROFILE bound, capture_frames <= 18 after the shift (lint), then VQ_site_convert.twin with the
plan written to snap-9c6487f908/<label>s2.json and run2.py from that snap.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import VQ_site_convert as SC  # noqa: E402

VH = Path('D:/Games/Paldea/temp/vh')
BASE = '9c6487f908'
SNAP = VH / f'snap-{BASE}'
OK_GONE = ('require(9200 <= a < b', "f'VH: VH_PROFILE {a}:{b} must lie in 9200..")


def base_gap(snap):
    """Lines in the original's snap VH_nemona that the new base lacks (other than VQ96's profile bound)."""
    old = (snap / 'VH_nemona.py').read_text(encoding='utf-8').splitlines()
    text = (SNAP / 'VH_nemona.py').read_text(encoding='utf-8')
    new = set(text.splitlines())
    return [ln.strip() for ln in old if ln not in new and ln.strip() and ln.split('  #')[0].strip().rstrip('}])') not in text and not ln.strip().startswith(OK_GONE)
            and not ln.strip().startswith(('require(W12P_REVISION in', "return {'slot1': (sp, LEVEL", "'LARECOMP_CBUF_AT_SUBMIT'", "if ln.startswith(('[zerocbuf]'"))
            and "'LARECOMP_APP_MEMORY_MB': r'[1-9][0-9]{2,5}'" not in ln]


def one(label, write):
    spec = json.loads((VH / f'{label}-spec.json').read_text(encoding='utf-8-sig'))
    plan = json.loads(Path(spec['command'][-1]).read_text(encoding='utf-8'))
    why = SC.why_not(dict(spec, label='__retwin__', purpose=''), plan, set())
    if why:
        return f'no  {label}: {why}'
    gap = base_gap(Path(spec['command'][-2]).parent)
    if gap:
        return f'no  {label}: its base has {len(gap)} line(s) 9c6487f908 lacks, e.g. {gap[0][:90]}'
    out, new, _ = SC.twin(spec, plan, 'vq-court-75')
    lab = spec['label'] + 's2'
    pp = SNAP / f'{lab}.json'
    new['label'] = lab
    if len(new['capture_frames']) > 18:
        return f'no  {label}: {len(new["capture_frames"])} captures after the shift (lint max 18)'
    out['env'] = dict(out['env'], VH_OVERLAY=f'vhn-g-{BASE}')   # the snap's own key (preflight: stale overlay otherwise)
    out.update(label=lab, command=[spec['command'][0], '-B', (SNAP / 'run2.py').as_posix(), pp.as_posix()],
               purpose=out['purpose'].replace('VQ93 SITE TWIN', f'VQ97 SITE TWIN (base vhn-g-{BASE})', 1))
    dst = VH / f'{lab}-spec.json'
    if write:
        if dst.exists() or pp.exists():
            return f'kept {lab}: exists'
        pp.write_text(json.dumps(new, indent=1), encoding='utf-8')
        dst.write_text(json.dumps(out, indent=1), encoding='utf-8')
    return f'YES {label} -> {lab} (captures {len(new["capture_frames"])}, stop {new["stop_frame"]})'


def main(argv):
    write = '--write' in argv
    for label in [a for a in argv if a.startswith('vhn-')]:
        try:
            print(one(label, write))
        except Exception as e:  # report and go on
            print(f'ERR {label}: {type(e).__name__} {e}')


if __name__ == '__main__':
    main(sys.argv[1:])
