"""WL: census of queued + held native specs -> D:/Games/Paldea/temp/wl-census.tsv (static, read-only)."""
import json, re
from pathlib import Path
T = Path('D:/Games/Paldea/temp')
P = Path('D:/Games/Paldea/pc-agent-20261114/private')
RUNS, QA = P / 'runs', P / 'unified-za-qa'
OUT = T / 'wl-census.tsv'


def lists():
    src = {}
    files = ['lead-q2.txt'] + sorted(x.name for x in T.glob('held-*.txt')) + sorted(x.name for x in T.glob('*-new-specs.txt')) + ['st-release-specs.txt']
    for f in files:
        for l in (T / f).read_text(encoding='utf-8-sig', errors='replace').splitlines():
            l = l.strip()
            l = l.replace(chr(92), '/')
            m = re.match(r'^(?:[A-Za-z]:/|\.pc-work/).*?\.json', l)
            if m:
                l = m.group(0)
                if l.startswith('.pc-work/'):
                    l = 'C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/' + l
                src.setdefault(l, []).append(f)
    return src


def status(label):
    pj = RUNS / label / 'profile.json'
    if pj.is_file():
        try:
            return json.loads(pj.read_text(encoding='utf-8')).get('status', '?')
        except Exception:
            return 'unreadable'
    return ''


PATH_RE = re.compile(r'[A-Za-z]:/[^"\\]+')


def row(path, files):
    r = dict(path=path, lists=','.join(sorted({f.replace('.txt', '') for f in files}))[:80], label='', qalabel='', script='',
             kind='', host='', shared='', runres='', qares='', missing='', note='')
    p = Path(path)
    if not p.is_file():
        r['note'] = 'SPEC MISSING'
        return r
    text = p.read_text(encoding='utf-8-sig', errors='replace')
    try:
        s = json.loads(text)
    except Exception:
        r['note'] = 'bad json'
        return r
    r['label'] = s.get('label', '')
    cmd = s.get('command') or []
    scr = next((Path(a).name for a in cmd if a.endswith('.py')), '')
    r['script'] = scr
    plan = cmd[-1] if cmd and str(cmd[-1]).endswith('.json') else ''
    ptext = ''
    if plan and Path(plan).is_file():
        ptext = Path(plan).read_text(encoding='utf-8-sig', errors='replace')
        try:
            r['qalabel'] = json.loads(ptext).get('label', '')
        except Exception:
            pass
    elif plan:
        r['missing'] = 'plan'
    r['shared'] = 'Y' if re.search(r'"shared_build"\s*:\s*true', text + ptext) or 'VP_SHARED' in text else ''
    hosts = [int(x) for x in re.findall(r'za-mh-(\d+)\b', text + ptext)]
    hosts += [int(x) for x in re.findall(r'\bmh-(\d+)', text)]
    r['host'] = str(max(hosts)) if hosts else ''
    if scr == 'MH_build.py' and 'build' in cmd:
        r['kind'] = 'build'
    elif scr.startswith('MH_') or 'selftest' in scr:
        r['kind'] = 'mh-tool'
    else:
        r['kind'] = 'qa'
    r['runres'] = status(r['label'])
    ql = r['qalabel'] or r['label']
    if not r['runres'] and ql != r['label']:
        r['runres'] = status(ql)
    if (QA / ql).exists():
        r['qares'] = 'qa-dir'
    miss = []
    for q in set(PATH_RE.findall(ptext + text)):
        q = q.strip().rstrip(',')
        if '*' in q or '.cache' in q:
            continue
        if re.search(r'^D:/Games/Paldea/(pc-agent-20261114/(private|scratch)/runs|temp/(progress|vp4/work))', q):
            continue
        if not Path(q).exists():
            miss.append(q)
    miss = sorted(set(miss))
    if miss:
        r['missing'] = (r['missing'] + ' ' if r['missing'] else '') + f'{len(miss)}:' + miss[0][-90:]
    return r


def split(label):
    m = re.match(r'^(.*?)[-_]?(\d+)([a-z]?)$', label)
    return (m.group(1), int(m.group(2)), m.group(3)) if m else (label, 0, '')


def main():
    src = lists()
    rows = [row(p, f) for p, f in sorted(src.items())]
    seen = {}
    for r in rows:
        if r['label']:
            seen.setdefault(r['label'], []).append(r['path'])
    for r in rows:
        if r['label'] and seen[r['label']][0] != r['path']:
            r['note'] = (r['note'] + ' dup-label-of:' + Path(seen[r['label']][0]).name).strip()
    stems = {}
    for r in rows:
        if r['label'] and r['kind'] == 'qa':
            st, n, sfx = split(r['label'])
            stems.setdefault((st, r['script']), []).append((n, sfx, r))
    for k, v in stems.items():
        top = max((n, sfx) for n, sfx, _ in v)
        for n, sfx, r in v:
            if (n, sfx) < top:
                r['note'] = (r['note'] + f' superseded-by:{k[0]}-{top[0]}{top[1]}').strip()
    cols = ['path', 'label', 'qalabel', 'lists', 'script', 'kind', 'host', 'shared', 'runres', 'qares', 'missing', 'note']
    with OUT.open('w', encoding='utf-8', newline='') as f:
        f.write('\t'.join(cols) + '\n')
        for r in rows:
            f.write('\t'.join(str(r[c]).replace('\t', ' ') for c in cols) + '\n')
    print(len(rows), 'rows ->', OUT)


if __name__ == '__main__' and False:
    main()


# ---- classification (appended; run: WL_census.py classify)
def classify():
    import csv, os, collections
    rows = list(csv.DictReader(OUT.open(encoding='utf-8'), delimiter='\t'))
    vp = {}
    VP = T / 'vp4'
    for f in ('summary-try1.jsonl', 'summary-try2.jsonl', 'summary.jsonl'):
        for l in (VP / f).read_text(encoding='utf-8').splitlines():
            try:
                d = json.loads(l)
            except ValueError:
                continue
            if 'label' in d and 'ok' in d:
                vp[d['label']] = d
                vp[d.get('spec_label', d['label'])] = d
    hosts_built = {x.name[6:] for x in P.glob('za-mh-*')}
    words = lambda t: set(re.findall(r'[a-z0-9]{4,}', t.lower()))
    purpose = {}
    for r in rows:
        try:
            purpose[r['path']] = words(json.loads(Path(r['path']).read_text(encoding='utf-8-sig')).get('purpose', ''))
        except Exception:
            purpose[r['path']] = set()
    stems = {}
    for r in rows:
        if r['kind'] == 'qa' and r['label']:
            stems.setdefault((split(r['label'])[0], r['script']), []).append(r)
    sup = {}
    for k, v in stems.items():
        for r in v:
            n1 = split(r['label'])[1:]
            for o in v:
                if split(o['label'])[1:] > n1:
                    a, b = purpose[r['path']], purpose[o['path']]
                    if a and b and len(a & b) / len(a | b) >= 0.5:
                        sup[r['path']] = o['label']
    for r in rows:
        lab, txt = r['label'], ''
        m = re.search(r'(\d+)', lab) if r['kind'] != 'qa' else None
        try:
            txt = Path(r['path']).read_text(encoding='utf-8-sig')
        except OSError:
            pass
        seedmiss = ''
        try:
            c = json.loads(Path(json.loads(txt)['command'][-1]).read_text(encoding='utf-8-sig')) if r['kind'] == 'qa' else {}
            sd = c.get('qa_save_seed') or c.get('supplied_save_seed')
            if sd and not (QA / sd).exists() and not (QA / '_supplied-saves' / sd).exists():
                seedmiss = sd
        except Exception:
            pass
        host = int(re.match(r'\d+', r['host']).group()) if re.match(r'\d+', r['host'] or '') else 0
        need = ''
        if re.search(r'mh-(7[0-9])\b|\bUT\b.*mh-70|\bVC\b.*mh-71', txt):
            need = 'mh-70/71'
        if r['runres'] == 'passed':
            c, why = 'DROP', 'already passed'
        elif 'dup-label' in r['note']:
            c, why = 'DROP', 'duplicate label'
        elif r['kind'] in ('build', 'mh-tool'):
            n = int(m.group(1)) if m else 0
            if need or n > 69:
                c, why = 'BLOCKED', 'needs mh-70/71 build'
            else:
                c, why = 'DROP', 'host build/smoke contained in mh-69 (use VP_boot_check)'
        elif r['path'] in sup:
            c, why = 'DROP', 'superseded by ' + sup[r['path']]
        elif need or host > 69:
            c, why = 'BLOCKED', 'needs ' + (need or f'mh-{host}')
        elif r['missing']:
            c, why = 'BLOCKED', 'missing input: ' + r['missing'][:80]
        elif seedmiss:
            c, why = 'BLOCKED', 'missing save seed ' + seedmiss
        elif r['runres'] == 'failed':
            c, why = 'BLOCKED', 'failed last run: diagnose first'
        elif lab in vp and not vp[lab]['ok']:
            c, why = 'BLOCKED', 'VP: ' + str(vp[lab].get('why'))[:80]
        else:
            c, why = 'CONVERT', 'VP converted' if lab in vp else 'candidate'
            if host and host <= 69 and str(host) not in hosts_built and host != 17:
                why += '; host za-mh-%d pruned -> mh-69 + switch' % host
        r['class'], r['reason'] = c, why
        r['ws'] = re.sub(r'[^A-Za-z0-9].*', '', Path(r['path']).name) if '_' in Path(r['path']).name else re.sub(r'^(paldea-unified-za-|rdq-paldea-|paldea-)', '', lab).split('-')[0]
    cols = list(rows[0]) if 'class' in rows[0] else list(rows[0]) + ['class', 'reason', 'ws']
    with OUT.open('w', encoding='utf-8', newline='') as f:
        f.write('\t'.join(cols) + '\n')
        for r in rows:
            f.write('\t'.join(str(r[c]).replace('\t', ' ') for c in cols) + '\n')
    cc = collections.Counter(r['class'] for r in rows)
    print(dict(cc))
    for k in ('DROP', 'BLOCKED', 'CONVERT'):
        print(k, collections.Counter(r['reason'].split(':')[0][:40] for r in rows if r['class'] == k).most_common(6))
    print('CONVERT ws', collections.Counter(r['ws'] for r in rows if r['class'] == 'CONVERT').most_common(30))

if __name__ == '__main__':
    import sys
    classify() if sys.argv[1:] == ['classify'] else main()
