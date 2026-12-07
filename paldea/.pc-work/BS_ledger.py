"""Write the private per-move decision ledger from BN, BI and the selected W9 set."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from BI_items import SV_ITEMS, enum
from BS_moves import GROUPS, NEW, STAGE, bo, numbered, scalar

GAPS = {
    28:'Real-time accuracy rank and its effect on target tracking.',
    230:'Evasion rank affecting enemy tracking, with a timer and expiry.',
    298:'Confusion coverage for adjacent opponents and allies, excluding the dancer.',
    489:'The third buff is accuracy. The stock personal rank controls only establish combat stats.',
    504:'Five signed stat changes on one user exceed the three personal rank entries.',
    539:'A damaging hit with timed accuracy loss. No demonstrated native accuracy rank.',
    749:'Persistent target Fire weakness, its lifetime and cleanup, alongside the Speed drop.',
    467:'An untargetable interval, collision restoration and the protection-breaking hit under the new ID.',
    597:'Select the other allied actor, apply Sp. Def and expire the buff there.',
    606:'An acknowledgement-only celebration under the new ID. Splash supplies no hit or success branch.',
    607:'Select a second friendly actor and synchronize the two gestures.',
    610:'A nonlethal damage floor. Stock False Swipe has cantKill clear in its personal row.',
    663:'Bypass the target’s Defense rank during damage calculation.',
    827:'Choose one of three ailments on a successful proc and apply its own immunity rules.',
    846:'Rain-dependent accuracy and the wind area’s recipient filter.',
    847:'Rain-dependent accuracy and the storm area’s paralysis recipients.',
    848:'Rain-dependent accuracy and the storm area’s burn recipients.',
    850:'Clear the user’s status and apply two stat increases in one action.',
}


def main():
    bn = Path(__file__).with_name('BN_move_support.md').read_text(encoding='utf8')
    lookup = {}
    for line in bn.splitlines():
        if not re.match(r'^\| \d+ · ',line): continue
        identity,state,donor,uses,decision = (v.strip() for v in line.strip('|').split('|'))
        number,name = identity.split(' · ',1)
        lookup[int(number)] = (name,state,donor,uses,decision)
    def name(i):
        return f'{lookup[i][0]} ({i})'
    sv = numbered(bo.read_members(bo.IMAGES['violet'],[bo.ZA_MOVES])[bo.ZA_MOVES])
    za = numbered(bo.read_members(bo.IMAGES['za'],[bo.ZA_MOVES])[bo.ZA_MOVES])
    missing = {i for i in sv if i and scalar(sv[i],1,'B') and (i not in za or not scalar(za[i],1,'B'))}
    parent = dict(bo.PAIRS)
    held = missing-NEW.keys()-parent.keys()
    assert len(missing)==385 and len(missing-za.keys())==19 and set(NEW)|parent.keys() <= missing
    tm = {r['sv_move'] for r in json.loads((bo.PRIVATE/'w19/items-01/BI_item_map.json').read_bytes()).values()
          if r['state']=='requires_move'}
    assert len(tm)==77 and len(tm & za.keys())==70
    bfbs = SV_ITEMS+'.bfbs'
    symbols = enum(bo.Schema(bo.read_members(bo.IMAGES['violet'],[bfbs])[bfbs]),'WazaID')
    by_symbol = {s:i for i,s in symbols.items()}
    uses = defaultdict(set)
    w9 = json.loads((bo.PRIVATE/'w9/W9-paldea-set-01.json').read_bytes())
    for boss in w9['titans']:
        for phase in boss['phases']:
            for sym in phase['moves']:
                uses[by_symbol[sym]].add(boss['key'])
    for boss in w9['raids']:
        for sym in boss['moves_dropped']+[a['wazano'] for a in boss['extra_actions'] if a['action']=='WAZA']:
            uses[by_symbol[sym]].add(boss['key'])
    for boss in w9['starmobiles']:
        uses[boss['signature']['sv_id']].add(boss['key'])
    def tags(i):
        seen = [] if lookup[i][3]=='—' else lookup[i][3].split(', ')
        assert ('TM' in seen)==(i in tm)
        if i in (870,871,872): seen.append('Starter signature')
        return ', '.join(seen) or '—'
    def selected(i):
        return ', '.join(sorted(uses[i])) or '—'
    lines = ['# W20 moves-02 decision ledger','',
             'BN supplies the opening, starter, route, gym, Titan and raid use tags. BI supplies the blocked TM IDs. '
             'The selected W9 column lists individual Titan, raid or Starmobile records in W9-paldea-set-01. '
             'A source match documents demand for a move. The boss sets and TM items still use their existing records.','']
    for group,items in GROUPS.items():
        lines += [f'## {group.capitalize()}','']
        if not items:
            lines += ['Held pending native field ownership, actor filters, replacement and expiry. '
                      'See the remaining moves below for each visual donor.','']
            continue
        lines += ['| New move | Staged stock donor | Source uses | Selected W9 records |',
                  '|---|---|---|---|']
        lines += [f'| {name(i)} | {name(d)} | {tags(i)} | {selected(i)} |' for i,d in items.items()]
        lines.append('')
    for title,ids in [('Disabled moves still held',held & za.keys()),('Absent identities still held',held-za.keys())]:
        lines += [f'## {title} ({len(ids)})','',
                  '| Move | Closest stock presentation | Source uses | Selected W9 records | Missing work |',
                  '|---|---|---|---|---|']
        for i in lookup:
            if i not in ids: continue
            reason = GAPS.get(i,lookup[i][4].partition('. ')[2])
            assert reason and lookup[i][2]!='—'
            if i not in za:
                reason = 'Admit the missing identity in native tables, UI and persistence. '+reason
            lines.append(f'| {name(i)} | {lookup[i][2]} | {tags(i)} | {selected(i)} | {reason} |')
        lines.append('')
    out = STAGE.parent/'BS_ledger.md'
    out.write_text('\n'.join(lines),encoding='utf8')
    assert out.read_text(encoding='utf8').splitlines()==lines[:-1]
    counts = Counter(t for i in NEW for t in tags(i).split(', '))
    print('New demand tags',dict(counts))
    print('Selected W9',sum(bool(uses[i]) for i in NEW),'moves;',len(held & za.keys()),'disabled and',
          len(held-za.keys()),'absent held;',len(tm&NEW.keys()),'new blocked TM moves')


if __name__=='__main__':
    main()
