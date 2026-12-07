"""XW: census of helper layers no install step builds (read-only; writes D:/Games/Paldea/temp/xw/unplanned-layers.tsv).
Layers: directories directly under private/ modified since 2026-12-01 whose name starts with a helper prefix.
Per layer: family (name less its revision), superseded (a newer revision of the family exists), the step that builds it
(its name or family in any step's outputs/argv: W21_steps.json, XW/XG overlays, XW plans), builder script (manifest
src/renderer/builder/script keys, else a .py token in the manifest, else the .pc-work script naming the family), QA
marks (manifest note 'TEST ONLY'/proof/control names), whether the builder can run from a player's copy (builder text
uses sv_source selection / SV_SOURCE / --config: yes; reads only the retained fixture or other private layers: no;
heuristic, read the script before writing its step), and when a player needs it (set 1..5 by name, heuristic).
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = Path('D:/Games/Paldea/temp/xw/unplanned-layers.tsv')
PREFIX = re.compile(r'^(xr-|xu-|xt-|xb-|xn-|xg-|wj-|xd-|xa-|vy|vt|xs-|map-pins-wa|item-icons-wa|icons-wa)', re.I)
SINCE = 1796083200  # 2026-12-01 00:00 UTC
REV = re.compile(r'(-(?:\d{1,3}[a-z0-9]*|v\d+|r\d+))+$')
NEED = [  # (set, label, keywords) first match wins: when a player first needs the layer
    (5, 'late (Area Zero, DLC, finale)', r'zero|dlc|kitakami|blueberry|finale|starfall|ruins|waterfall|holes'),
    (1, 'Set 1 Poco/opening', r'poco|cabo|first|opening|starter|quaxly|sprig|fuecoco|nemona|mom|t01|court|lighthouse|hour2|eyes|face|hair|skin|chars|cast|bake|glint|metal|vis\b|tone'),
    (1, 'every set (world look/feel)', r'ground|grass|terrain|lod|far|shadow|sea|ocean|water|blend|lift|scenery|tex|mat|glass|res4|opaque|budget|placeholder|daynight|rain|glow|ambient|audio|music|sound|fx|light|torch|col|nav|stance|height|template|axis|axes|spawns?|wild|zoo|w12|cries|interact|rim|battleidle|lookat|slots|cfg|icons|npc'),
    (2, 'Set 2 route', r'route|signpost|item-balls|tracks'),
    (3, 'Set 3 Mesagoza/Academy', r'city|mesagoza|acad|ce\b|xb-ce|registry|pc0\d|travel|fly|map|pins|flags|unlock|regions'),
    (4, 'Set 4+ gyms/dex/trades', r'gym|dex|gift|trade|habitat|rewards|bio|gp'),
]
QA = re.compile(r'proof|-qa|qa-|test|ctl|bkc|safe|plan\b|-plan|wait|bisect', re.I)


def step_texts():
    docs = []
    for name in ('W21_steps.json', 'XW_steps_overlay.json', 'XG_steps_overlay.json', 'XW_boot_steps.json',
                 'XW_firstplay_steps.json', 'XW_firstplay_min_steps.json'):
        doc = json.loads((HERE / name).read_text(encoding='utf-8-sig'))
        steps = doc['steps'] if isinstance(doc.get('steps'), list) else [
            {'id': k, **(v if isinstance(v, dict) else {})} for k, v in (doc.get('steps') or {}).items()]
        steps += [{'id': k, **v} for k, v in (doc.get('add_steps') or {}).items()]
        steps += [{'id': k, **v} for k, v in (doc.get('set_fields') or {}).items()]
        for s in steps:
            docs.append((s['id'], json.dumps({k: s.get(k) for k in ('build', 'check', 'outputs', 'env')})))
    return docs


def manifest(d):
    for f in [d / f'{d.name}.json', d / 'manifest.json', d / 'overlay-manifest.json', d / 'layer.json',
              *sorted(d.glob('*.json'))]:
        if f.is_file() and f.stat().st_size < 50_000_000:
            try:
                doc = json.loads(f.read_bytes())
                return (doc if isinstance(doc, dict) else {}), f.read_text(encoding='utf-8', errors='replace')[:200000]
            except ValueError:
                continue
    return {}, ''


def main():
    dirs = sorted(p for p in PRIVATE.iterdir() if p.is_dir() and PREFIX.match(p.name) and p.stat().st_mtime >= SINCE)
    family = {d.name: REV.sub('', d.name) for d in dirs}
    newest = {}
    for d in dirs:
        f = family[d.name]
        if f not in newest or d.stat().st_mtime > newest[f].stat().st_mtime:
            newest[f] = d
    steps = step_texts()
    scripts = {p.name: p.read_text(encoding='utf-8', errors='replace') for p in HERE.glob('*.py')}
    rows = []
    for d in dirs:
        name, fam = d.name, family[d.name]
        man, text = manifest(d)
        built = sorted({sid for sid, t in steps if name in t or (fam != name and re.search(re.escape(fam) + r'-', t))})
        src = next((str(man[k]) for k in ('src', 'builder', 'script', 'generator', 'tool', 'renderer') if man.get(k)), '')
        src = re.findall(r'[A-Za-z0-9_]+\.py', src)[:1] or re.findall(r'\b[A-Z][A-Za-z0-9_]*\.py\b', text)[:1]
        if not src:
            src = sorted(n for n, t in scripts.items() if not n.startswith('XW_') and (f"'{fam}" in t or f'"{fam}' in t))[:1]
        builder = src[0] if src else ''
        if re.match(r'LEAD_|VQ_rebase|.*requeue|.*_run\.py$|VH_|run2', builder):
            builder = f'? (manifest names the queue tool {builder})'
        body = scripts.get(builder, '')
        if not builder or not body:
            player = 'unknown (builder not in .pc-work)' if builder else 'unknown (no builder found)'
        elif re.search(r'fixture_or_selected|sv_source import|SV_SOURCE|--config|AY_CONFIG', body):
            player = 'yes (selects the SV source)'
        else:
            player = 'no (fixed private inputs)'
        note = str(man.get('note', ''))
        qa = 'qa/test' if 'TEST ONLY' in note.upper() or QA.search(name) else ''
        need = next(((n, label) for n, label, rx in NEED if re.search(rx, name, re.I)), (3, 'unclassified'))
        rows.append({'need': need[0], 'need_label': need[1], 'layer': name, 'family': fam,
                     'superseded': '' if newest[fam] is d else f'by {newest[fam].name}', 'qa': qa,
                     'step': ','.join(built), 'builder': builder, 'player_copy': player,
                     'native_verified': str(man.get('native_verified', '')), 'note': note[:100].replace('\t', ' ')})
    rows.sort(key=lambda r: (bool(r['step']), r['need'], bool(r['superseded']), bool(r['qa']), r['layer']))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    cols = list(rows[0])
    with OUT.open('w', encoding='utf-8', newline='') as fh:
        fh.write('\t'.join(cols) + '\n')
        for r in rows:
            fh.write('\t'.join(str(r[c]).replace('\n', ' ') for c in cols) + '\n')
    live = [r for r in rows if not r['step'] and not r['superseded'] and not r['qa']]
    counts = {'layers': len(rows), 'built_by_a_step': sum(bool(r['step']) for r in rows),
              'no_step': sum(not r['step'] for r in rows),
              'no_step_superseded': sum(not r['step'] and bool(r['superseded']) for r in rows),
              'no_step_qa': sum(not r['step'] and not r['superseded'] and bool(r['qa']) for r in rows),
              'backlog_current_non_qa': len(live), 'backlog_by_need': dict(sorted(Counter(r['need_label'] for r in live).items())),
              'backlog_player_copy': dict(Counter(r['player_copy'].split(' ')[0] for r in live)),
              'backlog_builders': len({r['builder'] for r in live})}
    with OUT.open('a', encoding='utf-8') as fh:
        fh.write('# counts\t' + json.dumps(counts) + '\n')
    print(json.dumps(counts))


if __name__ == '__main__':
    main()
