"""XN round 21: move queued VH specs (above HOLD in lead-q2.txt, read only) onto xn-chars-all-03 without changing
labels. Per spec: drop the old one-off xn layers from VH_EXTRA, append xn-chars-all-03/xn-chars-all-03-nemona.json
(last, so after vy16-pg-02, as in vhn-90h5). Skips: controls/done/retired ids, a label with a run directory, a spec
among the first three queue lines (re-read before each write). Backup <spec>.pre-all03, tmp + os.replace, then
VY_preflight, BF_spec_lint, VY_layer_collide; any failure restores the backup. Collide passes when every unreviewed
pair is either already in the backup's report or 'xn-chars-all-03 overrides vy16-pg-02'.
    XN_requeue_all03.py [--dry]"""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
Q = Path('D:/Games/Paldea/temp/lead-q2.txt')
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
ADD = 'D:/Games/Paldea/pc-agent-20261114/private/xn-chars-all-03/xn-chars-all-03-nemona.json'
ONE_OFF = {'xn-face-01', 'xn-face-02', 'xn-face-03', 'xn-face-04', 'xn-vis-01', 'xn-hair-01', 'xn-glint-01',
           'xn-eyes-pg02', 'xn-hairglint-01', 'xn-skin-01'}
KEEP = {'90h', '90h5', '89h2', '89h3', '89h4', '88hc1', '88hc2'}
RETIRE = {'83xs', '83xb', '72c', '73xa', '74xh', '74xg', '74xb', '53a', '53c', '57xm', '87xn', '88xn7'}
OK_PAIR = 'xn-chars-all-03 overrides vy16-pg-02'


def queue():
    lines = [l.strip().lstrip('\ufeff') for l in Q.read_text(encoding='utf-8', errors='replace').splitlines()]
    lines = [l for l in lines if l]
    return lines[:lines.index('HOLD')] if 'HOLD' in lines else lines


def layer(entry):
    return entry.replace(chr(92), '/').split('|')[0].split('/')[-2]


def pairs(spec):
    r = subprocess.run([PY, '-B', str(HERE / 'VY_layer_collide.py'), str(spec)], capture_output=True, text=True)
    return {re.sub(r':.*', '', l.strip()) for l in r.stdout.splitlines() if ' overrides ' in l}


def check(spec, before):
    r = subprocess.run([PY, '-B', str(HERE / 'VY_preflight.py'), str(spec)], capture_output=True, text=True)
    if r.returncode:
        return 'preflight ' + r.stdout.strip()[-160:]
    r = subprocess.run([PY, '-B', str(HERE / 'BF_spec_lint.py'), str(spec)], capture_output=True, text=True)
    if r.returncode:
        return 'lint ' + r.stdout.strip()[:160]
    new = pairs(spec) - before - {OK_PAIR}
    return f'collide {sorted(new)}' if new else ''


def main(dry):
    tsv = Path('D:/Games/Paldea/temp/xn/requeue-all03.tsv').read_text(encoding='utf-8').splitlines()[1:]
    ids = [i for row in tsv for i in row.split('\t')[2].split()]
    q = queue()
    count = {'rewritten': [], 'restored': [], 'skip': {}}
    for i in ids:
        path = next((l for l in q if l.endswith(f'/vhn-{i}-spec.json')), None)
        why = ('not above HOLD' if not path else 'control/done' if i in KEEP else 'retire' if i in RETIRE else None)
        if why:
            count['skip'].setdefault(why, []).append(i)
            continue
        spec = Path(path)
        s = json.loads(spec.read_text(encoding='utf-8'))
        label = s['label']
        if any((PRIV / d / label).exists() for d in ('runs', 'unified-za-qa')):
            count['skip'].setdefault('run dir exists', []).append(i)
            continue
        ex = s['env']['VH_EXTRA'].split(';')
        if any(layer(x) == 'xn-chars-all-03' for x in ex):
            count['skip'].setdefault('already all-03', []).append(i)
            continue
        new = [x for x in ex if layer(x) not in ONE_OFF] + [ADD]
        if dry:
            count['rewritten'].append(i)
            continue
        if path in queue()[:3]:                                  # runner may be reading it
            count['skip'].setdefault('in first three', []).append(i)
            continue
        bak = spec.with_name(spec.name + '.pre-all03')
        if not bak.exists():
            shutil.copy2(spec, bak)
        before = pairs(bak)
        s['env']['VH_EXTRA'] = ';'.join(new)
        tmp = spec.with_name(spec.name + '.tmp')
        tmp.write_text(json.dumps(s, indent=1), encoding='utf-8')
        os.replace(tmp, spec)
        bad = check(spec, before)
        if bad:
            shutil.copy2(bak, tmp)
            os.replace(tmp, spec)
            count['restored'].append(f'{i}: {bad}')
        else:
            count['rewritten'].append(i)
        print(i, 'restored: ' + bad if bad else 'ok', flush=True)
    print('rewritten', len(count['rewritten']), ' '.join(count['rewritten']))
    for k, v in count['skip'].items():
        print('skipped', k, len(v), ' '.join(v))
    print('restored', len(count['restored']))
    for r in count['restored']:
        print('  ', r)


if __name__ == '__main__':
    main('--dry' in sys.argv)
