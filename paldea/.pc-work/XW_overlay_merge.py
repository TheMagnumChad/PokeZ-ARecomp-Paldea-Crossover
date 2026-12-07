"""XW: merge check of the install plan (read-only). Loads W21_steps.json + XW_steps_overlay.json + XW_steps_overlay2.json
(XW pending) + every helper overlay present (*_steps_overlay*.json; a file whose 'about' says it replaces another
drops that one: XA_steps_overlay2 > XA_steps_overlay, XB20 > XB; XG's _44/_45/_48 are supplements) and reports:
  placeholders  whole-token placeholders inside longer strings, unknown {names}, {private} or absolute paths in outputs,
                fixed private paths in commands, outputs without {ws} for steps that read the selected copy,
                '{private}{ws}' without a slash / '{ws}/' double slash
  inputs        {private}/<path> arguments no step output covers (and not the step's own output), unknown depends
  collisions    one output folder claimed by steps of different overlays
  cycles        dependency cycles
  disabled      steps disabled / reference-only / without a build, with the reason fields they carry
  sets          the set each step lands in (boot set, Set 1..4 from XW_sets/backlog/titles, pulled forward along
                depends: a step another step of Set n needs lands in Set n at the latest), else 'rest'
Writes D:/Games/Paldea/temp/xw/overlay-merge-report.md, D:/Games/Paldea/temp/xw/fixes/<HELPER>.md and
D:/Games/Paldea/temp/xw/merged-plan.json (steps with origin and set) for the estimator.
"""
import json
import time
import re
from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path('D:/Games/Paldea/temp/xw')
# (r33, XN r40 xw-first-hour-sets.md) set census corrections: the first-hour layers serve Set 1, the full passes land behind
CENSUS_MOVES = {'xn-chars-first-03': 1, 'xn-metal-first-01': 1, 'xn-chars-all-03': 9, 'xn-metal-01': 9}
REPLACES = {'XA_steps_overlay2.json': ('XA_steps_overlay.json',),   # newer revision -> the files it supersedes
            'XB20_steps_overlay.json': ('XB_steps_overlay.json',),
            'XB23_steps_overlay.json': ('XB_steps_overlay.json', 'XB20_steps_overlay.json', 'XB22_steps_overlay.json')}
WHOLE = {'{fixture_flag}', '{source_args}', '{config_args}', '{compass_flag}', '{profile_args}', '{partial_flag}',
         '{ch_stage}'}
INLINE = {'{edition}', '{letter}', '{uniform}', '{profile}', '{ao_suffix}', '{w13_gifts_stage}', '{private}', '{ws}',
          '{w24_suffix}'}
FIXED = re.compile(r'[A-Za-z]:[/\\]+Games[/\\]+Paldea[/\\]+pc-agent-20261114[/\\]+private', re.I)
REASON = ('why', 'reason', 'status', 'note', 'contract', 'route', 'blocked', 'pending', 'held')


def overlays():
    files = sorted(p.name for p in HERE.glob('*_steps_overlay*.json'))
    files = [f for f in files if not any(f in old and new in files for new, old in REPLACES.items())]
    order = ['XW_steps_overlay.json', 'XW_steps_overlay2.json', 'XW_steps_overlay3.json']
    return order + [f for f in files if f not in order]


def origin_of(name):
    m = re.match(r'([A-Z]+[0-9]*?)(?:\d*)_steps', name)
    return re.match(r'[A-Z]+', name).group(0) if m else name


def load():
    w21 = json.loads((HERE / 'W21_steps.json').read_text(encoding='utf-8-sig'))['steps']
    steps = {s['id']: dict(s, origin='W21') for s in w21}
    used = []
    for name in overlays():
        p = HERE / name
        if not p.is_file():
            continue
        ov = json.loads(p.read_text(encoding='utf-8-sig'))
        who = origin_of(name)
        used.append(name)
        for sid, step in (ov.get('add_steps') or {}).items():
            if sid in steps and steps[sid]['origin'] not in ('W21', who):
                steps[sid].setdefault('_redefined_by', []).append(f'{who} ({name})')
            steps[sid] = dict(step, id=sid, origin=who, overlay=name)
        for sid, fields in (ov.get('set_fields') or {}).items():
            if sid in steps:
                steps[sid] = {**steps[sid], **{k: v for k, v in fields.items()}, 'set_by': f'{who} ({name})'}
            else:
                steps.setdefault('_unknown_set_fields', {'id': '_unknown_set_fields', 'origin': who, 'list': []})['list'].append(sid)
        for sid, extra in (ov.get('add_depends') or {}).items():
            if sid in steps and isinstance(extra, list):
                steps[sid]['depends'] = [*(steps[sid].get('depends') or []), *[d for d in extra if d not in (steps[sid].get('depends') or [])]]
        for sid in (ov.get('skip_player') or []):
            if sid in steps:
                steps[sid]['skip_player'] = f'{who} ({name})'
    steps.pop('_unknown_set_fields', None)
    return steps, used


def argv_tokens(step):
    out = []
    for key in ('build', 'check'):
        spec = step.get(key)
        if not spec:
            continue
        for argv in (spec if isinstance(spec[0], list) else [spec]):
            out += [str(t) for t in argv]
    return out


def norm(path):
    p = str(path).replace('\\', '/').replace('{private}/', '').replace('{ws}', '').replace('//', '/')
    return re.sub(r'\{[a-z_0-9:]+\}', '*', p).strip('/')


def covers(out, inp):
    a, b = norm(out).split('/'), norm(inp).split('/')
    n = min(len(a), len(b))
    return all(x == y or '*' in x or '*' in y for x, y in zip(a[:n], b[:n]))


def main():
    steps, used = load()
    issues = defaultdict(list)          # origin -> [(step, kind, text)]
    outs = defaultdict(list)
    for sid, s in steps.items():
        for o in s.get('outputs') or []:
            if not s.get('reference_only') or s['origin'] != 'W21':
                outs[norm(o['path'])].append((sid, s['origin'], o.get('shared_with')))
    for sid, s in steps.items():
        if s['origin'] == 'W21':
            continue
        add = lambda kind, text: issues[s['origin']].append((sid, kind, text))
        for t in argv_tokens(s):
            for ph in re.findall(r'\{[a-z_0-9]+(?::[^}]*)?\}', t):
                if ph in WHOLE and t != ph:
                    add('placeholder', f'{ph} inside "{t}" (W21 expands it only as a whole argument)')
                elif ph not in WHOLE and ph not in INLINE and not ph.startswith('{cache:'):
                    add('placeholder', f'unknown placeholder {ph} in "{t}"')
            if FIXED.search(t):
                add('fixed-path', f'fixed private path in a command: "{t[:120]}" (use {{private}}/... and {{ws}})')
            if '{private}{ws}' in t or '{ws}/' in t:
                add('placeholder', f'"{t[:100]}": {{ws}} already ends with "/" and needs one before it')
        for o in s.get('outputs') or []:
            p = str(o.get('path', ''))
            if '{private}' in p or FIXED.search(p) or re.match(r'^[A-Za-z]:', p):
                add('placeholder', f'output "{p}" must be relative to the private root (no {{private}} / drive)')
            elif p.startswith('..'):
                add('location', f'output "{p}" is outside the private root (installer outputs live under it)')
            elif '{ws}' not in p and not s.get('reference_only') and 'violet' not in str(s.get('edition', '')).lower()[:7]:
                add('owned-copy', f'output "{p}" has no {{ws}}: a Violet and a Scarlet copy (or a new copy) would share '
                                  'it; key the path, or the builder if it writes there regardless')
        for d in s.get('depends') or []:
            if d not in steps:
                add('depends', f'unknown step "{d}"')
        own = [norm(o['path']) for o in s.get('outputs') or []]
        for t in argv_tokens(s):
            if '{private}/' not in t:
                continue
            path = t.split('{private}/', 1)[1]
            if any(covers(o, path) for o in own):
                continue
            prov = [o for o in outs if covers(o, path)]
            if not prov:
                add('input', f'reads {{private}}/{path}: no step output provides it')
        if s.get('_redefined_by'):
            add('redefined', f'step id also defined by {s["_redefined_by"]}')
    collisions = []
    for path, owners in outs.items():
        origins = {o for _, o, _ in owners}
        if len(owners) > 1 and len(origins) > 1 and not all(sw for _, _, sw in owners[1:]):
            collisions.append((path, owners))
            for sid, o, _ in owners:
                if o != 'W21':
                    issues[o].append((sid, 'collision', f'output "{path}" also claimed by ' +
                                      ', '.join(f'{x} ({y})' for x, y, _ in owners if x != sid)))
    for plan in ('XW_boot_steps.json', 'XW_firstplay_steps.json'):   # (the plans' drop_depends, as the estimator)
        for sid, o in json.loads((HERE / plan).read_text(encoding='utf-8'))['steps'].items():
            if sid in steps and isinstance(o, dict) and o.get('drop_depends'):
                steps[sid]['depends'] = [d for d in steps[sid].get('depends') or [] if d not in o['drop_depends']]
    graph = {sid: [d for d in s.get('depends') or [] if d in steps] for sid, s in steps.items()}
    cycles = []
    g = dict(graph)
    while True:
        try:
            tuple(TopologicalSorter(g).static_order())
            break
        except CycleError as e:
            cyc = e.args[1]
            cycles.append(cyc)
            g[cyc[0]] = [d for d in g[cyc[0]] if d != cyc[1]]
    disabled = []
    for sid, s in steps.items():
        why = None
        if s.get('enabled') is False or s.get('disabled'):
            why = 'disabled'
        elif s.get('reference_only'):
            why = 'reference-only'
        elif not s.get('build') and not s.get('builtin'):
            why = 'no build'
        if why and s['origin'] != 'W21':
            reasons = '; '.join(f'{k}: {str(v)[:140]}' for k, v in s.items() if any(r in k for r in REASON) and v)
            disabled.append((sid, s['origin'], why, reasons))
    # sets
    sets = json.loads((HERE / 'XW_sets.json').read_text(encoding='utf-8'))['sets']
    boot = set(json.loads((HERE / 'XW_boot_steps.json').read_text(encoding='utf-8'))['steps'])
    census = {}
    tsv = OUT / 'unplanned-layers.tsv'
    if tsv.is_file():
        lines = tsv.read_text(encoding='utf-8').splitlines()
        cols = lines[0].split('\t')
        for l in lines[1:]:
            if not l.startswith('#'):
                r = dict(zip(cols, l.split('\t')))
                census[r['layer']] = int(r['need'])
    census.update(CENSUS_MOVES)
    level = {}
    for sid, s in steps.items():
        if sid in boot:
            level[sid] = 0
            continue
        text = json.dumps([o.get('path') for o in s.get('outputs') or []])        # (what it builds, not reads)
        hits = [n for layer, n in census.items() if re.search(re.escape(layer) + r'(?![a-z0-9])', text)]
        m = re.search(r'Set ([1-4])', str(s.get('title', '')))
        for i, st in enumerate(sets[:4], 1):
            if sid in st.get('extra_s', {}) or any(sid in k for k in st.get('extra_s', {})):
                hits.append(i)
        if m:
            hits.append(int(m.group(1)))
        if hits:
            level[sid] = min(min(hits), 4) if min(hits) <= 4 else 9
    order = list(TopologicalSorter(g).static_order())
    for sid in reversed(order):                    # dependents first: pull their needs forward
        if sid == 'bh-handoff':                    # (seals whatever is built; it pulls nothing forward)
            continue
        for d in g.get(sid, []):
            if sid in level and level[sid] < level.get(d, 9):
                level[d] = level[sid]
    name = {0: 'boot', 1: 'Set 1', 2: 'Set 2', 3: 'Set 3', 4: 'Set 4', 9: 'rest'}
    for sid in steps:
        steps[sid]['lands_in'] = name[level.get(sid, 9)]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'merged-plan.json').write_text(json.dumps({'overlays': used, 'steps': steps}, indent=1, default=str),
                                          encoding='utf-8')
    helpers = sorted({s['origin'] for s in steps.values()} - {'W21'})
    count = lambda o, k=None: sum(1 for i in set(issues[o]) if k is None or i[1] == k)
    off = {d[0] for d in disabled}
    total = (f'**Total ({time.strftime("%Y-%m-%d %H:%M")}):** {sum(1 for s in steps if s not in off)} steps planned, {len(off)} disabled/reference-only; '
             'issues open: ' + ', '.join(f'{o} {len(set(issues[o]))}' for o in helpers) + '.')
    md = ['# Install plan merge check', '', total, '', f'Overlays: {", ".join(used)}', '',
          f'Steps: {len(steps)} (W21 {sum(s["origin"] == "W21" for s in steps.values())}, overlays '
          f'{sum(s["origin"] != "W21" for s in steps.values())}). Cycles: {len(cycles)}. Collisions: {len(collisions)}.', '',
          '| Helper | Steps | Placeholder | Fixed path | Outside root | No {ws} | Unprovided input | Unknown depends | Collision | Disabled/ref-only |',
          '|---|---|---|---|---|---|---|---|---|---|']
    for o in helpers:
        md.append(f'| {o} | {sum(s["origin"] == o for s in steps.values())} | {count(o, "placeholder")} | '
                  f'{count(o, "fixed-path")} | {count(o, "location")} | {count(o, "owned-copy")} | {count(o, "input")} | {count(o, "depends")} | '
                  f'{count(o, "collision")} | {sum(d[1] == o for d in disabled)} |')
    md += ['', '## Steps by set', '']
    for lv in ('boot', 'Set 1', 'Set 2', 'Set 3', 'Set 4'):
        ids = sorted(sid for sid, s in steps.items() if s['lands_in'] == lv and s['origin'] != 'W21')
        md.append(f'- **{lv}** ({len(ids)} overlay steps): {", ".join(ids) or "none"}')
    md.append(f'- **rest**: {sum(1 for s in steps.values() if s["lands_in"] == "rest" and s["origin"] != "W21")} overlay steps')
    md += ['', '## Cycles', ''] + ([f'- {" -> ".join(c)}' for c in cycles] or ['none'])
    md += ['', '## Output collisions', ''] + ([f'- `{p}`: ' + ', '.join(f'{a} ({b})' for a, b, _ in o) for p, o in collisions] or ['none'])
    md += ['', '## Disabled, reference-only or without a build', '']
    md += [f'- {sid} ({o}, {why}){": " + r if r else ""}' for sid, o, why, r in sorted(disabled, key=lambda d: (d[1], d[0]))]
    (OUT / 'overlay-merge-report.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    fixes = OUT / 'fixes'
    fixes.mkdir(exist_ok=True)
    for o in helpers:
        rows = sorted(set(issues[o]))
        dis = [d for d in disabled if d[1] == o]
        text = [f'# {o}: install-step fixes from the XW merge check', '',
                f'Your steps: {sum(s["origin"] == o for s in steps.values())}. Placeholders: W21 expands {{private}}, {{ws}} '
                '(= sv-sources/<edition>-<id24>/, ends with "/"), {edition}, {profile} etc. inside arguments; '
                '{config_args}, {fixture_flag}, {compass_flag}, {source_args}, {profile_args} only as a whole argument. '
                'Output paths are relative to the private root and carry {ws} when the step reads the player\'s copy.', '']
        text += [f'- `{sid}` [{kind}] {msg}' for sid, kind, msg in rows] or ['- no structural problems found']
        if dis:
            text += ['', 'Not built for players yet (say what enables each):'] + [f'- `{sid}` ({why}){": " + r if r else ""}' for sid, _, why, r in dis]
        text += ['', 'Lands in: ' + ', '.join(f'{sid} -> {s["lands_in"]}' for sid, s in sorted(steps.items()) if s['origin'] == o)]
        (fixes / f'{o}.md').write_text('\n'.join(text) + '\n', encoding='utf-8')
    print(json.dumps({'overlays': used, 'steps': len(steps), 'cycles': len(cycles), 'collisions': len(collisions),
                      'issues': {o: count(o) for o in helpers}, 'disabled': len(disabled),
                      'lands': {lv: sum(1 for s in steps.values() if s['lands_in'] == lv and s['origin'] != 'W21')
                                for lv in ('boot', 'Set 1', 'Set 2', 'Set 3', 'Set 4', 'rest')}}))


if __name__ == '__main__':
    main()
