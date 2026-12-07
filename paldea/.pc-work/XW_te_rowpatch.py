"""XW r35 lever (b): can te-te (146 s M) be skipped, or reduced to a row patch on te-pk's output? Static: byte-compares
the STAGED outputs (read-only; nothing is built) and decodes the differing trigger tables with VX's row codec.
  te-pk  = qm-pk-poco-nemona-01    te-su = rn-open-04    te-te = rn-open-05 (the full build, the reference)
Question 1 (skip):      rn-open-05 == qm-pk-poco-nemona-01 ?            (te-te adds nothing over te-pk)
Question 2 (row patch): rn-open-05 == te-pk output + the 2 trigger rows ?  (files outside the trigger tables equal)
Question 3 (where the Houndoom row patch IS exact): rn-open-05 == rn-open-04 + rows ?
Writes D:/Games/Paldea/temp/xw/r35/te-rowpatch.json.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
P = Path('D:/Games/Paldea/pc-agent-20261114/private')
STAGES = {'te-pk': 'qm-pk-poco-nemona-01', 'te-su': 'rn-open-04', 'te-te': 'rn-open-05'}
TRIG = 'ik_event/bin/trigger/'
BS = chr(92)


def lp(p):
    return BS + BS + '?' + BS + os.path.abspath(p)


def tree(stage):
    base, out = lp(P / stage / 'mods'), {}
    for r, _, fs in os.walk(base):
        for f in fs:
            p = os.path.join(r, f)
            out[os.path.relpath(p, base).replace(BS, '/')] = p
    return out


def h(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def compare(a, b):
    ta, tb = tree(STAGES[a]), tree(STAGES[b])
    diff = sorted(k for k in ta.keys() | tb.keys() if k not in ta or k not in tb or h(ta[k]) != h(tb[k]))
    groups = {}
    for k in diff:
        rel = k.split('/romfs/', 1)[-1]
        g = 'trigger tables' if rel.startswith(TRIG) else '/'.join(rel.split('/')[:2])
        state = 'only in ' + b if k not in ta else 'only in ' + a if k not in tb else 'changed'
        groups.setdefault(g, {}).setdefault(state, 0)
        groups[g][state] += 1
    rows = {}
    import VX_candidates as V
    for k in diff:
        rel = k.split('/romfs/', 1)[-1]
        if rel.startswith(TRIG) and k in ta and k in tb and V.codec_for(rel):
            c = V.codec_for(rel)
            ra, rb = c.rows(Path(ta[k]).read_bytes()), c.rows(Path(tb[k]).read_bytes())
            rows[rel] = {'added': sorted(map(str, rb.keys() - ra.keys()))[:10],
                         'removed': sorted(map(str, ra.keys() - rb.keys()))[:10],
                         'changed': sorted(str(x) for x in ra.keys() & rb.keys() if ra[x] != rb[x])[:10]}
    outside = sum(n for g, s in groups.items() if g != 'trigger tables' for n in s.values())
    return {'files': [len(ta), len(tb)], 'differing': len(diff), 'outside_trigger_tables': outside,
            'by_folder': groups, 'trigger_rows': rows}


def main():
    pk_te = compare('te-pk', 'te-te')
    su_te = compare('te-su', 'te-te')
    res = {
        'te-pk_vs_te-te': pk_te,
        'te-su_vs_te-te': su_te,
        'skip_te': pk_te['differing'] == 0,
        'row_patch_on_te-pk_exact': pk_te['outside_trigger_tables'] == 0,
        'row_patch_on_te-su_exact': su_te['outside_trigger_tables'] == 0,
        'note': 'TE_open.build re-runs RF..SU row and file work in its own process (XW_open_direct.patch header), so on '
                'the direct player route its 146 s is the cost of the RF..SU content, not of the Houndoom row.',
    }
    out = Path('D:/Games/Paldea/temp/xw/r35/te-rowpatch.json')
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items() if not k.endswith('te-te')}, indent=1))
    for k in ('te-pk_vs_te-te', 'te-su_vs_te-te'):
        print(k, res[k]['files'], 'differing', res[k]['differing'], 'outside trigger', res[k]['outside_trigger_tables'])
        print('  ', json.dumps(res[k]['by_folder'])[:900])
        print('  rows', json.dumps(res[k]['trigger_rows'])[:600])


if __name__ == '__main__':
    main()
