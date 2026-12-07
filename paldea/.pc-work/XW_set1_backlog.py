"""XW: Set 1's backlog layers (from unplanned-layers.tsv) in player order with owner and the precise fixed inputs of each
builder (read-only; writes D:/Games/Paldea/temp/xw/set1-backlog.tsv).
Owner: the builder's helper prefix; active = its newest progress-<prefix>NN.txt changed in the last 24 h (those helpers
write their own steps in their own overlay; XW lists the blocker only). Fixed inputs: every private-folder literal the
builder reads (PRIV / '...', PRIVATE / '...', 'D:/Games/Paldea/...private/...'), minus its own output.
Status: planned (a step exists in an overlay), blocked (reason), handed (active owner), not-needed (superseded/QA).
"""
import json
import sys
import re
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TSV = Path('D:/Games/Paldea/temp/xw/unplanned-layers.tsv')
OUT = Path('D:/Games/Paldea/temp/xw/set1-backlog.tsv')
ORDER = [  # player order from the house door to the lighthouse (first match)
    ('1 house cast/looks', r'xn-|mom|metal|vis|skin|glint|hair|face|eyes-pg|bake|chars'),
    ('2 Poco town', r'cabo|court|ambient|col-attr|nav'),
    ('3 Nemona and the starter', r'nemona|quaxly|hour2|opening-cast'),
    ('4 Poco Path wild/first areas', r'wild|first|w12|rim|height'),
]
LIT = re.compile(r"""(?:PRIV(?:ATE)?|P\.PRIVATE|X\.PRIV)\s*/\s*['"]([^'"]+)['"]|['"]D:[/\\]+Games[/\\]+Paldea[/\\]+pc-agent-20261114[/\\]+private[/\\]+([^'"]+)['"]""")


def owner(builder):
    m = re.match(r'([A-Z]+)', builder or '')
    if not m:
        return '', False
    files = sorted(Path('D:/Games/Paldea/temp').glob(f'progress-{m.group(1)}[0-9]*.txt'), key=lambda p: p.stat().st_mtime)
    return m.group(1), bool(files) and time.time() - files[-1].stat().st_mtime < 86400


def overlay_steps():
    """{output path: step id} of the merged plan (XW_overlay_merge.py's merged-plan.json)."""
    plan = json.loads(Path('D:/Games/Paldea/temp/xw/merged-plan.json').read_text(encoding='utf-8'))['steps']
    return {str(o.get('path')): (sid, s.get('lands_in'), s.get('origin'), bool(s.get('enabled') is False or s.get('reference_only')
                                                                               or not (s.get('build') or s.get('builtin'))))
            for sid, s in plan.items() for o in s.get('outputs') or []}


SCRIPTS = {p.name: p.read_text(encoding='utf-8', errors='replace') for p in HERE.glob('*.py')}


def main():
    lines = TSV.read_text(encoding='utf-8').splitlines()
    cols = lines[0].split('\t')
    rows = [dict(zip(cols, l.split('\t'))) for l in lines[1:] if not l.startswith('#')]
    rows = [r for r in rows if r['need'] == '1' and 'Poco' in r['need_label'] and not r['step']
            and not r['superseded'] and not r['qa']]
    ov = overlay_steps()
    out = []
    for r in rows:
        b = r['builder'] if r['builder'].endswith('.py') and not r['builder'].startswith('?') else ''
        src = (HERE / b).read_text(encoding='utf-8', errors='replace') if b and (HERE / b).is_file() else ''
        fixed = sorted({(a or c).replace('\\\\', '/').replace('\\', '/') for a, c in LIT.findall(src)} - {r['layer']})
        who, active = owner(b or r['layer'].split('-')[0].upper().rstrip('0123456789'))
        cands = sorted(n for n, t in SCRIPTS.items() if r['layer'] in t and not n.startswith(('XW_', 'LEAD_')))[:3]
        fam = re.sub(r'(-(?:\d{1,3}[a-z0-9]*))+$', '', r['layer'])
        exact = [v for k, v in ov.items() if re.search(re.escape(r['layer']) + r'(?![a-z0-9])', k)]
        newer = [(k, v) for k, v in ov.items() if re.search(r'(^|/)' + re.escape(fam) + r'(-|$)', k)]
        if exact or newer:
            sid, lands, org, off = (exact or [newer[0][1]])[0]
            what = 'same layer' if exact else f'as {newer[0][0]}'
            status = (f'blocked: step {sid} ({org}) {what} is disabled/reference-only' if off
                      else f'planned: {sid} ({org}, {what}, lands in {lands})')
        elif not b:
            status = (f"{'handed' if active else 'blocked'}: no builder recorded in the manifest; {who} must name it"
                      f" (scripts naming the layer: {', '.join(cands) or 'none in .pc-work'})")
        elif active:
            status = f'handed: {who} is active (own overlay)'
        else:
            status = 'blocked: fixed private inputs' if fixed else 'XW: write step'
        stage = next((s for s, rx in ORDER if re.search(rx, r['layer'])), '5 other')
        out.append({'order': stage, 'layer': r['layer'], 'builder': b or r['builder'], 'owner': who,
                    'owner_active': active, 'status': status, 'fixed_private_inputs': ';'.join(fixed[:12]),
                    'player_copy': r['player_copy']})
    out.sort(key=lambda o: (o['order'], o['layer']))
    OUT.write_text('\t'.join(out[0]) + '\n' + ''.join('\t'.join(str(v) for v in o.values()) + '\n' for o in out),
                   encoding='utf-8')
    from collections import Counter
    print(json.dumps({'layers': len(out), 'status': Counter(o['status'].split(':')[0] for o in out),
                      'owners': Counter(f"{o['owner']}{'*' if o['owner_active'] else ''}" for o in out)}))


if __name__ == '__main__':
    main()


def fixes():
    """Append each owner's Set 1 layers without a step to D:/Games/Paldea/temp/xw/fixes/<OWNER>.md (run after
    XW_overlay_merge.py, which rewrites those files)."""
    import collections
    rows = [l.split('\t') for l in OUT.read_text(encoding='utf-8').splitlines()[1:]]
    by = collections.defaultdict(list)
    for order, layer, builder, owner, active, status, fixed, pc in (r[:8] for r in rows):
        if not status.startswith('planned'):
            by[owner].append((layer, builder, fixed))
    fx = OUT.parent / 'fixes'
    for owner, items in by.items():
        f = fx / f'{owner}.md'
        head = f.read_text(encoding='utf-8') if f.is_file() else \
            f'# {owner}: install-step fixes from the XW merge check\n\nNo overlay of yours was found in .pc-work yet.\n'
        add = ['', '## Set 1 layers of yours with no step by name (house door to the lighthouse)', '',
               'For each: put its name in a `replaces_layers` list on the step that now builds it (renamed outputs '
               'cannot be matched), or say it is not needed. A layer with no builder in its manifest also needs the '
               'builder named.', '']
        add += [f'- `{layer}`: builder {builder if builder.endswith(".py") and not builder.startswith("?") else "NOT NAMED (manifest)"}'
                + (f'; fixed private inputs to route from the player copy: {fixed}' if fixed else '') for layer, builder, fixed in items]
        f.write_text(head.split('\n## Set 1 layers')[0].rstrip('\n') + '\n' + '\n'.join(add) + '\n', encoding='utf-8')


if __name__ == '__main__' and sys.argv[1:] == ['--fixes']:
    fixes()
