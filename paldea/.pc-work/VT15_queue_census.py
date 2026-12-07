"""VT15: census of every queued spec's stage references against disk (read-only; one stat per path).

For each spec line in temp/lead-q2.txt and lead-q3.txt: the spec file, its control(s) (every .json in the command),
env paths, and the stages its control names:
  * absolute paths under D:/Games/Paldea (spec, command args, env values, control string values)
  * W6T ingredient 'w6t' label  -> private/w6t-...(-r2)-tfNN    * W24 'sv'  -> private/w24/sv-stages/<sv>
  * OZ 'oz'                      -> private/chatgpt/OZ/<oz>       * league_stage -> chatgpt/FR/DK/release/<name>/<profile>
  * et_combined (W25)            -> private/chatgpt/ET/r1<sfx>/<profile>-<gate>
  * supplied_save_seed           -> unified-za-qa/_supplied-saves/<seed>
A missing reference makes the spec DEAD unless it is a qa_save_seed of a label that is itself queued earlier (chained
saves appear when that run finishes: listed as 'waits for seed').

  VT15_queue_census.py   -> temp/vt/vt15/queue-census.tsv + summary
"""
import json
import re
from pathlib import Path

ROOT = Path('C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea')
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
QA = PRIVATE / 'unified-za-qa'
QUEUES = [Path('D:/Games/Paldea/temp/lead-q2.txt'), Path('D:/Games/Paldea/temp/lead-q3.txt')]
OUT = Path('D:/Games/Paldea/temp/vt/vt15/queue-census.tsv')
ABS = re.compile(r'^[A-Za-z]:[\\/]')


def resolve(s, cwd=ROOT):
    p = Path(s)
    return p if p.is_absolute() else Path(cwd) / p


def split(v):
    """Env/control values may list several paths ('a;b|tag')."""
    return [x.split('|')[0] for x in v.split(';') if x]


def w6t_dir(label):
    m = re.fullmatch(r'paldea-w6t-trainers-(.+?)(-tf\d+)?', label)
    if not m:
        return None
    body, tf = m.group(1), m.group(2) or ''
    body = body.replace('compass-', 'c').replace('stock-', '')
    name = f'w6t-{body}' + ('-r2' if tf in ('-tf20', '-tf21', '-tf22') else '') + tf
    return PRIVATE / name


def refs(ctl):
    out = []
    w25b = {'mode': ctl.get('w25b') if isinstance(ctl, dict) else None}
    made_by_runner = {v for d in [ctl] if isinstance(d, dict) for v in [((d.get('mp') or {}).get('rdx_seed') or {}).get('clone')] if v}

    def walk(o, key=''):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, k)
            if isinstance(o.get('w6t'), str) and o['w6t'].startswith('paldea-w6t'):
                d = w6t_dir(o['w6t'])
                if d:
                    out.append(('w6t', d))
            if o.get('et_combined'):
                tf = str(o.get('w6t', '')).rsplit('-', 1)[-1]          # ET_stage: r1 + TALK_SUFFIX only for tf20+
                sfx = '-' + tf if tf in ('tf20', 'tf21', 'tf22') else ''
                out.append(('et', PRIVATE / f'chatgpt/ET/r1{sfx}' / f"{o.get('league_profile', 'stock')}-{o.get('w25_gate')}"))
            if o.get('w25_gate') and o.get('w25_layout') and not o.get('et_combined'):
                tf = str(o.get('w6t', '')).rsplit('-', 1)[-1]
                tfx = '-' + tf if tf in ('tf6', 'tf7', 'tf20', 'tf21', 'tf22') else ''
                leaf = f"{o['w25_gate']}-{o['w25_layout']}{tfx}"
                b = w25b.get('mode')
                if b:
                    sub = f"{b.get('choice', 'event')}-{b.get('olive', 'host')}-{b.get('esp', 'host')}" + \
                        ('-iu' if b.get('iu') else '') +                         (f"-a{b['esp_attempts']}t{4 if b.get('esp_reset') else 3}" if b.get('esp_attempts', 1) > 1 else '')
                    base = PRIVATE / 'w25' / ('fr' if tfx in ('-tf20', '-tf21', '-tf22') else 'r2') / sub
                else:
                    base = PRIVATE / 'w25' / 'r'
                out.append(('w25', base / leaf / o.get('league_profile', 'stock')))
            if isinstance(o.get('league_stage'), str):
                tf = o['league_stage'].rsplit('-', 1)[-1]          # DK_league: FR/DK only for tf20+
                dk = 'chatgpt/FR/DK' if tf in ('tf20', 'tf21', 'tf22') else 'chatgpt/DK'
                out.append(('league', PRIVATE / dk / 'release' / o['league_stage'] / o.get('league_profile', 'stock')))
        elif isinstance(o, list):
            for v in o:
                walk(v, key)
        elif isinstance(o, str):
            if key == 'sv':
                out.append(('sv', PRIVATE / 'w24/sv-stages' / o))
            elif key == 'oz':
                out.append(('oz', PRIVATE / 'chatgpt/OZ' / o))
            elif key == 'supplied_save_seed' and o in made_by_runner:   # MP_den_run copies lumiose-open-01 itself
                pass
            elif key == 'supplied_save_seed':
                out.append(('seed', QA / '_supplied-saves' / o))
            elif key == 'qa_save_seed':
                out.append(('chain-seed', QA / o))
            elif ABS.match(o) and o.replace('\\', '/').startswith('D:/Games/Paldea') and len(o) < 260:
                out.extend(('path', Path(x)) for x in split(o) if len(x) < 260)
    walk(ctl)
    return out


def labels(o):
    """Every 'label' in a control (multi-case files queue several labels; each spec runs its own)."""
    if isinstance(o, dict):
        return ({o['label']} if isinstance(o.get('label'), str) else set()).union(*map(labels, o.values()))
    return set().union(*map(labels, o)) if isinstance(o, list) else set()


def main():
    queued_labels, rows = set(), []
    entries = []
    for q in QUEUES:
        for n, line in enumerate(q.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
            s = line.strip()
            if s.endswith('.json') and not s.startswith('#'):
                entries.append((q.name, n, s))
    for qn, n, s in entries:
        sp = resolve(s)
        if not sp.is_file():
            rows.append((qn, n, s, '-', 'DEAD', 'spec file missing'))
            continue
        try:
            spec = json.loads(sp.read_text(encoding='utf-8-sig'))
        except ValueError as e:
            rows.append((qn, n, s, '-', 'DEAD', f'spec unreadable: {e}'))
            continue
        label = spec.get('label', '?')
        found = []
        for a in spec.get('command', [])[2:]:
            a = str(a)
            if a.endswith('.json') or a.endswith('.py'):
                p = resolve(a, spec.get('cwd') or ROOT)
                found.append(('arg', p))
                if a.endswith('.json') and p.is_file():
                    try:
                        ctl = json.loads(p.read_text(encoding='utf-8-sig'))
                        found += refs(ctl)
                        queued_labels.update(labels(ctl))
                    except ValueError:
                        pass
        for k, v in (spec.get('env') or {}).items():
            if isinstance(v, str) and ABS.match(v) and v.replace('\\', '/').startswith('D:/Games/Paldea'):
                found += [('env:' + k, Path(x)) for x in split(v)]
        rows.append((qn, n, s, label, found))
    out = ['queue\tline\tspec\tlabel\tverdict\tmissing']
    dead = waits = 0
    for r in rows:
        if r[4] == 'DEAD' and isinstance(r[4], str) and len(r) == 6:
            out.append('\t'.join(map(str, r)))
            dead += 1
            continue
        qn, n, s, label, found = r
        miss = [(k, str(p)) for k, p in found if not p.exists()]
        hard = [m for m in miss if m[0] != 'chain-seed' or Path(m[1]).name not in queued_labels]
        soft = [m for m in miss if m not in hard]
        verdict = 'DEAD' if hard else ('waits for seed' if soft else 'ok')
        dead += verdict == 'DEAD'
        waits += verdict == 'waits for seed'
        out.append(f'{qn}\t{n}\t{s}\t{label}\t{verdict}\t{"; ".join(f"{k}={v}" for k, v in (hard or soft)[:4])}')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(OUT, len(rows), 'specs;', dead, 'DEAD;', waits, 'wait for a queued seed')


if __name__ == '__main__':
    main()
