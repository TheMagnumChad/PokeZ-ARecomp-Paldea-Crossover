"""VQ81: go / no-go for the mass rebase onto mh-75 + pc6gc, from the two gate runs (90h: plain teaser on mh-75, plus2g,
render thread on; 90p2: teaser on mh-75 with pc6gb + LOG_XFB_READS=1).
GO when every gate run: arrived=yes, drawn=yes, won=True, planes <= 1, and (when [xfbsess] was logged) no unwritten
sessions. 'farapart' is allowed on mh-75 (the xfb_heap fix makes sessions outside the mirror draw from the heap).
usage: VQ_go_gate.py [LABEL ...]   (default vhn-90h vhn-90p2)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import VQ_run_score as RS  # noqa: E402


def gate(labels):
    bad = []
    for lab in labels:
        line = RS.score(lab)
        f = dict(re.findall(r'(\w+)=(\S+)', line))
        unw = re.search(r'unw(\d+)', f.get('xfb', ''))
        why = [k for k, ok in (('stuck on load', f.get('load') != 'STUCK'), ('not arrived', f.get('arrived') == 'yes'), ('invisible', f.get('drawn') == 'yes'),
                               ('not won', f.get('won') == 'True'), ('planes', int(f.get('planes', 99)) <= 1),
                               ('unwritten xfb', not unw or unw[1] == '0')) if not ok]
        print(line)
        if why:
            bad.append(f'{lab}: {", ".join(why)}')
    print('GO: rebase the queue (VQ_rebase_queue.py --apply)' if not bad else 'NO-GO: ' + '; '.join(bad))
    if not bad:                                          # VQ83: receipt the play route checks (gate-<host>.json)
        import json
        import time
        hosts = set()
        for lab in labels:
            m = re.search(r'^\[mh-gate\] (mh-\d+) merged host', (RS.QA / lab / 'game.log').read_text(
                encoding='utf-8', errors='replace'), re.M)
            hosts.add('za-' + m[1] if m else '?')
        if len(hosts) == 1 and '?' not in hosts:
            host = hosts.pop()
            d = Path('D:/Games/Paldea/temp/vq/gates')
            d.mkdir(parents=True, exist_ok=True)
            (d / f'gate-{host}.json').write_text(json.dumps({'host': host, 'go': True, 'runs': labels,
                                                             'at': time.strftime('%Y-%m-%dT%H:%M:%S')}), encoding='utf-8')
            print(f'receipt: {d / f"gate-{host}.json"} (the play route now offers {host})')
        else:
            print(f'no receipt: the gate runs used different or unknown hosts {sorted(hosts)}')
    return 0 if not bad else 1


def terrain_gate(label):
    """VQ91: --terrain LABEL: a terrain-stack run that arrived (not stuck, drawn, won) writes gates/terrain-v2.json, which
    the play route's --terrain-v2 needs; a stuck or failed run writes nothing."""
    import json
    import time
    line = RS.score(label)
    f = dict(re.findall(r'(\w+)=(\S+)', line))
    print(line)
    ok = f.get('load') == 'ok' and f.get('arrived') == 'yes' and f.get('drawn') == 'yes' and f.get('won') == 'True'
    if ok:
        d = Path('D:/Games/Paldea/temp/vq/gates')
        d.mkdir(parents=True, exist_ok=True)
        (d / 'terrain-v2.json').write_text(json.dumps({'go': True, 'run': label, 'at': time.strftime('%Y-%m-%dT%H:%M:%S')}),
                                           encoding='utf-8')
    print('terrain gate:', 'GO (receipt written)' if ok else 'NO-GO (no receipt)')
    return 0 if ok else 1


if __name__ == '__main__':
    if sys.argv[1:2] == ['--terrain']:
        raise SystemExit(terrain_gate(sys.argv[2]))
    raise SystemExit(gate(sys.argv[1:] or ['vhn-90h', 'vhn-90p2']))
